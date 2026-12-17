# Kokoro Docker 中文实时 TTS

基于官方 Kokoro-82M-v1.1-zh PyTorch 模型，提供中文 / 中英混合 HTTP TTS、WebSocket 增量输入、浏览器 Demo，以及 CPU / NVIDIA GPU Docker 部署。

> V1.0 的实时模式是增量接收文本、按标点切句、逐段推理并分块回传 PCM；Kokoro 本身不是逐字符或逐采样点的 token-level 流式模型。

## Docker 部署（推荐：docker build / docker run）

以下命令不依赖 Docker Compose。如果已将官方模型文件放在项目根目录的 `models/`（包含 `config.json`、`kokoro-v1_1-zh.pth` 和 `voices/*.pt`），容器会优先从该目录加载。镜像构建前需要准备 spaCy `en_core_web_sm` 3.8.0 的本地 wheel（见下方“准备 spaCy 模型 wheel”）；CPU 和 GPU Dockerfile 都从本地文件安装，不会在 Docker 构建阶段访问 GitHub Releases。Python 依赖使用阿里云 PyPI 镜像；CPU 版 PyTorch 从 PyTorch CPU wheel 源安装，GPU 版 PyTorch 2.7.0 CUDA 12.8 wheel 从 PyTorch CUDA wheel 源安装。上述命令通过 bind mount 将本地模型目录只读挂载到容器 `/models`。若没有本地模型文件，则回退到 Hugging Face Hub 下载。

### 准备 spaCy 模型 wheel（CPU / GPU 共用）

在项目根目录执行一次：

```bash
mkdir -p vendor

curl -fL --retry 3 \
  -o vendor/en_core_web_sm-3.8.0-py3-none-any.whl \
  https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl

# 确认文件存在且大小合理（约十余 MB）
ls -lh vendor/en_core_web_sm-3.8.0-py3-none-any.whl
```

该 wheel 不提交到 Git 仓库；请在每台构建镜像的机器上准备一次。准备完成后，CPU / GPU 镜像构建过程无需再从 GitHub 下载 spaCy 模型。如果服务器无法访问 GitHub，可先在可联网机器下载该 wheel，再通过 scp 等方式复制到服务器项目根目录的 `vendor/` 下，确保文件名完全一致。

### CPU

在项目根目录执行：

```bash
# 可选：创建环境配置文件。HF_ENDPOINT 不需要设置，默认使用官方 Hugging Face 地址。
cp .env.example .env

# 构建 CPU 镜像
docker build -f docker/Dockerfile.cpu -t kokoro-docker-zh:cpu .

# 启动容器
docker run -d \
  --name kokoro-zh \
  --restart unless-stopped \
  -p 8880:8880 \
  --env-file .env \
  -e DEVICE=cpu \
  -e MODEL_DIR=/models \
  -e HF_HOME=/tmp/hf \
  -e HF_HUB_OFFLINE=1 \
  -v "$(pwd)/models:/models:ro" \
  kokoro-docker-zh:cpu

# 查看首次启动日志（模型下载完成后服务才会就绪）
docker logs -f kokoro-zh
```

如果不需要自定义环境变量，可以不创建 `.env`，并从 `docker run` 命令中删除 `--env-file .env`。

### NVIDIA GPU

GPU 镜像采用 `python:3.11-slim` 作为基础镜像，不再下载数 GB 的 PyTorch Conda 基础镜像。安装 PyTorch 2.7.0 的 CUDA 12.8 wheel；PyTorch 2.7 起提供 NVIDIA Blackwell 架构（包括 RTX 50 系列的 `sm_120`）支持。选择 2.7.0 是因为当前 Transformers 版本要求 PyTorch >= 2.6，同时 PyTorch 2.6.0 CUDA 12.4 wheel 不支持 RTX 5080 的 `sm_120`。宿主机负责提供 NVIDIA 驱动，容器通过 NVIDIA Container Toolkit 使用 GPU。宿主机仍需安装兼容 CUDA 12.8 的 NVIDIA Driver 和 NVIDIA Container Toolkit，并确认以下命令可以正常执行：

```bash
docker run --rm --gpus all nvidia/cuda:12.8.1-base-ubuntu22.04 nvidia-smi
```

构建 GPU 镜像时，PyTorch wheel 从 `https://download.pytorch.org/whl/cu128` 获取；其他 Python 依赖使用阿里云 PyPI 镜像。注意：基础镜像变小不代表整个镜像不再包含 CUDA 用户态库，CUDA 版 PyTorch wheel 及其依赖仍会占用较多空间。

```bash
cp .env.example .env

docker build -f docker/Dockerfile.gpu -t kokoro-docker-zh:gpu .

docker run -d \
  --name kokoro-zh \
  --restart unless-stopped \
  --gpus all \
  -p 8880:8880 \
  --env-file .env \
  -e DEVICE=cuda \
  -e MODEL_DIR=/models \
  -e HF_HOME=/tmp/hf \
  -e HF_HUB_OFFLINE=1 \
  -v "$(pwd)/models:/models:ro" \
  kokoro-docker-zh:gpu

docker logs -f kokoro-zh
```

CPU 和 GPU 容器使用相同的容器名及端口；切换版本前先停止并删除旧容器：

```bash
docker rm -f kokoro-zh
```

### 验证服务

```bash
curl http://localhost:8880/health
curl http://localhost:8880/v1/voices
```

浏览器打开 http://localhost:8880 使用 Demo。网页会自动读取服务器 `MODEL_DIR/voices/` 下全部 `.pt` 文件并填充音色选择器，无需在代码中手动登记；新增或删除音色文件后刷新页面即可。

### 常用容器管理命令

```bash
docker ps
docker logs -f kokoro-zh
docker restart kokoro-zh
docker stop kokoro-zh
docker start kokoro-zh
docker rm -f kokoro-zh
```

### Hugging Face 网络配置

默认直接使用官方 endpoint，不要在 `.env` 中写空的 `HF_ENDPOINT=`。如需镜像站，必须设置完整 URL，例如：

```dotenv
HF_ENDPOINT=https://your-huggingface-mirror.example
```

如果之前已按旧版示例创建了包含 `HF_ENDPOINT=` 的 `.env`，本版本应用会自动忽略空值；也可以手动删除该行。若 endpoint 不为空但缺少 `http://` 或 `https://`，应用会在启动时给出明确配置错误。

## Docker Compose（可选）

如果你习惯 Compose，也可以继续使用：

```bash
docker compose -f docker-compose.cpu.yml up --build
# 或
docker compose -f docker-compose.gpu.yml up --build
```

使用 Compose 构建前，同样需要先按上文准备 `vendor/en_core_web_sm-3.8.0-py3-none-any.whl`。

## API

- `GET /` Demo
- `GET /health` 健康检查
- `GET /v1/models` 模型信息
- `GET /v1/voices` 自动扫描本地音色目录并返回音色列表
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
| HF_ENDPOINT | 未设置 | 可选 HF 镜像 endpoint，必须是完整 URL |

## 本地开发和测试

先按硬件安装 PyTorch，再执行 `pip install -r requirements.txt`，然后 `uvicorn app.main:app --port 8880`。测试：`pip install -r requirements-dev.txt && pytest -q`。模型集成测试和 benchmark 需实际下载/加载模型。

## 说明

一个进程加载一个模型实例，推理串行化以保护共享 pipeline。GPU 镜像基于 Python 3.11 slim，并安装 PyTorch 2.7.0 CUDA 12.8 wheel；该版本提供 Blackwell GPU 架构支持。宿主机提供 NVIDIA 驱动，容器通过 NVIDIA Container Toolkit 访问 GPU。实际吞吐、延迟和显存占用应在目标硬件实测。模型权重不纳入 Git，请遵循模型与依赖许可证。
