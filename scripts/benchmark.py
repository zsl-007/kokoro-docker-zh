import argparse
import time
from app.config import get_settings
from app.engine.kokoro_engine import KokoroEngine, SAMPLE_RATE

parser = argparse.ArgumentParser()
parser.add_argument("--text", default="你好，欢迎使用 Kokoro 中文语音合成。")
args = parser.parse_args()
cfg = get_settings()
engine = KokoroEngine(cfg.model_repo, cfg.model_dir, cfg.device)
t0=time.perf_counter(); engine.load(); load_time=time.perf_counter()-t0
t1=time.perf_counter(); audio=engine.synthesize(args.text,cfg.default_voice); synth_time=time.perf_counter()-t1
duration=len(audio)/SAMPLE_RATE
print({"device":engine.device,"model_load_seconds":round(load_time,3),
       "synthesis_seconds":round(synth_time,3),"audio_seconds":round(duration,3),
       "rtf":round(synth_time/duration,3) if duration else None})
