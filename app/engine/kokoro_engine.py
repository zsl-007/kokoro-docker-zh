import threading
from pathlib import Path
import numpy as np
import torch
from kokoro import KModel, KPipeline
from app.engine.device import resolve_device

SAMPLE_RATE = 24000
SUPPORTED_VOICES = [
    {"id":"zf_001","name":"中文女声 001","language":"zh"},
    {"id":"zf_002","name":"中文女声 002","language":"zh"},
    {"id":"zm_010","name":"中文男声 010","language":"zh"},
    {"id":"af_maple","name":"English female Maple","language":"en"},
    {"id":"af_sol","name":"English female Sol","language":"en"},
    {"id":"bf_vale","name":"English female Vale","language":"en"},
]

class KokoroEngine:
    def __init__(self, model_repo: str, model_dir: str, device: str = "auto"):
        self.model_repo = model_repo
        self.model_dir = Path(model_dir)
        self.device = resolve_device(device)
        self.lock = threading.Lock()
        self.model = self.zh_pipeline = self.en_pipeline = None

    def load(self):
        self.model_dir.mkdir(parents=True, exist_ok=True)
        # KModel currently has no device constructor argument; move the module explicitly.
        self.model = KModel(repo_id=self.model_repo).to(self.device).eval()
        self.en_pipeline = KPipeline(lang_code="a", repo_id=self.model_repo, model=False)
        def en_callable(text: str):
            return next(self.en_pipeline(text)).phonemes
        self.zh_pipeline = KPipeline(
            lang_code="z", repo_id=self.model_repo, model=self.model,
            en_callable=en_callable,
        )

    def synthesize(self, text: str, voice: str, speed: float = 1.0) -> np.ndarray:
        if self.zh_pipeline is None:
            raise RuntimeError("Model is not loaded")
        if not 0.5 <= speed <= 2.0:
            raise ValueError("speed must be between 0.5 and 2.0")
        with self.lock, torch.inference_mode():
            outputs = []
            for result in self.zh_pipeline(text, voice=voice, speed=speed):
                audio = result.audio
                if audio is not None:
                    if isinstance(audio, torch.Tensor):
                        audio = audio.detach().cpu().numpy()
                    outputs.append(np.asarray(audio, dtype=np.float32).reshape(-1))
            return np.concatenate(outputs) if outputs else np.zeros(0, dtype=np.float32)

    def info(self):
        return {
            "repo_id": self.model_repo, "device": self.device,
            "cuda_available": torch.cuda.is_available(),
            "cuda_device": torch.cuda.get_device_name(0) if self.device == "cuda" else None,
            "sample_rate": SAMPLE_RATE,
        }
