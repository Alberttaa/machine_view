"""测试集 B 固定配置批量选片脚本（C 侧交付，不修改 A/B 算法）。

老师要求：测试集 B 共 20 组、无真值；用同一套固定配置跑一遍，
提交选片结果 CSV（组长提交内容第 5 项）。

用法（仓库根目录）：
    .venv/Scripts/python.exe experiments/scripts/run_testB.py

输入：data/raw/testB/ 下的每个子文件夹为一组，含若干 *.png 候选图
      （若老师给的是 zip，先解压到该目录；GT 文件不参与选片）
输出：experiments/test_B_results.csv
      列：group_id, selected_image_id
      其中 selected_image_id 是原始图片编号（best_image_id），不是裁剪候选 ID。

固定配置：关裁剪、关个性化偏好（selection_mode=aesthetic_only），保证可复现。
注意：若某组全部质量不合格（all_poor），selected_image_id 为空并在控制台警告，
      需要人工确认后补跑；不要编造 ID。
"""

import csv
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.app.services.selection_service import run_pipeline  # noqa: E402

# 老师要求同一套固定配置；改动这里会让结果不可复现。
FIXED_CONFIG = {
    "enable_crop": False,
    "enable_preference": False,
}


def main() -> None:
    base = ROOT / "data" / "raw" / "testB"
    if not base.exists():
        raise SystemExit(
            f"找不到测试数据目录：{base}\n"
            "请先把老师给的测试集 B 解压到 data/raw/testB/，每组一个子文件夹。"
        )
    out = ROOT / "experiments" / "test_B_results.csv"
    out.parent.mkdir(parents=True, exist_ok=True)

    rows = []
    warnings = []
    started = time.time()
    groups = sorted(p for p in base.iterdir() if p.is_dir())
    for group in groups:
        paths = [str(p) for p in sorted(group.glob("*.png"))]
        if not paths:
            warnings.append(f"{group.name}: 无 PNG 候选，未产出结果")
            print(warnings[-1])
            continue
        raw = run_pipeline(paths, FIXED_CONFIG)
        selection = raw["selection"]
        best = selection.get("best_image_id")
        if selection.get("status") != "completed" or not best:
            warnings.append(f"{group.name}: status={selection.get('status')}，无有效选片 ID")
        rows.append((group.name, best or ""))
        print(f"{group.name}: best={best} status={selection.get('status')}")

    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["group_id", "selected_image_id"])
        writer.writerows(rows)

    print(f"DONE {len(rows)}/{len(groups)} groups in {time.time() - started:.1f}s -> {out}")
    for warning in warnings:
        print("WARN:", warning)


if __name__ == "__main__":
    main()
