import io
import numpy as np
import soundfile as sf

def to_wav_bytes(audio: np.ndarray, sample_rate: int = 24000) -> bytes:
    stream = io.BytesIO()
    sf.write(stream, audio, sample_rate, format="WAV", subtype="PCM_16")
    return stream.getvalue()

def to_pcm16(audio: np.ndarray) -> bytes:
    return (np.clip(audio, -1.0, 1.0) * 32767.0).astype("<i2").tobytes()
