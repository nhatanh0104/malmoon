"""Korean speech-to-text with Amazon Transcribe streaming, over its WebSocket API.

boto3 has no Transcribe streaming client and the batch API needs S3 and is slow, so this speaks the small protocol directly.
Input audio is 16 kHz mono 16-bit PCM WAV (the frontend encodes it).
"""

import asyncio
import io
import json
import struct
import wave
from array import array
from binascii import crc32
from collections.abc import AsyncIterator
from functools import lru_cache
from urllib.parse import urlencode

import boto3
from botocore.auth import SigV4QueryAuth
from botocore.awsrequest import AWSRequest
from botocore.eventstream import EventStreamBuffer
from websockets.exceptions import ConnectionClosed, ConnectionClosedError, ConnectionClosedOK, InvalidStatus
from websockets.asyncio.client import connect as connect_async
from websockets.sync.client import connect

from app.config import settings
from app.services.speech import SpeechError

CHUNK_SECONDS = 0.1
SILENT_PEAK = 100  # of 32767; even a quiet voice peaks far above this


@lru_cache
def _session() -> boto3.Session:
    return boto3.Session(profile_name=settings.aws_profile, region_name=settings.aws_region)


def _signed_url(rate: int) -> str:
    query = urlencode({"language-code": "ko-KR", "media-encoding": "pcm", "sample-rate": rate})
    host = f"transcribestreaming.{settings.aws_region}.amazonaws.com:8443"
    request = AWSRequest(method="GET", url=f"https://{host}/stream-transcription-websocket?{query}", headers={"host": host})
    credentials = _session().get_credentials()
    if credentials is None:
        raise SpeechError("No AWS credentials found. Check AWS_PROFILE in backend/.env.")
    SigV4QueryAuth(credentials.get_frozen_credentials(), "transcribe", settings.aws_region, expires=300).add_auth(request)
    return request.url.replace("https://", "wss://", 1)


def encode_audio_event(pcm: bytes) -> bytes:
    """One AudioEvent in AWS event-stream framing: lengths, CRC, headers, payload, CRC."""
    headers = b""
    for name, value in ((":content-type", "application/octet-stream"), (":event-type", "AudioEvent"), (":message-type", "event")):
        headers += struct.pack("!B", len(name)) + name.encode() + struct.pack("!BH", 7, len(value)) + value.encode()
    prelude = struct.pack("!II", 16 + len(headers) + len(pcm), len(headers))
    message = prelude + struct.pack("!I", crc32(prelude)) + headers + pcm
    return message + struct.pack("!I", crc32(message))


def final_text(message: bytes) -> str:
    """Finished text in one server message ("" for partial results). Raises SpeechError if the service reports a problem."""
    buffer = EventStreamBuffer()
    buffer.add_data(message)
    out = []
    for event in buffer:
        body = json.loads(event.payload)
        if event.headers.get(":message-type") != "event":
            problem = body.get("Message") or event.headers.get(":exception-type", "unknown error")
            if "not authorized" in problem:
                raise SpeechError(
                    "Your AWS user isn't allowed to use Amazon Transcribe yet. In the IAM console, replace its policy "
                    "with the current iam-policy.json."
                )
            raise SpeechError(f"Amazon Transcribe: {problem}")
        for result in body.get("Transcript", {}).get("Results", []):
            if not result["IsPartial"] and result["Alternatives"]:
                out.append(result["Alternatives"][0]["Transcript"])
    return " ".join(out)


def transcribe(wav: bytes) -> str:
    """Text of the whole clip, pauses included; "" if nothing was recognized."""
    with wave.open(io.BytesIO(wav)) as w:
        rate = w.getframerate()
        pcm = w.readframes(w.getnframes())
    if max(map(abs, array("h", pcm)), default=0) < SILENT_PEAK:
        raise SpeechError("The recording was silent. Check that your browser is using the right microphone and that it isn't muted.")
    size = int(rate * CHUNK_SECONDS) * 2
    parts = []
    try:
        # max_queue=None: we read only after sending everything, so let partial results pile up meanwhile.
        with connect(_signed_url(rate), open_timeout=10, max_queue=None) as ws:
            # Clips are short, so send them as fast as possible instead of in real time.
            try:
                for i in range(0, len(pcm), size):
                    ws.send(encode_audio_event(pcm[i : i + size]))
                ws.send(encode_audio_event(b""))  # end of audio
            except ConnectionClosed:
                pass  # refused mid-upload; the reason is waiting in the receive loop
            try:
                while True:
                    parts.append(final_text(ws.recv(timeout=30)))
            except ConnectionClosedOK:
                pass
    except InvalidStatus as e:
        raise SpeechError(f"Amazon Transcribe refused the connection (HTTP {e.response.status_code}).") from e
    except (ConnectionClosedError, TimeoutError, OSError) as e:
        raise SpeechError(f"Lost the connection to Amazon Transcribe. Please try again. ({type(e).__name__})") from e
    return " ".join(p for p in parts if p)


async def transcribe_live(chunks: AsyncIterator[bytes]) -> str:
    """Like `transcribe`, but for 16 kHz PCM that is still being recorded, so the text is ready right after the last word."""
    parts = []
    try:
        async with connect_async(_signed_url(16000), open_timeout=10) as ws:

            async def send() -> None:
                try:
                    async for pcm in chunks:
                        await ws.send(encode_audio_event(pcm))
                    await ws.send(encode_audio_event(b""))
                except ConnectionClosed:
                    pass  # refused; the reason is in the receive loop
                except Exception:
                    await ws.close()  # the learner left: end the receive loop too
                    raise

            sender = asyncio.create_task(send())
            try:
                async for message in ws:
                    parts.append(final_text(message))
                await sender
            finally:
                sender.cancel()
                await asyncio.gather(sender, return_exceptions=True)
    except InvalidStatus as e:
        raise SpeechError(f"Amazon Transcribe refused the connection (HTTP {e.response.status_code}).") from e
    except (ConnectionClosedError, TimeoutError, OSError) as e:
        raise SpeechError(f"Lost the connection to Amazon Transcribe. ({type(e).__name__})") from e
    return " ".join(p for p in parts if p)
