"""C 侧端到端链路测试：A → B → 结果结构。

不修改 A/B 源码，也不加载大模型：通过 B 官方支持的 config["predict"]
注入一个确定性评分函数，用来证明候选确实经过 A 生成、经过 B 排序，
best_image_id 来自 B 的 source_image_id 映射，而不是前端写死。
"""

import numpy as np
from PIL import Image

from backend.app.services.selection_service import run_pipeline


def _make_noisy_image(path, shift: int, seed: int) -> None:
    """生成带噪声的图片：质量筛查能过，亮度差异足够明显。"""
    rng = np.random.default_rng(seed)
    array = rng.integers(0, 256, (96, 96, 3), dtype=np.uint8).astype(np.int16)
    array = np.clip(array + shift, 0, 255).astype(np.uint8)
    Image.fromarray(array, mode="RGB").save(path)


def _brightness_predict(image_path: str) -> dict[str, float]:
    """确定性的伪美学评分：越亮分越高，返回 [0, 1]。"""
    with Image.open(image_path) as image:
        gray = np.asarray(image.convert("L"), dtype=np.float64)
    return {"overall": float(gray.mean() / 255.0)}


def test_a_to_b_pipeline_returns_real_best_image_id(tmp_path):
    dark = tmp_path / "dark.png"
    bright = tmp_path / "bright.png"
    _make_noisy_image(dark, shift=-80, seed=1)
    _make_noisy_image(bright, shift=80, seed=2)

    raw = run_pipeline(
        [str(dark), str(bright)],
        config={
            "enable_crop": False,
            "enable_preference": False,
            "predict": _brightness_predict,
        },
    )

    selection = raw["selection"]
    assert selection["status"] == "completed"
    assert selection["best_image_id"] == "bright"
    assert selection["best_candidate_id"] == "bright"
    assert selection["preference_triggered"] is False
    assert len(raw["candidates"]) == 2
    assert len(raw["quality_results"]) == 2
    # 排名第一是亮度更高的那张：证明分数来自注入的评分函数，不是常量。
    assert selection["candidates"][0]["candidate_id"] == "bright"
    assert selection["candidates"][0]["total_score"] > selection["candidates"][1]["total_score"]
