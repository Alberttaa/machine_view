"""testA 真实链路批量运行脚本（C 侧联调用，不修改 A/B 算法）。

用法（仓库根目录）：
    .venv/Scripts/python.exe experiments/scripts/run_testA.py

输入：data/raw/testA/A01..A20/*.png（GT.jpg 是老师给的真值，不作为候选上传）
输出：experiments/testA_real_run.csv
      group_id, selected_image_id, best_candidate_id, status, processing_time

注意：严格 ID 一致率由 A/B 负责统计；本脚本只产生「系统选出的原始图片 ID」。
"""

import csv
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.app.services.selection_service import run_pipeline  # noqa: E402


def main() -> None:
    base = ROOT / "data" / "raw" / "testA"
    out = ROOT / "experiments" / "testA_real_run.csv"
    out.parent.mkdir(parents=True, exist_ok=True)

    rows = []
    started = time.time()
    for group in sorted(p for p in base.iterdir() if p.is_dir()):
        paths = [str(p) for p in sorted(group.glob("*.png"))]
        if len(paths) < 2:
            print(f"{group.name}: SKIP (only {len(paths)} candidate)")
            continue
        raw = run_pipeline(paths, {"enable_crop": False, "enable_preference": False})
        selection = raw["selection"]
        rows.append((
            group.name,
            selection.get("best_image_id"),
            selection.get("best_candidate_id"),
            selection.get("status"),
            round(selection.get("processing_time", 0), 2),
        ))
        print(f"{group.name}: best={selection.get('best_image_id')} status={selection.get('status')}")

    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow([
            "group_id", "selected_image_id", "best_candidate_id", "status", "processing_time"
        ])
        writer.writerows(rows)
    print(f"DONE {len(rows)} groups in {time.time() - started:.1f}s -> {out}")


if __name__ == "__main__":
    main()
