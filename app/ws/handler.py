import asyncio
import json
import logging
import time
import uuid
from starlette.concurrency import run_in_threadpool
from app.engine.kokoro_engine import SAMPLE_RATE
from app.utils.audio import to_pcm16
from app.ws.buffer import TextBuffer

logger = logging.getLogger("kokoro-zh.ws")

async def websocket_session(ws, engine, settings):
    await ws.accept()
    session_id = str(uuid.uuid4())
    buffer = TextBuffer(settings.comma_split_length, settings.max_text_length)
    voice, speed, sequence = settings.default_voice, 1.0, 0
    last_input = time.monotonic()
    await ws.send_json({"type":"status","state":"connected","session_id":session_id,
                        "sample_rate":SAMPLE_RATE,"channels":1,"format":"pcm_s16le"})

    async def emit_clause(clause):
        nonlocal sequence
        if not clause.strip():
            return
        current = sequence
        sequence += 1
        await ws.send_json({"type":"status","state":"synthesizing","sequence":current})
        started = time.perf_counter()
        audio = await run_in_threadpool(engine.synthesize, clause, voice, speed)
        pcm = to_pcm16(audio)
        await ws.send_json({"type":"audio_start","sequence":current,"sample_rate":SAMPLE_RATE,
                            "channels":1,"format":"pcm_s16le","text":clause})
        for offset in range(0, len(pcm), settings.audio_frame_bytes):
            await ws.send_bytes(pcm[offset:offset + settings.audio_frame_bytes])
        await ws.send_json({"type":"audio_end","sequence":current,"audio_bytes":len(pcm),
                            "synthesis_seconds":round(time.perf_counter()-started,4)})

    async def emit_many(clauses):
        for clause in clauses:
            await emit_clause(clause)

    try:
        while True:
            try:
                raw = await asyncio.wait_for(ws.receive_text(), timeout=0.2)
            except asyncio.TimeoutError:
                if buffer.value and time.monotonic()-last_input >= settings.silence_flush_seconds:
                    await emit_many(buffer.flush())
                continue
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await ws.send_json({"type":"error","message":"Invalid JSON"})
                continue
            kind = msg.get("type")
            if kind == "start":
                voice = str(msg.get("voice") or settings.default_voice)
                speed = float(msg.get("speed", 1.0))
                if not 0.5 <= speed <= 2.0:
                    await ws.send_json({"type":"error","message":"speed must be between 0.5 and 2.0"})
                    continue
                buffer.clear()
                await ws.send_json({"type":"status","state":"started","voice":voice,"speed":speed})
            elif kind == "text":
                value = msg.get("text", "")
                if not isinstance(value, str):
                    await ws.send_json({"type":"error","message":"text must be a string"})
                    continue
                try:
                    await emit_many(buffer.append(value))
                    last_input = time.monotonic()
                except ValueError as exc:
                    await ws.send_json({"type":"error","message":str(exc)})
                    buffer.clear()
            elif kind == "flush":
                await emit_many(buffer.flush())
            elif kind == "finish":
                await emit_many(buffer.flush())
                await ws.send_json({"type":"done","session_id":session_id,"segments":sequence})
                break
            elif kind == "cancel":
                buffer.clear()
                await ws.send_json({"type":"done","session_id":session_id,"cancelled":True,"segments":sequence})
                break
            else:
                await ws.send_json({"type":"error","message":f"Unknown message type: {kind}"})
    except Exception:
        logger.exception("WebSocket session failed: %s", session_id)
        try:
            await ws.send_json({"type":"error","message":"Synthesis session failed"})
        except Exception:
            pass
    finally:
        try:
            await ws.close()
        except Exception:
            pass
