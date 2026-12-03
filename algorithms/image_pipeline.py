from algorithms.preprocessing.pipeline import preprocess_images
from algorithms.cropping.pipeline import generate_candidates
from algorithms.quality.pipeline import check_image_quality


def prepare_candidates(image_paths, output_dir, config=None):
    """A 的统一入口：预处理 → 候选生成 → 质量筛查。"""
    images = preprocess_images(image_paths, output_dir)
    candidates = generate_candidates(images, output_dir, config)
    quality_results = check_image_quality(candidates, config)
    valid_ids = {q["candidate_id"] for q in quality_results if q["is_valid"]}
    valid_candidates = [c for c in candidates if c["candidate_id"] in valid_ids]
    candidate_ids = {c["candidate_id"] for c in candidates}
    skipped_images = []
    for image in images:
        if image["image_id"] in candidate_ids:
            continue
        reasons = list(image.get("defects") or [])
        if image.get("is_duplicate"):
            reasons.append("duplicate")
        skipped_images.append({
            "image_id": image["image_id"],
            "source_filename": image.get("source_filename") or image["filename"],
            "reason": reasons or ["no_candidate"],
        })
    return {
        "images": images,
        "candidates": candidates,
        "quality_results": quality_results,
        "valid_candidates": valid_candidates,
        "skipped_images": skipped_images,
    }


def group_by_source(candidates):
    """按 source_image_id 分组，供 B 计算「按不同原图」的分差。"""
    groups = {}
    for c in candidates:
        key = c["source_image_id"]
        groups.setdefault(key, []).append(c)
    return groups
