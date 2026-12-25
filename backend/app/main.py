import logging
from contextlib import asynccontextmanager

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.db import init_db
from app.routers import challenges, home, lessons, live, phrases, pronunciation, stats, tutor, vocab
from app.services.llm import LLMError
from app.services.speech import SpeechError

log = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="malmoon", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"], allow_headers=["*"])

for r in (home, lessons, live, pronunciation, challenges, tutor, phrases, vocab, stats):
    app.include_router(r.router)


@app.exception_handler(LLMError)
@app.exception_handler(SpeechError)
@app.exception_handler(ClientError)
@app.exception_handler(BotoCoreError)
async def upstream_error(request: Request, exc: Exception) -> JSONResponse:
    log.warning("%s failed: %s: %s", request.url.path, type(exc).__name__, exc)
    # Our own errors are already written for the learner; AWS ones need their type for context.
    detail = str(exc) if isinstance(exc, (LLMError, SpeechError)) else f"{type(exc).__name__}: {exc}"
    return JSONResponse(status_code=502, content={"detail": detail})


@app.get("/api/health")
def health() -> dict:
    return {"ok": True}
