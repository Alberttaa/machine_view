"""算法调度（C 负责）——整个后端唯一调用 A/B 的地方。

严格按队友已写好的接口签名调用，不改写算法输出：
  A: algorithms.image_pipeline.prepare_candidates(image_paths, output_dir, config=None)
     -> {"images", "candidates", "quality_results", "valid_candidates", "skipped_images"}
     config 键: smart_crop / blur_threshold / ratio_threshold
  B: algorithms.selection.run_selection(candidates, quality_results,
                                        user_preferences=None, config=None)
     -> {"status", "best_image_id", "best_candidate_id", "preference_triggered",
         "confidence", "processing_time", "candidates", "explanation"}
     config 键: selection_mode / predict / confidence_threshold / pairwise_predict / top_k / task_id

禁止在本文件里写图像处理、美学打分、置信度或偏好算法。
"""

from typing import Any, Callable, Optional

from algorithms.confidence.evaluator import DEFAULT_CONFIDENCE_THRESHOLD

from ..core.config import CANDIDATE_DIR
from ..core.exceptions import ApiError


def _load_algorithms():
    """延迟导入 A/B 入口：import 失败时给出明确提示，而不是让整个后端起不来。"""
    try:
        from algorithms.image_pipeline import prepare_candidates
        from algorithms.selection import run_selection
    except ImportError as exc:
        raise ApiError(
            500,
            "算法模块尚未就绪：当前分支 algorithms/ 下缺少 "
            "image_pipeline.py（A）或 selection.py（B）。"
            "请先把队友 A/B 的代码合并进来再运行。",
        ) from exc
    return prepare_candidates, run_selection


def run_pipeline(
    image_paths: list,
    config: Optional[dict[str, Any]] = None,
    progress: Optional[Callable[[str], None]] = None,
) -> dict[str, Any]:
    """跑一次完整选片，真正调用 A 再调用 B。

    config 由前端参数映射而来：
      enable_crop       -> A 的 smart_crop
      ranking_method    -> 局部特征融合或旧版美学评分
      enable_preference -> 有个人模型时调整全部合格候选，否则按分差触发通用比较
      user_preferences  -> B 的 user_preferences（反馈记录列表）
      predict           -> B 的可注入评分函数（可选，测试/无权重时使用）
      task_id           -> B 用于筛选反馈记录
    """
    settings = dict(config or {})
    task_id = settings.get("task_id", "default")
    prepare_candidates, run_selection = _load_algorithms()

    # ---- A：预处理 + 候选生成 + 质量筛查 ----
    if progress:
        progress("preprocessing")
    if progress:
        progress("cropping")
    output_dir = CANDIDATE_DIR / task_id
    a_config = {
        "smart_crop": bool(settings.get("enable_crop", False)),
        "blur_threshold": settings.get("blur_threshold", 3.0),
        "ratio_threshold": settings.get("ratio_threshold", 0.5),
    }
    prepared = prepare_candidates(image_paths, str(output_dir), a_config)

    if progress:
        progress("quality")

    # ---- B：美学评分 + 置信度 + 条件偏好比较 ----
    if progress:
        progress("scoring")
    enable_preference = bool(settings.get("enable_preference", True))
    if settings.get("ranking_method") == "local_fusion":
        mode = "local_fusion"
    else:
        mode = "hybrid" if enable_preference else "aesthetic_only"
    b_config: dict[str, Any] = {
        "selection_mode": mode,
        "task_id": task_id,
        "enable_preference": enable_preference,
        "confidence_threshold": DEFAULT_CONFIDENCE_THRESHOLD,
        "score_gap_only": True,
        "on_stage": progress,
    }
    if "predict" in settings and settings["predict"] is not None:
        b_config["predict"] = settings["predict"]
    if "pairwise_predict" in settings and settings["pairwise_predict"] is not None:
        b_config["pairwise_predict"] = settings["pairwise_predict"]
    if "pairwise_factory" in settings:
        b_config["pairwise_factory"] = settings["pairwise_factory"]
    if enable_preference:
        b_config["personal_model"] = settings.get("personal_model")
        b_config["embedding_cache"] = settings.get("embedding_cache", {})
    if "top_k" in settings:
        b_config["top_k"] = settings["top_k"]

    selection = run_selection(
        prepared["candidates"],
        prepared["quality_results"],
        settings.get("user_preferences"),
        b_config,
    )
    if progress:
        progress("explaining")

    # 原样返回 B 的 best_image_id，只把 A 的中间产物一并带上供 result_service 组装。
    return {
        "selection": selection,
        "images": prepared.get("images", []),
        "candidates": prepared.get("candidates", []),
        "quality_results": prepared.get("quality_results", []),
        # A 新增：预处理阶段跳过的重复图/损坏图及原因，供结果页展示。
        "skipped_images": prepared.get("skipped_images", []),
    }
