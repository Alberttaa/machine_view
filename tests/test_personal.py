"""Local preference learning, task validation, and profile isolation."""

import numpy as np
import pytest
from PIL import Image

pytest.importorskip("httpx")
from fastapi.testclient import TestClient

from algorithms.selection import run_selection
from backend.app.main import app
from backend.app.services import feedback_service as feedback, task_service as tasks
from backend.app.services.result_service import build_result


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(feedback, "PREFERENCE_DB", tmp_path / "models/preferences/test.sqlite3")
    monkeypatch.setattr(tasks, "_TASKS", {})
    with TestClient(app) as c:
        yield c


def make_task(tmp_path, profile="default", enabled=True, prefix="initial"):
    task_id = tasks.create_task(3, {"profile_id": profile})
    candidates, quality, cache = [], [], {}
    for i, level in enumerate([60, 190, 220]):
        key = prefix + str(i)
        path = tmp_path / (key + ".png")
        Image.new("RGB", (24, 24), (level,) * 3).save(path)
        candidates.append({"candidate_id": key, "source_image_id": key, "image_path": str(path)})
        quality.append({"candidate_id": key, "is_valid": i != 2})
        cache[str(path)] = np.zeros(512, dtype=np.float32)
    config = {
        "selection_mode": "hybrid" if enabled else "aesthetic_only",
        "personal_model": feedback.load_model(profile) if enabled else None,
        "embedding_cache": cache,
        "predict": lambda path: {"overall": 0.65 if path.endswith("0.png") else 0.55},
    }
    raw = {"selection": run_selection(candidates, quality, config=config),
           "enable_preference": enabled, "embedding_cache": cache}
    tasks._mark_done(task_id, build_result(task_id, raw), raw)
    return "/api/tasks/" + task_id


def test_learning_persists_and_applies_to_new_names(client, tmp_path):
    url = make_task(tmp_path)
    assert client.get(url + "/results").json()["best_candidate_id"] == "initial0"
    assert client.get(url).json().get("raw") is None
    choice = {"selected_id": "initial1", "feedback_type": "override"}
    for _ in range(2):
        assert client.post(url + "/feedback", json=choice).status_code == 200
    assert client.get(url + "/results").json()["saved_selection"] == "initial1"
    assert client.get("/api/preferences").json()["sample_count"] == 1
    assert client.get("/static/outputs/test.sqlite3").status_code == 404
    model = feedback.load_model("default")
    assert model.count == 1 and np.linalg.norm(model.weights) > 0
    other_task = make_task(tmp_path, prefix="new")
    result = client.get(other_task + "/results").json()
    assert result["best_candidate_id"] == "new1"
    assert result["preference_reason"] == "personal_history"
    assert result["candidates"][0]["personal_adjustment"] > 0
    assert result["candidates"][-1]["rank"] is None
    assert client.post(url + "/feedback", json={"selected_id": "initial0"}).is_success
    np.testing.assert_allclose(feedback.load_model("default").weights, -model.weights)
    assert client.get("/api/preferences").json()["accept_count"] == 1
    tasks._TASKS.clear()
    assert feedback.load_model("default").count == 1


def test_profiles_and_reset(client, tmp_path):
    url = make_task(tmp_path)
    other = client.post("/api/profiles", json={"name": "小林"}).json()["id"]
    assert client.post("/api/profiles", json={"name": " 小林 "}).status_code == 409
    assert client.post(f"/api/profiles/{other}/activate").is_success
    headers = {"X-Profile-Id": other}
    assert client.get(url, headers=headers).status_code == 404
    assert client.get(url + "/results", headers=headers).status_code == 404
    assert client.get("/api/history", headers=headers).json() == []
    payload = {"selected_id": "initial0"}
    assert client.post(url + "/feedback", headers=headers, json=payload).status_code == 404
    assert client.post(url + "/feedback", json=payload).is_success
    assert client.get("/api/preferences", headers=headers).json()["sample_count"] == 0
    other_url = make_task(tmp_path, profile=other)
    assert client.post(other_url + "/feedback", headers=headers, json=payload).is_success
    assert client.delete("/api/preferences", headers=headers).is_success
    assert feedback.load_model(other) is None
    assert feedback.load_model("default").count == 1
    assert client.get(other_url + "/results", headers=headers).json()["saved_selection"] is None


def test_invalid_choices_and_opt_out(client, tmp_path):
    url = make_task(tmp_path)
    for key in ("initial2", "unknown", "initial1"):
        assert client.post(url + "/feedback", json={"selected_id": key}).status_code == 422
    assert client.post(url + "/feedback", json={"selected_id": "initial1", "feedback_type":"manual_select"}).is_success
    disabled = make_task(tmp_path, enabled=False)
    result = client.get(disabled + "/results").json()
    assert result["best_candidate_id"] == "initial0"
    assert result["preference_reason"] == "disabled"
    assert client.post(disabled + "/feedback", json={"selected_id": "initial0"}).status_code == 409
    assert feedback.load_model("default").count == 1
    assert client.delete("/api/preferences", headers={"Origin":"https://example.org"}).status_code == 403
