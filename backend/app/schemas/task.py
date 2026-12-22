"""任务请求与状态结构（C 负责）。

字段对齐 frontend/src/types/task.ts 与 docs/api-mapping.md。
"""

from typing import Literal, Optional

from pydantic import BaseModel, Field

# 任务状态枚举，与前端 TaskStatus 完全一致（注意用 quality，不用 quality_check）
TaskState = Literal[
    "pending", "preprocessing", "cropping", "quality", "scoring",
    "confidence", "preference", "explaining", "completed", "all_poor", "failed",
]
RankingMethod = Literal["local_fusion", "aesthetic"]


class CreateTaskRequest(BaseModel):
    """multipart/form-data 字段（图片字段名 images，不是 files）。"""

    scene_type: str = "auto"
    enable_crop: bool = False
    enable_preference: bool = True
    ranking_method: RankingMethod = "local_fusion"
    display_mode: str = "full"
    demo_scenario: Optional[str] = None


class TaskStatus(BaseModel):
    """GET /tasks/{task_id} 的返回结构。"""

    task_id: str
    status: TaskState
    progress: int = Field(default=0, ge=0, le=100)
    current_stage: str = ""
    processed_count: int = 0
    total_count: int = 0
    preference_triggered: bool = False
    preference_reason: Optional[str] = None
    ranking_method: RankingMethod = "local_fusion"
    message: Optional[str] = None
    error: Optional[str] = None
