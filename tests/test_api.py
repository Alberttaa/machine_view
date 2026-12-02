"""C 侧 API 冒烟测试：验证前后端约定的接口确实存在且字段可用。"""

from io import BytesIO

import pytest
from PIL import Image

pytest.importorskip("httpx", reason="test_api 需要 httpx：pip install -r requirements-dev.txt")
from fastapi.testclient import TestClient  # noqa: E402

from backend.app.main import app  # noqa: E402
from backend.app.services import task_service  # noqa: E402


def _png_bytes() -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (32, 32), color=(120, 130, 140)).save(buffer, format="PNG")
    return buffer.getvalue()


def test_health_and_root_contract():
    client = TestClient(app)
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.get("/api/evaluation").json()["measured"] is False


def test_create_task_and_results_contract(tmp_path, monkeypatch):
    # 只测 API 契约，不触发真实算法；算法链路由 test_integration.py 覆盖。
    monkeypatch.setattr(task_service, "start_task", lambda task_id, image_paths: None)
    client = TestClient(app)
    png = _png_bytes()

    response = client.post(
        "/api/tasks",
        files=[
            ("images", ("a.png", png, "image/png")),
            ("images", ("b.png", png, "image/png")),
        ],
        data={
            "scene_type": "auto",
            "enable_crop": "true",
            "enable_preference": "false",
            "display_mode": "full",
        },
    )
    assert response.status_code == 200, response.text
    task_id = response.json()["task_id"]

    status = client.get(f"/api/tasks/{task_id}").json()
    assert status["task_id"] == task_id
    assert status["status"] == "pending"
    assert 0 <= status["progress"] <= 100

    results = client.get(f"/api/tasks/{task_id}/results")
    assert results.status_code == 202
    assert results.json()["status"] == "pending"

    feedback = client.post(
        f"/api/tasks/{task_id}/feedback",
        json={
            "recommended_id": "a",
            "selected_id": "b",
            "feedback_type": "override",
            "reason": "测试反馈",
        },
    )
    assert feedback.status_code == 200, feedback.text
    assert feedback.json()["success"] is True
