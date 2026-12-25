import asyncio
import logging
from typing import Literal
from urllib.parse import urlparse

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.routers import pronunciation
from app.services import transcribe
from app.services.speech import SpeechError

router = APIRouter(prefix="/api/speech", tags=["speech"])
log = logging.getLogger("uvicorn.error")

MAX_SECONDS = 90  # the longest recording is 60


@router.websocket("/live")
async def live(ws: WebSocket, purpose: Literal["talk", "score"] = "talk") -> None:
    """Transcribe while the learner speaks: binary 16 kHz PCM frames in, then the text "end"; one JSON reply out.

    Only a head start: on any failure the client uploads the whole recording to the normal endpoint instead.
    """
    # Browsers don't apply CORS to WebSockets, so stop other websites from running up the AWS bill.
    if urlparse(ws.headers.get("origin", "")).hostname not in ("localhost", "127.0.0.1"):
        await ws.close(code=1008)
        return
    await ws.accept()
    if purpose == "score" and pronunciation.azure_scoring():
        await ws.close()  # Azure needs the full recording, so transcribing it too would be wasted
        return

    async def chunks():
        while True:
            message = await ws.receive()
            if message["type"] == "websocket.disconnect":
                raise WebSocketDisconnect
            if message.get("text") == "end":
                return
            if message.get("bytes"):
                yield message["bytes"]

    try:
        async with asyncio.timeout(MAX_SECONDS):
            reply = {"text": await transcribe.transcribe_live(chunks())}
    except WebSocketDisconnect:
        return
    except (SpeechError, TimeoutError) as e:
        log.warning("Live transcription failed, the recording will be uploaded instead: %s", e or "timed out")
        reply = {"text": ""}
    try:
        await ws.send_json(reply)
        await ws.close()
    except (WebSocketDisconnect, RuntimeError):
        pass  # the learner left the page
