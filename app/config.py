from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    model_repo: str = "hexgrad/Kokoro-82M-v1.1-zh"
    model_dir: str = "/models"
    default_voice: str = "zf_001"
    device: str = "auto"
    host: str = "0.0.0.0"
    port: int = 8880
    max_text_length: int = Field(default=12000, ge=256, le=100000)
    comma_split_length: int = Field(default=48, ge=8, le=1000)
    silence_flush_seconds: float = Field(default=0.8, ge=0.1, le=10)
    audio_frame_bytes: int = Field(default=8192, ge=1024, le=65536)

@lru_cache
def get_settings() -> Settings:
    return Settings()
