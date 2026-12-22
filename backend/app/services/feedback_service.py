"""Per-profile local choices. Never send the learned feature vectors to the browser."""

import sqlite3
import uuid
from contextlib import closing, contextmanager
from datetime import datetime

import numpy as np

from algorithms.preference.personal import DIMENSION, PersonalModel, choice_vector
from ..core.config import PREFERENCE_DB
from ..core.exceptions import ApiError


@contextmanager
def _database():
    try:
        PREFERENCE_DB.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(PREFERENCE_DB, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys = ON")
            db.execute("""CREATE TABLE IF NOT EXISTS profiles (
                id TEXT PRIMARY KEY, name TEXT NOT NULL UNIQUE COLLATE NOCASE,
                active INTEGER NOT NULL DEFAULT 0,
                sample_count INTEGER NOT NULL DEFAULT 0, weights_v1 BLOB
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS choices (
                profile_id TEXT NOT NULL REFERENCES profiles(id),
                task_id TEXT NOT NULL, feedback_id TEXT NOT NULL UNIQUE,
                recommended_id TEXT NOT NULL, selected_id TEXT NOT NULL,
                feedback_type TEXT NOT NULL, reason TEXT, created_at TEXT NOT NULL,
                direction_v1 BLOB NOT NULL, PRIMARY KEY (profile_id, task_id)
            )""")
            if not db.execute("SELECT 1 FROM profiles WHERE id='default'").fetchone():
                db.execute("INSERT OR IGNORE INTO profiles(id,name,active) VALUES ('default', '默认档案', 1)")
            yield db
    except (sqlite3.Error, OSError) as error:
        raise ApiError(500, "无法读写 models/preferences 中的个人模型，请检查文件夹权限和磁盘空间。") from error


def list_profiles():
    with _database() as db:
        return [dict(row) for row in db.execute("SELECT id, name, active FROM profiles ORDER BY rowid")]


def create_profile(name):
    name = name.strip()
    if not name or len(name) > 24 or not name.isprintable():
        raise ApiError(422, "档案名称需为 1 至 24 个可见字符")
    profile = {"id": uuid.uuid4().hex, "name": name}
    with _database() as db:
        try:
            db.execute("INSERT INTO profiles(id,name) VALUES (:id, :name)", profile)
        except sqlite3.IntegrityError as error:
            raise ApiError(409, "已有同名档案，请切换到该档案或使用其他名称。") from error
    return profile


def require_profile(profile_id):
    with _database() as db:
        if not db.execute("SELECT 1 FROM profiles WHERE id=?", (profile_id,)).fetchone():
            raise ApiError(404, "本机没有这个档案，请切换档案。")
    return profile_id


def activate(profile_id):
    # Existing tabs keep their own profile header, including pending tasks.
    with _database() as db:
        if not db.execute("SELECT 1 FROM profiles WHERE id=?", (profile_id,)).fetchone():
            raise ApiError(404, "找不到该档案。")
        db.execute("UPDATE profiles SET active=(id=?)", (profile_id,))


def load_model(profile_id):
    with _database() as db:
        row = db.execute("SELECT sample_count, weights_v1 FROM profiles WHERE id=?", (profile_id,)).fetchone()
        if row is None or not row["sample_count"]:
            return None
        weights = np.frombuffer(row["weights_v1"], dtype="<f4")
        if weights.shape != (DIMENSION,) or not np.isfinite(weights).all():
            raise ApiError(500, "个人模型权重异常，请检查模型文件或重置当前档案。")
        return PersonalModel(row["sample_count"], weights)


def save(profile_id, task_id, raw, payload):
    selection = raw["selection"]
    recommended = selection["best_candidate_id"]
    selected = payload["selected_id"]
    valid = [c for c in selection["candidates"] if c.get("is_valid") is True]
    if not raw.get("enable_preference") or len(valid) < 2:
        raise ApiError(409, "请开启个性化偏好，并在至少两张合格照片中选择。")
    if selected not in {c["candidate_id"] for c in valid}:
        raise ApiError(422, "只能选择本次任务中通过质量筛查的照片。")
    if payload.get("recommended_id") not in (None, recommended):
        raise ApiError(422, "推荐照片与本次任务的结果不符。")
    kind = payload["feedback_type"]
    if (selected == recommended) != (kind == "accept"):
        raise ApiError(422, "反馈类型与所选照片不符。")
    try:
        direction = choice_vector(valid, selected, recommended, raw["embedding_cache"])
    except OSError as error:
        raise ApiError(409, "找不到本次选片的照片，请重新上传后确认选择。") from error
    record = {
        "profile_id": profile_id, "task_id": task_id, "feedback_id": uuid.uuid4().hex,
        "recommended_id": recommended, "selected_id": selected, "feedback_type": kind,
        "reason": payload.get("reason"), "created_at": datetime.now().isoformat(timespec="seconds"),
        "vector": direction.astype("<f4").tobytes(),
    }
    with _database() as db:
        # A retry or a change of mind updates the same training example.
        db.execute("""INSERT INTO choices VALUES (
            :profile_id, :task_id, :feedback_id, :recommended_id, :selected_id,
            :feedback_type, :reason, :created_at, :vector
        ) ON CONFLICT(profile_id,task_id) DO UPDATE SET
            selected_id=excluded.selected_id, feedback_type=excluded.feedback_type,
            reason=excluded.reason, created_at=excluded.created_at, direction_v1=excluded.direction_v1
        """, record)
        # Save model and training example in a single transaction.
        rows = db.execute("SELECT direction_v1 FROM choices WHERE profile_id=?", (profile_id,))
        model = PersonalModel.fit(np.frombuffer(item[0], dtype="<f4") for item in rows)
        db.execute("UPDATE profiles SET weights_v1=?, sample_count=? WHERE id=?",
                   (model.weights.astype("<f4").tobytes(), model.count, profile_id))
        row = db.execute("SELECT feedback_id FROM choices WHERE profile_id=? AND task_id=?",
                         (profile_id, task_id)).fetchone()
        return {"success": True, "saved": True, "feedback_id": row[0]}


def clear(profile_id):
    with _database() as db:
        db.execute("DELETE FROM choices WHERE profile_id=?", (profile_id,))
        db.execute("UPDATE profiles SET weights_v1=NULL, sample_count=0 WHERE id=?", (profile_id,))


def selected_for(profile_id, task_id):
    with _database() as db:
        row = db.execute("SELECT selected_id FROM choices WHERE profile_id=? AND task_id=?",
                         (profile_id, task_id)).fetchone()
        return row[0] if row else None


def summarize(profile_id):
    with _database() as db:
        rows = db.execute("""SELECT feedback_id AS id, task_id, recommended_id, selected_id,
            feedback_type, reason, created_at FROM choices WHERE profile_id=?
            ORDER BY created_at DESC, rowid DESC""", (profile_id,))
        records = [dict(row) for row in rows]
    counts = {"accept": 0, "override": 0, "manual_select": 0}
    for record in records:
        counts[record["feedback_type"]] += 1
        record["task_name"] = f"选片任务 {record['task_id'][-6:]}"
    return {
        "sample_count": len(records),
        **{kind + "_count": count for kind, count in counts.items()},
        "records": records,
        "storage_path": "models/preferences/" + PREFERENCE_DB.name,
    }
