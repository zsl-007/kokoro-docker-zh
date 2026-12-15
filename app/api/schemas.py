from pydantic import BaseModel, Field

class SpeechRequest(BaseModel):
    model: str = "kokoro-zh"
    input: str = Field(min_length=1, max_length=12000)
    voice: str | None = None
    speed: float = Field(default=1.0, ge=0.5, le=2.0)
    response_format: str = "wav"
