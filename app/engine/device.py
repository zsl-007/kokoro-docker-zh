import torch

def resolve_device(requested: str) -> str:
    requested = requested.lower()
    if requested == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if requested == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("DEVICE=cuda was requested, but CUDA is not available")
    if requested not in {"cpu", "cuda"}:
        raise ValueError("DEVICE must be auto, cpu, or cuda")
    return requested
