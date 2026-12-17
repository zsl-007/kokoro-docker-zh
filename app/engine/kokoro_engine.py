import threading
from pathlib import Path
import numpy as np
import torch
from kokoro import KModel, KPipeline
from app.engine.device import resolve_device

SAMPLE_RATE = 24000


def discover_voices(model_dir: Path):
    """Discover every locally mounted Kokoro voice pack."""
    voice_dir = model_dir / "voices"
    voices = []
    labels = {
        "zf": ("中文女声", "zh"),
        "zm": ("中文男声", "zh"),
        "af": ("英文女声", "en"),
        "am": ("英文男声", "en"),
        "bf": ("英式女声", "en"),
        "bm": ("英式男声", "en"),
    }
    if voice_dir.is_dir():
        for path in sorted(voice_dir.glob("*.pt"), key=lambda item: item.stem):
            voice_id = path.stem
            prefix = voice_id.split("_", 1)[0]
            label, language = labels.get(prefix, ("Kokoro 音色", "unknown"))
            suffix = voice_id.split("_", 1)[1] if "_" in voice_id else voice_id
            voices.append({
                "id": voice_id,
                "name": f"{label} {suffix}",
                "language": language,
                "local": True,
            })
    return voices


class KokoroEngine:
    def __init__(self, model_repo: str, model_dir: str, device: str = "auto"):
        self.model_repo = model_repo
        self.model_dir = Path(model_dir)
        self.device = resolve_device(device)
        self.lock = threading.Lock()
        self.model = self.zh_pipeline = self.en_pipeline = None
        self.local_model = False

    def list_voices(self):
        return discover_voices(self.model_dir)

    def load(self):
        self.model_dir.mkdir(parents=True, exist_ok=True)
        config_path = self.model_dir / "config.json"
        checkpoint_path = self.model_dir / "kokoro-v1_1-zh.pth"
        local_files = config_path.is_file() and checkpoint_path.is_file()

        if local_files:
            # Use manually supplied model files; this path does not contact Hugging Face.
            self.model = KModel(
                repo_id=self.model_repo,
                config=str(config_path),
                model=str(checkpoint_path),
            ).to(self.device).eval()
            self.local_model = True
        else:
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
        voice_file = self.model_dir / "voices" / f"{voice}.pt"
        if self.local_model and voice_file.is_file():
            voice_arg = str(voice_file)
        else:
            voice_arg = voice
        with self.lock, torch.inference_mode():
            outputs = []
            for result in self.zh_pipeline(text, voice=voice_arg, speed=speed):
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
            "model_source": "local" if self.local_model else "huggingface",
            "local_voice_count": len(self.list_voices()),
        }
