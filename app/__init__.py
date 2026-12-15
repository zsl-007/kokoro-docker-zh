import os

# Set the Hugging Face cache before importing Kokoro / huggingface_hub.
_model_dir = os.environ.get("MODEL_DIR", "/models")
os.environ.setdefault("HF_HOME", os.path.join(_model_dir, "hf"))

# An empty HF_ENDPOINT (commonly left by copying older .env.example files)
# overrides huggingface_hub's default endpoint and produces malformed URLs.
_hf_endpoint = os.environ.get("HF_ENDPOINT", "").strip()
if not _hf_endpoint:
    os.environ.pop("HF_ENDPOINT", None)
elif not _hf_endpoint.startswith(("https://", "http://")):
    raise ValueError(
        "HF_ENDPOINT must be a complete URL starting with https:// or http://; "
        "leave it unset to use https://huggingface.co."
    )
else:
    os.environ["HF_ENDPOINT"] = _hf_endpoint.rstrip("/")
