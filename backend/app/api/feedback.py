"""用户反馈接口（C 负责）：接受推荐 / 更换推荐 / 手动指定。

路由前缀由 main.py 统一加 /api。返回扁平 JSON，与前端 submitFeedback 对齐。
"""

from typing import Literal, Optional

from fastapi import APIRouter, Depends
from .profiles import current_profile
from pydantic import BaseModel

from ..core.exceptions import ApiError
from ..services import feedback_service, task_service

router = APIRouter(prefix="/tasks", tags=["feedback"])


class FeedbackPayload(BaseModel):
    recommended_id: Optional[str] = None
    selected_id: str
    feedback_type: Literal["accept", "override", "manual_select"] = "accept"
    reason: Optional[str] = None


@router.post("/{task_id}/feedback")
def submit_feedback(task_id: str, payload: FeedbackPayload, profile_id: str = Depends(current_profile)):
    task = task_service.get_task(task_id, profile_id)
    if task is None:
        raise ApiError(404, f"任务不存在：{task_id}")
    raw = task_service.get_raw_result(task_id)
    if task["status"] != "completed" or raw is None:
        raise ApiError(409, "本次任务没有可供学习的选片结果。")
    return feedback_service.save(profile_id, task_id, raw, payload.model_dump())
