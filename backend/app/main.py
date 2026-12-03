"""FastAPI 应用入口（C 负责）。

在仓库根目录运行：
    python -m uvicorn backend.app.main:app --reload

职责：CORS、静态目录、路由注册、异常处理。算法入口只在
services/selection_service.py 中调用，本文件不写算法。
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .api import feedback, results, tasks
from .core.config import FRONTEND_DIST_DIR, STORAGE_DIR
from .core.exceptions import ApiError, register_exception_handlers
from .services import feedback_service
from .utils.file_utils import ensure_dirs

ensure_dirs()

app = FastAPI(title="Smart Photo Selector", version="1.0")

# 前端 dev server（5174）跨域访问；打包后同源也兼容
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# /static/uploads/task_xxx/... 直接映射到 storage/
app.mount("/static", StaticFiles(directory=STORAGE_DIR), name="static")

# 五个核心接口 + 两个 P1 接口，统一挂到 /api
app.include_router(tasks.router, prefix="/api")
app.include_router(results.router, prefix="/api")
app.include_router(feedback.router, prefix="/api")
register_exception_handlers(app)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/preferences")
def get_preferences():
    """我的偏好：反馈统计与记录。"""
    return feedback_service.summarize()


@app.get("/api/history")
def get_history():
    """历史任务列表（P0 内存态）。"""
    from .services import task_service

    items = []
    for task_id in task_service.list_task_ids():
        task = task_service.get_task(task_id)
        if task and task["status"] in ("completed", "all_poor", "failed"):
            items.append(
                {
                    "task_id": task["task_id"],
                    "task_name": f"选片任务 {task['task_id'][-6:]}",
                    "created_at": task.get("created_at", ""),
                    "photo_count": task["total_count"],
                    "status": task["status"],
                    "best_image_id": task_service.get_result_summary(task_id)["best_image_id"],
                    "best_candidate_id": task_service.get_result_summary(task_id)["best_candidate_id"],
                    "feedback_type": None,
                }
            )
    return list(reversed(items))


@app.get("/api/evaluation")
def get_evaluation():
    """模型评估指标。

    B 的实验结果尚未落盘时，按「数据诚实」约定返回 measured=false 的空结构，
    前端显示「暂无实测数据」，绝不编造指标或曲线。
    """
    from .services import evaluation_service

    return evaluation_service.load_evaluation()


# Docker 单容器部署：前端 dist 由同一个 FastAPI 进程托管，避免额外 nginx。
# 本地开发时 frontend/dist 可能不存在，此时根路径给出明确提示，不影响 /api。
if FRONTEND_DIST_DIR.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST_DIR, html=True), name="frontend")
else:

    @app.get("/")
    def frontend_not_built():
        return JSONResponse(
            status_code=200,
            content={
                "message": "前端构建产物不存在。本地开发请访问 Vite dev server（默认 5174），"
                "或先执行 cd frontend && npm run build 后刷新本页。"
            },
        )
