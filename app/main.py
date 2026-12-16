import logging
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request, WebSocket
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from starlette.concurrency import run_in_threadpool
from app.api.schemas import SpeechRequest
from app.config import get_settings
from app.engine.kokoro_engine import KokoroEngine, SAMPLE_RATE
from app.utils.audio import to_wav_bytes
from app.ws.handler import websocket_session

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("kokoro-zh")
REQUESTS = Counter("tts_requests_total", "TTS requests", ["endpoint","status"])
SYNTH_SECONDS = Histogram("tts_synthesis_seconds", "Synthesis wall time")

@asynccontextmanager
async def lifespan(app: FastAPI):
    cfg = get_settings()
    engine = KokoroEngine(cfg.model_repo, cfg.model_dir, cfg.device)
    logger.info("Loading %s", cfg.model_repo)
    await run_in_threadpool(engine.load)
    app.state.engine = engine
    logger.info("Model ready: %s", engine.info())
    yield

app = FastAPI(title="Kokoro Chinese Realtime TTS", version="1.0.1", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="web"), name="static")

@app.get("/")
async def index():
    return FileResponse("web/index.html")

@app.get("/health")
async def health(request: Request):
    engine = getattr(request.app.state, "engine", None)
    return {"status":"ok" if engine else "loading","engine":engine.info() if engine else None}

@app.get("/v1/models")
async def models():
    return {"data":[{"id":"kokoro-zh","object":"model","repo_id":get_settings().model_repo}]}

@app.get("/v1/voices")
async def voices(request: Request):
    engine = request.app.state.engine
    return {"data":engine.list_voices(),"default":get_settings().default_voice}

@app.post("/v1/audio/speech")
async def speech(body: SpeechRequest, request: Request):
    engine = request.app.state.engine
    voice = body.voice or get_settings().default_voice
    if body.response_format.lower() != "wav":
        raise HTTPException(400,"V1.0 supports response_format=wav only")
    started = time.perf_counter()
    try:
        audio = await run_in_threadpool(engine.synthesize, body.input, voice, body.speed)
        elapsed = time.perf_counter()-started
        SYNTH_SECONDS.observe(elapsed)
        REQUESTS.labels("http","success").inc()
        return Response(to_wav_bytes(audio,SAMPLE_RATE),media_type="audio/wav",
                        headers={"X-Audio-Sample-Rate":str(SAMPLE_RATE),
                                 "X-Synthesis-Seconds":f"{elapsed:.4f}"})
    except Exception as exc:
        REQUESTS.labels("http","error").inc()
        logger.exception("HTTP synthesis failed")
        raise HTTPException(500,str(exc)) from exc

@app.get("/metrics")
async def metrics():
    return Response(generate_latest(),media_type=CONTENT_TYPE_LATEST)

@app.websocket("/ws")
async def ws_endpoint(websocket: WebSocket):
    await websocket_session(websocket,websocket.app.state.engine,get_settings())
