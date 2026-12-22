"""图片与候选数据结构（C 负责）。

字段对齐 frontend/src/types/image.ts；A 返回的候选在此基础上补充。
"""

from typing import Optional

from pydantic import BaseModel, Field


class ImageInfo(BaseModel):
    """原始图片信息。A 用 path.stem 作为 image_id。"""

    image_id: str
    file_name: str
    image_url: str
    width: int
    height: int
    file_size: int = 0


class CandidateInfo(BaseModel):
    """候选图片，对齐前端 CandidateInfo。

    crop_box 由 A 产生，是归一化 [x1, y1, x2, y2]（0~1），后端原样透传。
    quality_status 由 B 给出（passed / rejected）。
    """

    candidate_id: str
    source_image_id: str
    image_url: str
    candidate_type: str = "original"
    crop_box: Optional[list[float]] = None
    quality_status: str = "passed"
    quality_info: Optional[dict] = None
    aesthetic_scores: Optional[dict[str, float]] = None
    fusion_scores: Optional[dict[str, float]] = None
    total_score: Optional[float] = None
    base_score: Optional[float] = None
    personal_adjustment: Optional[float] = None
    rank: Optional[int] = None
    in_preference: Optional[bool] = None


class CandidateDetail(CandidateInfo):
    """候选详情：额外带原图信息与偏好比较标记。"""

    source_image: Optional[ImageInfo] = None
    source_image_url: Optional[str] = None
