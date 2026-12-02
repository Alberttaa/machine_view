# C 负责：单容器交付（前端构建产物 + FastAPI 后端 + A/B 算法 + 模型权重）
# 构建上下文必须是仓库根目录：
#   docker build -f deployment/Dockerfile -t smart-photo-selector:latest .
# 注意：algorithms/ 和 models/checkpoints/ 必须在构建前就位；C 分支本地已放置 A/B 源码副本，
# 正式提交前由组长合并 A/B 分支，镜像里不能缺这两个目录。

FROM node:22-alpine AS frontend-build
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --registry=https://registry.npmmirror.com
COPY frontend/ .
RUN npm run build

FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    SPS_FRONTEND_DIST=/app/frontend/dist

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install -r requirements.txt \
    && pip install --index-url https://download.pytorch.org/whl/cpu "torch>=2.6,<3" "torchvision<1" \
    && pip install "setuptools>=77,<81" wheel ftfy regex tqdm \
    && pip install --no-build-isolation "clip @ https://codeload.github.com/openai/CLIP/zip/a1d071733d7111c9c014f024669f959182114e33"

COPY algorithms ./algorithms
COPY backend ./backend
COPY models ./models
COPY --from=frontend-build /app/frontend/dist ./frontend/dist

RUN mkdir -p /app/storage/uploads /app/storage/candidates \
             /app/storage/outputs /app/storage/thumbnails

EXPOSE 8000
CMD ["python", "-m", "uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
