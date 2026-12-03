"""用户反馈结构（C 负责）。

字段对齐 frontend/src/services/feedback.ts：
recommended_id / selected_id / feedback_type / reason
B 的比较器同时兼容 recommended_image_id / selected_image_id。
"""

from typing import Literal, Optional

from pydantic import BaseModel

FeedbackType = Literal["accept", "override", "manual_select"]


class FeedbackRecord(BaseModel):
    """一条反馈记录，落盘到 storage/outputs/feedback.json。"""

    feedback_id: str
    task_id: str
    recommended_id: Optional[str] = None
    selected_id: str
    feedback_type: FeedbackType
    reason: Optional[str] = None
    created_at: str
