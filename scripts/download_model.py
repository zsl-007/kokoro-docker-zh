"""Warm the Hugging Face cache by loading the selected Kokoro model."""
from app.config import get_settings
from app.engine.kokoro_engine import KokoroEngine

if __name__ == "__main__":
    cfg = get_settings()
    engine = KokoroEngine(cfg.model_repo, cfg.model_dir, cfg.device)
    engine.load()
    print(engine.info())
