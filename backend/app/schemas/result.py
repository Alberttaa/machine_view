"""选片结果结构（C 负责）。

best_image_id 是交给老师的“原始图片 ID”，绝不能用 best_candidate_id 代替。
"""

from typing import Optional

from pydantic import BaseModel, Field

from .image import CandidateInfo


class SkippedImage(BaseModel):
    """预处理阶段被跳过的图片（A 新增 skipped_images）：重复图或损坏图。"""

    image_id: Optional[str] = None
    source_filename: Optional[str] = None
    reason: list[str] = Field(default_factory=list)


class SelectionResult(BaseModel):
    """对齐 frontend/src/types/result.ts 的 SelectionResult。

    B 原始返回里叫 preference_triggered；前端结果页用 preference_skipped，
    由 result_service 反向推导，两个都返回以兼容两边。
    """

    task_id: str
    status: str
    best_image_id: Optional[str] = None
    best_candidate_id: Optional[str] = None
    explanation: Optional[str] = None
    explanation_points: Optional[list[str]] = None
    candidates: list[CandidateInfo] = Field(default_factory=list)
    skipped_images: list[SkippedImage] = Field(default_factory=list)
    confidence: Optional[float] = None
    preference_skipped: Optional[bool] = None
    preference_triggered: Optional[bool] = None
    preference_reason: Optional[str] = None
    preference_source: Optional[str] = None
    personal_sample_count: int = 0
    processing_time: Optional[float] = None
