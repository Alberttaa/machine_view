"""反馈保存（C 负责）。

P0 用 JSON 文件落盘（storage/outputs/feedback.json），无需数据库即可跑通。
保存的记录既供 /preferences 展示，也作为 user_preferences 传给 B 的偏好比较。
"""

import json
import threading
import uuid
from datetime import datetime
from typing import Any

from ..core.config import FEEDBACK_FILE
from ..utils.file_utils import ensure_dirs

_LOCK = threading.Lock()


def load_all() -> list[dict[str, Any]]:
    """读取全部反馈记录；文件不存在或损坏时返回空列表。"""
    if not FEEDBACK_FILE.exists():
        return []
    try:
        data = json.loads(FEEDBACK_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def save(task_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    """保存一条反馈并返回它。字段用 recommended_id / selected_id。"""
    record = {
        "feedback_id": f"feedback_{uuid.uuid4().hex[:8]}",
        "task_id": task_id,
        "recommended_id": payload.get("recommended_id"),
        "selected_id": payload.get("selected_id"),
        "feedback_type": payload.get("feedback_type", "accept"),
        "reason": payload.get("reason"),
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    with _LOCK:
        ensure_dirs()
        records = load_all()
        records.append(record)
        FEEDBACK_FILE.write_text(
            json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return record


def summarize() -> dict[str, Any]:
    """给 GET /preferences 用的统计。"""
    records = load_all()
    by_type: dict[str, int] = {}
    for record in records:
        kind = record.get("feedback_type", "accept")
        by_type[kind] = by_type.get(kind, 0) + 1
    return {
        "sample_count": len(records),
        "accept_count": by_type.get("accept", 0),
        "override_count": by_type.get("override", 0),
        "manual_select_count": by_type.get("manual_select", 0),
        "records": records,
    }
