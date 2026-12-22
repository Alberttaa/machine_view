"""任务接口（C 负责）：创建任务 + 查询状态。

路由前缀 /tasks，main.py 统一加 /api。返回扁平 JSON，与前端 request.ts 对齐。
"""

from fastapi import APIRouter, Depends, File, Form, UploadFile
from .profiles import current_profile

from ..core.exceptions import ApiError
from ..schemas.task import RankingMethod
from ..services import task_service
from ..utils.file_utils import save_uploads

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("")
async def create_task(
    profile_id: str = Depends(current_profile),
    images: list[UploadFile] = File(...),
    scene_type: str = Form("auto"),
    enable_crop: bool = Form(False),
    enable_preference: bool = Form(True),
    ranking_method: RankingMethod = Form("local_fusion"),
    display_mode: str = Form("full"),
    demo_scenario: str | None = Form(None),
):
    """接收 multipart/form-data，保存图片、建任务、启动后台选片。

    demo_scenario 仅前端 Mock 使用，真实后端忽略。
    保存失败（格式/大小/数量）时直接抛 ApiError，不会产生半截任务。
    """
    task_id = task_service.create_task(
        image_count=len(images),
        params={
            "profile_id": profile_id,
            "scene_type": scene_type,
            "enable_crop": enable_crop,
            "enable_preference": enable_preference,
            "ranking_method": ranking_method,
            "display_mode": display_mode,
        },
    )
    try:
        saved = save_uploads(images, task_id)
    except ApiError:
        task_service.mark_failed(task_id, "图片保存失败")
        raise

    task_service.start_task(task_id, [str(p) for p in saved])
    return {
        "task_id": task_id,
        "status": "pending",
        "message": "任务创建成功",
        "image_count": len(saved),
    }


@router.get("/{task_id}")
def get_task_status(task_id: str, profile_id: str = Depends(current_profile)):
    """查询任务状态；不存在返回 404。"""
    task = task_service.get_task(task_id, profile_id)
    if task is None:
        raise ApiError(404, f"任务不存在：{task_id}")
    return task
