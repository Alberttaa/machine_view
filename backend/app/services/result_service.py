"""结果封装（C 负责）：把 A/B 的原始结果转成前端能直接渲染的结构。

数据链路：
  A 的 candidate  ->  B 的 scored candidate  ->  前端 CandidateInfo
只做字段搬运、路径转 URL、布尔取反，不计算任何分数、不编造理由。
"""

from typing import Any

from ..utils.file_utils import path_to_url


def _to_candidate(item: dict[str, Any]) -> dict[str, Any]:
    """把 B 返回的候选转成前端 CandidateInfo。B 已合并 quality 与 aesthetic 字段。"""
    defects = item.get("defects") or []
    quality_info = {
        "is_valid": item.get("is_valid"),
        "defects": defects,
        "quality_scores": item.get("quality_scores") or {},
        "reason": "、".join(defects) if defects else None,
    }
    return {
        "candidate_id": item.get("candidate_id"),
        "source_image_id": item.get("source_image_id"),
        "image_url": path_to_url(item.get("image_path", "")),
        "candidate_type": item.get("candidate_type", "original"),
        "crop_box": item.get("crop_box"),
        "quality_status": item.get("quality_status", "passed"),
        "quality_info": quality_info,
        "aesthetic_scores": item.get("aesthetic_scores"),
        "fusion_scores": item.get("fusion_scores"),
        "total_score": item.get("total_score"),
        "base_score": item.get("base_score"),
        "personal_adjustment": item.get("personal_adjustment"),
        "rank": item.get("rank"),
        "in_preference": item.get("in_preference"),
    }


def build_result(task_id: str, raw: dict[str, Any]) -> dict[str, Any]:
    """组装前端 GET /tasks/{id}/results 的返回体。"""
    selection = raw["selection"]
    status = selection.get("status", "completed")
    candidates = [_to_candidate(c) for c in selection.get("candidates", [])]
    skipped = [
        {
            "image_id": item.get("image_id"),
            "source_filename": item.get("source_filename"),
            "reason": item.get("reason") or [],
        }
        for item in raw.get("skipped_images", [])
    ]
    triggered = bool(selection.get("preference_triggered"))

    best_image_id = selection.get("best_image_id") if status == "completed" else None
    best_candidate_id = selection.get("best_candidate_id") if status == "completed" else None

    return {
        "task_id": task_id,
        "status": status,
        "best_image_id": best_image_id,
        "best_candidate_id": best_candidate_id,
        "explanation": selection.get("explanation"),
        "explanation_points": None,  # B 未返回结构化要点时保持 null，前端不编造
        "candidates": candidates,
        "skipped_images": skipped,
        "confidence": selection.get("confidence"),
        "preference_skipped": not triggered,
        "preference_triggered": triggered,
        "preference_reason": selection.get("preference_reason"),
        "preference_source": selection.get("preference_source"),
        "personal_sample_count": selection.get("personal_sample_count", 0),
        "processing_time": selection.get("processing_time"),
        "message": selection.get("message"),
    }


def build_candidate_detail(
    task_id: str, candidate_id: str, raw: dict[str, Any]
) -> dict[str, Any] | None:
    """组装 GET /tasks/{id}/candidates/{candidate_id} 的返回体。"""
    selection = raw["selection"]
    target = next(
        (c for c in selection.get("candidates", []) if c.get("candidate_id") == candidate_id),
        None,
    )
    if target is None:
        return None

    detail = _to_candidate(target)
    source_id = detail["source_image_id"]

    # 从 A 的 images 里找原图信息
    source = next(
        (img for img in raw.get("images", []) if img.get("image_id") == source_id),
        None,
    )
    if source:
        source_image = {
            "image_id": source_id,
            "file_name": source.get("filename", ""),
            "image_url": path_to_url(source.get("image_path", "")),
            "width": source.get("width") or 0,
            "height": source.get("height") or 0,
            "file_size": 0,
        }
        detail["source_image"] = source_image
        detail["source_image_url"] = source_image["image_url"]
    return detail
