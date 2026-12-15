import requests

base = "http://localhost:8880"
requests.get(f"{base}/health", timeout=10).raise_for_status()
response = requests.post(f"{base}/v1/audio/speech", json={
    "input": "你好，欢迎使用 Kokoro。Hello world!",
    "voice": "zf_001", "speed": 1.0,
}, timeout=180)
response.raise_for_status()
assert response.headers.get("content-type", "").startswith("audio/wav")
open("test-output.wav", "wb").write(response.content)
print("HTTP TTS OK:", len(response.content), "bytes")
