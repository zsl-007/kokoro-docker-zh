# Kokoro Docker 中文实时 TTS

基于官方 Kokoro-82M-v1.1-zh PyTorch 模型，提供中文 / 中英混合 HTTP TTS、WebSocket 增量输入、浏览器 Demo，以及 CPU / NVIDIA GPU Docker 部署。

> V1.0 的实时模式是增量接收文本、按标点切句、逐段推理并分块回传 PCM；Kokoro 本身不是逐字符或逐采样点的 token-level 流式模型。

## 启动

CPU:
```bash
docker compose -f docker-compose.cpu.yml up --build
```

NVIDIA GPU（需 NVIDIA Driver 与 Container Toolkit）:
```bash
docker compose -f docker-compose.gpu.yml up --build
```

打开 http://localhost:8880。首次启动从 Hugging Face 下载模型，缓存持久化在 `kokoro-models` volume。可复制 `.env.example` 为 `.env`，设置 `HF_ENDPOINT` 等选项。

## API

- `GET /` Demo
- `GET /health` 健康检查
- `GET /v1/models` 模型信息
- `GET /v1/voices` 音色列表
- `POST /v1/audio/speech` 输入 JSON：`{"input":"你好，Hello world！","voice":"zf_001","speed":1.0}`，返回 WAV
- `GET /metrics` Prometheus 指标
- `WS /ws` 实时语音会话

WebSocket 客户端 JSON 消息：`start`、`text`、`flush`、`finish`、`cancel`。服务端 JSON 事件：`status`、`audio_start`、`audio_end`、`done`、`error`；每个 `audio_start` 后接 binary PCM frame（24 kHz、mono、signed 16-bit little-endian）。详见页面提示与 `app/ws/handler.py`。

## 配置

| 变量 | 默认值 | 说明 |
|---|---|---|
| MODEL_REPO | hexgrad/Kokoro-82M-v1.1-zh | HF 模型仓库 |
| MODEL_DIR | /models | 模型缓存目录 |
| DEFAULT_VOICE | zf_001 | 默认音色 |
| DEVICE | auto | auto / cpu / cuda |
| PORT | 8880 | 服务端口 |
| MAX_TEXT_LENGTH | 12000 | 单会话缓冲上限 |
| COMMA_SPLIT_LENGTH | 48 | 逗号类标点切分阈值 |
| SILENCE_FLUSH_SECONDS | 0.8 | 输入停顿自动 flush 秒数 |
| AUDIO_FRAME_BYTES | 8192 | PCM frame 字节数 |
| HF_ENDPOINT | 空 | 可选 HF 镜像 endpoint |

## 本地开发和测试

先按硬件安装 PyTorch，再执行 `pip install -r requirements.txt`，然后 `uvicorn app.main:app --port 8880`。测试：`pip install -r requirements-dev.txt && pytest -q`。模型集成测试和 benchmark 需实际下载/加载模型。

## 说明

一个进程加载一个模型实例，推理串行化以保护共享 pipeline。GPU 镜像使用 PyTorch CUDA 12.4 runtime 基础镜像；请确认宿主机 NVIDIA 驱动兼容。实际吞吐、延迟和显存占用应在目标硬件实测。模型权重不纳入 Git，请遵循模型与依赖许可证。
