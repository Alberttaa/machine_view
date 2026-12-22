"""系统配置（C 负责）。

路径常量 + 上传限制，打包时可通过环境变量覆盖。
"""

import os
from pathlib import Path

# backend/app/core/config.py -> parents[3] 就是仓库根目录
ROOT_DIR = Path(__file__).resolve().parents[3]
STORAGE_DIR = Path(os.getenv("SPS_STORAGE_DIR", ROOT_DIR / "storage"))
UPLOAD_DIR = STORAGE_DIR / "uploads"
CANDIDATE_DIR = STORAGE_DIR / "candidates"
OUTPUT_DIR = STORAGE_DIR / "outputs"
THUMBNAIL_DIR = STORAGE_DIR / "thumbnails"
CHECKPOINT_DIR = Path(os.getenv("SPS_CHECKPOINT_DIR", ROOT_DIR / "models" / "checkpoints"))
# B 训练好的偏好模型配置（可选）：权重到位后自动启用，缺失时回退到规则基线。
# 设为 "0" 可强制关闭，设为 "1" 且权重缺失时会让任务失败（用于验收部署完整性）。
LEARNED_PREFERENCE = os.getenv("SPS_LEARNED_PREFERENCE", "auto").lower() in ("1", "true", "auto")
LEARNED_PREFERENCE_REQUIRED = os.getenv("SPS_LEARNED_PREFERENCE", "auto").lower() in ("1", "true")
PAIRWISE_CHECKPOINT = Path(
    os.getenv("SPS_PAIRWISE_CHECKPOINT", CHECKPOINT_DIR / "phototriage_pairwise.json")
)
# Docker 单容器部署时，前端 npm run build 的产物放在这里，由 FastAPI 同源托管。
FRONTEND_DIST_DIR = Path(os.getenv("SPS_FRONTEND_DIST", ROOT_DIR / "frontend" / "dist"))

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_FILE_SIZE_MB = int(os.getenv("SPS_MAX_FILE_MB", "20"))
# 老师给的 testA 中存在只有 1 张编号候选的组（A03/A18），因此下限设为 1。
MIN_IMAGE_COUNT = 1
MAX_IMAGE_COUNT = 30

# 和模型一起存放，避免写到用户目录或 PyInstaller 的临时解压目录。
PREFERENCE_DIR = Path(os.getenv("SPS_PREFERENCE_DIR", ROOT_DIR / "models" / "preferences"))
PREFERENCE_DB = PREFERENCE_DIR / "personal_models.sqlite3"

# 前端轮询的任务状态机阶段文案（与前端 ProcessStepper 对齐）
STAGE_TEXTS = {
    "pending": "任务排队中",
    "cropping": "候选图片生成中",
    "preprocessing": "图片预处理中",
    "quality": "图片质量筛查中",
    "scoring": "美学评分中",
    "confidence": "置信度评估中",
    "preference": "偏好比较中",
    "explaining": "生成推荐理由中",
    "completed": "处理完成",
    "all_poor": "全部候选未通过质量筛查",
    "failed": "处理失败",
}
