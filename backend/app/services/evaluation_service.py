"""评估指标读取服务（C 负责）。

只读取 B 已经落盘的实验结果（experiments/results/*.json），不自己计算指标，
也不编造数据。B 尚未产出结果时返回 measured=false 的空结构，前端据此显示
「暂无实测数据」，符合「数据诚实」约定。
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# 仓库根目录：backend/app/services/evaluation_service.py -> parents[3]
_ROOT = Path(__file__).resolve().parents[3]
_RESULTS_DIR = _ROOT / "experiments" / "results"

_EMPTY: dict[str, Any] = {
    "metrics": [],
    "ranking_series": [],
    "module_compare": [],
    "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "measured": False,
}


def load_evaluation() -> dict[str, Any]:
    """返回前端 EvaluationData 结构。

    B 把评估脚本的输出写成 experiments/results/summary.json，字段与本函数
    返回的结构一致即可直接展示。文件不存在或解析失败时返回空结构。
    """
    summary = _RESULTS_DIR / "summary.json"
    if not summary.is_file():
        return dict(_EMPTY)
    try:
        payload = json.loads(summary.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return dict(_EMPTY)

    # 只接受约定的四个顶层键，缺失的补默认值；measured 由是否有实测数据决定。
    metrics = payload.get("metrics") or []
    measured = bool(payload.get("measured", bool(metrics)))
    return {
        "metrics": metrics,
        "ranking_series": payload.get("ranking_series") or [],
        "module_compare": payload.get("module_compare") or [],
        "updated_at": payload.get("updated_at") or _EMPTY["updated_at"],
        "measured": measured,
    }
