"""文件与路径工具（C 负责）。

上传保存、校验、本地路径转 /static URL，与 main.py 挂载的 /static 对应。
"""

import re
import unicodedata
from pathlib import Path

from fastapi import UploadFile

from ..core.config import (
    ALLOWED_IMAGE_EXTENSIONS,
    CANDIDATE_DIR,
    MAX_FILE_SIZE_MB,
    MAX_IMAGE_COUNT,
    MIN_IMAGE_COUNT,
    OUTPUT_DIR,
    STORAGE_DIR,
    THUMBNAIL_DIR,
    UPLOAD_DIR,
)
from ..core.exceptions import ApiError


def ensure_dirs() -> None:
    """建好 storage 子目录（保留 .gitkeep，不提交真实图片）。"""
    for directory in (UPLOAD_DIR, CANDIDATE_DIR, OUTPUT_DIR, THUMBNAIL_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def _safe_name(name: str) -> str:
    """保留中文，去掉路径分隔符与危险字符，避免覆盖与路径穿越。"""
    name = unicodedata.normalize("NFKC", Path(name).name)
    name = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff._-]", "_", name).strip("._")
    return name or "image"


def save_uploads(files: list[UploadFile], task_id: str) -> list[Path]:
    """校验并保存上传图片，返回保存后的磁盘路径列表。

    image_id 由 A 的 preprocess_images 用 path.stem 生成，
    所以这里保留原始文件名（只做安全化），便于回映射测试集 ID。
    """
    if not (MIN_IMAGE_COUNT <= len(files) <= MAX_IMAGE_COUNT):
        raise ApiError(422, f"图片数量需在 {MIN_IMAGE_COUNT} 到 {MAX_IMAGE_COUNT} 张之间")

    task_dir = UPLOAD_DIR / task_id
    task_dir.mkdir(parents=True, exist_ok=True)

    saved: list[Path] = []
    # 用 casefold 后的完整文件名判重：Windows/macOS 文件系统大小写不敏感，
    # 仅比较原始字符串会让 Photo.jpg 与 photo.jpg 写到同一路径造成覆盖。
    used: set[str] = set()
    for upload in files:
        original = upload.filename or "image.jpg"
        ext = Path(original).suffix.lower()
        if ext not in ALLOWED_IMAGE_EXTENSIONS:
            raise ApiError(415, f"不支持的图片格式：{ext or original}")

        content = upload.file.read()
        if len(content) > MAX_FILE_SIZE_MB * 1024 * 1024:
            raise ApiError(413, f"单张图片不能超过 {MAX_FILE_SIZE_MB} MB：{original}")

        # image_id 由 A 组在 preprocess_images 中统一分配（基于 path.stem），
        # C 只保留原始文件名、不再追加后缀，否则会与 A 的唯一 ID 分配冲突。
        # 完全同名时放进 dup_N 子目录避免覆盖，同时保持 stem 不变。
        stem = _safe_name(Path(original).stem)
        filename = f"{stem}{ext}"
        name_key = filename.casefold()
        dest_dir = task_dir
        if name_key in used:
            idx = 2
            while (task_dir / f"dup_{idx}" / filename).exists():
                idx += 1
            dest_dir = task_dir / f"dup_{idx}"
            dest_dir.mkdir(parents=True, exist_ok=True)
        used.add(name_key)

        dest = dest_dir / filename
        dest.write_bytes(content)
        saved.append(dest)
    return saved


def path_to_url(path: str | Path) -> str:
    """把 storage 下的绝对路径转成前端可访问的 /static/... URL。"""
    p = Path(path)
    try:
        rel = p.resolve().relative_to(STORAGE_DIR.resolve())
        return "/static/" + rel.as_posix()
    except ValueError:
        return "/static/" + p.name
