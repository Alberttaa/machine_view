"""用户反馈接口（C 负责）：接受推荐 / 更换推荐 / 手动指定。

路由前缀由 main.py 统一加 /api。返回扁平 JSON，与前端 submitFeedback 对齐。
"""

from typing import Literal, Optional

from fastapi import APIRouter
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
def submit_feedback(task_id: str, payload: FeedbackPayload):
    """保存反馈；task 不存在返回 404。"""
    if task_service.get_task(task_id) is None:
        raise ApiError(404, f"任务不存在：{task_id}")
    record = feedback_service.save(task_id, payload.model_dump())
    return {"success": True, "feedback_id": record["feedback_id"], "saved": True}
