import os

# Set the Hugging Face cache before importing Kokoro / huggingface_hub.
_model_dir = os.environ.get("MODEL_DIR", "/models")
os.environ.setdefault("HF_HOME", os.path.join(_model_dir, "hf"))
