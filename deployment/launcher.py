"""可执行程序入口（C 负责）。

PyInstaller onefile 打包后的 exe 直接运行本文件。职责：
1. 把运行期路径指向 exe 所在目录（PyInstaller 用 MEIPASS 指向临时解压目录），
   保证前端 dist、模型权重、可写 storage 都找得到。
2. 在同一进程内启动 FastAPI（uvicorn），并从浏览器打开首页。
3. Ctrl+C 退出。

注意：本文件不修改 A/B 算法源码，只负责运行环境装配。
"""

import os
import sys
import threading
import time
import webbrowser
from pathlib import Path


def _base_dir() -> Path:
    """onefile 模式下数据文件在 _MEIPASS；源码运行时用仓库根目录。"""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parents[1]


def _writable_dir() -> Path:
    """上传和候选照片写到 exe 旁边。"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "storage"
    return _base_dir() / "storage"


def main() -> None:
    base = _base_dir()
    writable = _writable_dir()
    writable.mkdir(parents=True, exist_ok=True)
    for name in ("uploads", "candidates", "outputs", "thumbnails"):
        (writable / name).mkdir(parents=True, exist_ok=True)

    # 前端构建产物与权重随 exe 解压；storage 指向 exe 旁可写目录。
    os.environ["SPS_FRONTEND_DIST"] = str(base / "frontend" / "dist")
    os.environ["SPS_CHECKPOINT_DIR"] = str(base / "models" / "checkpoints")
    os.environ["SPS_STORAGE_DIR"] = str(writable)
    os.environ["SPS_PREFERENCE_DIR"] = str(writable.parent / "models" / "preferences")
    # 无历史的档案可使用随包的通用成对模型。个人模型只在用户确认选择后更新。
    os.environ.setdefault("SPS_LEARNED_PREFERENCE", "auto")

    import uvicorn

    host = "127.0.0.1"
    port = int(os.environ.get("SPS_PORT", "8000"))
    url = f"http://{host}:{port}/"

    def open_browser() -> None:
        time.sleep(2.0)
        webbrowser.open(url)

    if os.environ.get("SPS_NO_BROWSER") != "1":
        threading.Thread(target=open_browser, daemon=True).start()
    print(f"\n  智能选片系统已启动：{url}\n  关闭此窗口即停止服务。\n", flush=True)
    uvicorn.run("backend.app.main:app", host=host, port=port, log_level="warning")


if __name__ == "__main__":
    main()
