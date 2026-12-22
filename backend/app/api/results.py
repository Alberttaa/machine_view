"""结果与候选接口（C 负责）。

候选详情接口放在本文件，不单独新建 candidates.py。
未完成 -> HTTP 202 + 当前 status；完成 -> 结果；all_poor -> 不输出假推荐。
"""

from fastapi import APIRouter, Depends
from .profiles import current_profile
from fastapi.responses import JSONResponse

from ..core.exceptions import ApiError
from ..services import feedback_service, task_service
from ..services.result_service import build_candidate_detail

router = APIRouter(prefix="/tasks", tags=["results"])


@router.get("/{task_id}/results")
def get_task_results(task_id: str, profile_id: str = Depends(current_profile)):
    """获取选片结果。B 的 best_image_id 原样透传。"""
    task = task_service.get_task(task_id, profile_id)
    if task is None:
        raise ApiError(404, f"任务不存在：{task_id}")

    status = task["status"]
    if status not in ("completed", "all_poor"):
        return JSONResponse(
            status_code=202,
            content={
                "task_id": task_id,
                "status": status,
                "message": "任务尚未完成",
            },
        )

    result = task_service.get_result(task_id)
    if result is None:
        return JSONResponse(
            status_code=202,
            content={"task_id": task_id, "status": status, "message": "结果尚未生成"},
        )
    return {**result, "saved_selection": feedback_service.selected_for(profile_id, task_id)}


@router.get("/{task_id}/candidates/{candidate_id}")
def get_candidate_detail(task_id: str, candidate_id: str, profile_id: str = Depends(current_profile)):
    """候选照片详情：含原图对比与偏好比较标记。"""
    task = task_service.get_task(task_id, profile_id)
    if task is None:
        raise ApiError(404, f"任务不存在：{task_id}")

    raw = task_service.get_raw_result(task_id)
    if raw is None:
        return JSONResponse(
            status_code=202,
            content={"task_id": task_id, "status": task["status"], "message": "任务尚未完成"},
        )

    detail = build_candidate_detail(task_id, candidate_id, raw)
    if detail is None:
        raise ApiError(404, f"候选不存在：{candidate_id}")
    return detail
