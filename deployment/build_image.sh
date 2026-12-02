#!/usr/bin/env bash
# C 负责：一键构建并导出 Docker 镜像 tar.gz（交给老师的交付物之一）。
# 用法：bash deployment/build_image.sh [镜像名] [输出tar.gz路径]
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE="${1:-smart-photo-selector:latest}"
TAR="${2:-$ROOT/deployment/build/smart-photo-selector.tar.gz}"

mkdir -p "$ROOT/deployment/build"

echo "[1/2] docker build -> $IMAGE"
docker build -f "$ROOT/deployment/Dockerfile" -t "$IMAGE" "$ROOT"

echo "[2/2] docker save -> $TAR"
docker save "$IMAGE" | gzip -c > "$TAR"

echo "完成：$TAR"
echo "导入运行：docker load -i $TAR && docker run --rm -p 8000:8000 $IMAGE"
