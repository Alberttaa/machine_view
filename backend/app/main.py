"""FastAPI 应用入口（C 负责）。

在仓库根目录运行：
    python -m uvicorn backend.app.main:app --reload

职责：CORS、静态目录、路由注册、异常处理。算法入口只在
services/selection_service.py 中调用，本文件不写算法。
"""

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .api import feedback, profiles, results, tasks
from .core.config import FRONTEND_DIST_DIR, STORAGE_DIR
from .core.exceptions import register_exception_handlers
from .utils.file_utils import ensure_dirs

ensure_dirs()

app = FastAPI(title="Smart Photo Selector", version="1.0")

# 前端 dev server（5174）跨域访问；打包后同源也兼容
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5174", "http://127.0.0.1:5174"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def same_origin(request: Request, call_next):
    # Cross-site HTML forms must not be able to change a local profile.
    origin = request.headers.get("origin")
    if origin and origin not in {str(request.base_url).rstrip("/"), "http://localhost:5174", "http://127.0.0.1:5174"}:
        return JSONResponse({"message": "请求来源不受支持"}, status_code=403)
    return await call_next(request)


# Only serve image folders. The database and any legacy feedback stay private.
for folder in ("uploads", "candidates", "thumbnails"):
    app.mount(f"/static/{folder}", StaticFiles(directory=STORAGE_DIR / folder), name=folder)

# 五个核心接口 + 两个 P1 接口，统一挂到 /api
app.include_router(tasks.router, prefix="/api")
app.include_router(results.router, prefix="/api")
app.include_router(feedback.router, prefix="/api")
app.include_router(profiles.router, prefix="/api")
register_exception_handlers(app)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/history")
def get_history(profile_id: str = Depends(profiles.current_profile)):
    """历史任务列表（P0 内存态）。"""
    from .services import task_service

    items = []
    for task_id in task_service.list_task_ids():
        task = task_service.get_task(task_id, profile_id)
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
