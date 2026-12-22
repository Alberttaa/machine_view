"""任务状态管理（C 负责）。

P0 用内存 dict 保存任务（打包单进程足够）；状态机与前端 TaskStatus 对齐。
后台线程执行 selection_service.run_pipeline()，逐阶段推进 progress。
"""

import threading
import uuid
from datetime import datetime
from typing import Any, Optional

from ..core.config import (
    LEARNED_PREFERENCE,
    LEARNED_PREFERENCE_REQUIRED,
    PAIRWISE_CHECKPOINT,
    STAGE_TEXTS,
)
from ..core.exceptions import ApiError
from . import feedback_service
from .selection_service import run_pipeline

# task_id -> 任务字典（含 status / progress / result 等）
_TASKS: dict[str, dict[str, Any]] = {}
_LOCK = threading.Lock()

# 阶段 -> 进度上限（单调不减）
_STAGE_PROGRESS = {
    "pending": 5,
    "cropping": 20,
    "preprocessing": 35,
    "quality": 50,
    "scoring": 68,
    "confidence": 80,
    "preference": 90,
    "explaining": 96,
    "completed": 100,
    "all_poor": 100,
    "failed": 100,
}


def create_task(image_count: int, params: dict[str, Any]) -> str:
    """建任务并返回 task_id。"""
    task_id = f"task_{uuid.uuid4().hex}"
    now = datetime.now().isoformat(timespec="seconds")
    with _LOCK:
        _TASKS[task_id] = {
            "task_id": task_id,
            "profile_id": params.get("profile_id", "default"),
            "status": "pending",
            "progress": 5,
            "current_stage": STAGE_TEXTS["pending"],
            "processed_count": 0,
            "total_count": image_count,
            "preference_triggered": False,
            "ranking_method": params.get("ranking_method", "local_fusion"),
            "message": "任务已创建，等待处理",
            "error": None,
            "params": dict(params),
            "created_at": now,
            "result": None,
        }
    return task_id


def get_task(task_id: str, profile_id: str = "default") -> Optional[dict[str, Any]]:
    """返回任务状态快照（不含内部 params / result）。"""
    with _LOCK:
        task = _TASKS.get(task_id)
        if task is None or task["profile_id"] != profile_id:
            return None
        return {k: v for k, v in task.items() if k not in ("params", "result", "raw", "profile_id")}


def _get_raw(task_id: str) -> Optional[dict[str, Any]]:
    with _LOCK:
        return _TASKS.get(task_id)


def _set_stage(task_id: str, stage: str) -> None:
    """按阶段名推进状态与进度，保证 progress 单调不减。"""
    with _LOCK:
        task = _TASKS.get(task_id)
        if task is None:
            return
        target = _STAGE_PROGRESS.get(stage, task["progress"])
        task["status"] = stage
        if stage == "preference":
            task["preference_triggered"] = True
        task["progress"] = max(task["progress"], target)
        task["current_stage"] = STAGE_TEXTS.get(stage, stage)
        task["message"] = STAGE_TEXTS.get(stage, stage)


def _mark_done(task_id: str, result: dict[str, Any], raw: dict[str, Any] | None = None) -> None:
    with _LOCK:
        task = _TASKS.get(task_id)
        if task is None:
            return
        status = result.get("status", "completed")
        task["status"] = status
        task["progress"] = 100
        task["current_stage"] = STAGE_TEXTS.get(status, "处理完成")
        task["message"] = result.get("message") or STAGE_TEXTS.get(status, "处理完成")
        task["preference_triggered"] = bool(result.get("preference_triggered"))
        task["preference_reason"] = result.get("preference_reason")
        task["processed_count"] = task["total_count"]
        task["result"] = result
        task["raw"] = raw


def _mark_failed(task_id: str, error: str) -> None:
    with _LOCK:
        task = _TASKS.get(task_id)
        if task is None:
            return
        task["status"] = "failed"
        task["progress"] = 100
        task["current_stage"] = STAGE_TEXTS["failed"]
        task["message"] = "处理失败"
        task["error"] = error


def mark_failed(task_id: str, error: str) -> None:
    """供 API 层在保存图片失败时把任务标记为 failed。"""
    _mark_failed(task_id, error)


def start_task(task_id: str, image_paths: list[str]) -> None:
    """启动后台线程执行选片；run_pipeline 抛异常时落 failed 状态。"""
    task = _get_raw(task_id)
    if task is None:
        return
    params = dict(task["params"])

    def worker():
        try:
            ranking_method = params.get("ranking_method", "local_fusion")
            enable_preference = params.get("enable_preference", True)
            settings = {
                "task_id": task_id,
                "enable_crop": params.get("enable_crop", False),
                "ranking_method": ranking_method,
                "enable_preference": enable_preference,
            }
            if enable_preference:
                settings["personal_model"] = feedback_service.load_model(params.get("profile_id", "default"))
                settings["embedding_cache"] = {}

            def load_pairwise():
                try:
                    from algorithms.preference.pairwise_model import load_pairwise_predictor

                    return load_pairwise_predictor(PAIRWISE_CHECKPOINT)
                except (FileNotFoundError, ValueError) as error:
                    if LEARNED_PREFERENCE_REQUIRED:
                        raise ApiError(500, f"偏好模型权重不可用：{error}") from error
                    print(f"[warn] 偏好模型权重不可用，回退规则基线：{error}")
                    return None

            if enable_preference and LEARNED_PREFERENCE:
                settings["pairwise_factory"] = load_pairwise

            raw = run_pipeline(image_paths, settings, progress=lambda stage: _set_stage(task_id, stage))
            raw["enable_preference"] = enable_preference
            raw["embedding_cache"] = settings.get("embedding_cache", {})

            # result_service 负责把 A/B 的原始结果转成前端结构
            from .result_service import build_result

            result = build_result(task_id, raw)
            _mark_done(task_id, result, raw=raw)
        except Exception as exc:  # noqa: BLE001 - 后台线程必须吞掉异常，落到 failed 状态
            _mark_failed(task_id, f"{type(exc).__name__}: {exc}")

    threading.Thread(target=worker, daemon=True, name=f"selection-{task_id}").start()


def get_result(task_id: str) -> Optional[dict[str, Any]]:
    """取最终结果；未完成时返回 None。"""
    task = _get_raw(task_id)
    if task is None:
        return None
    return task.get("result")


def get_raw_result(task_id: str) -> Optional[dict[str, Any]]:
    """取含 A/B 中间产物的完整结果，供候选详情接口使用。"""
    task = _get_raw(task_id)
    if task is None:
        return None
    return task.get("raw")


def list_task_ids() -> list[str]:
    """返回全部 task_id（供 /history 用）。"""
    with _LOCK:
        return list(_TASKS.keys())


def get_result_summary(task_id: str) -> dict[str, Any]:
    """取用于历史列表的精简结果字段，未完成时返回空字典。

    历史页需要显示选片 ID；结果存在 task["result"] 中（get_task 快照会
    过滤掉该字段），所以这里单独读取。
    """
    result = get_result(task_id) or {}
    return {
        "best_image_id": result.get("best_image_id"),
        "best_candidate_id": result.get("best_candidate_id"),
        "confidence": result.get("confidence"),
    }
