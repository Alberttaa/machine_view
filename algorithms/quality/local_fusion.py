"""Rank a group using full-frame aesthetics and central physical features."""

from functools import lru_cache

from ..aesthetics.model_loader import load_aesthetic_model
from ..aesthetics.scorer import score_candidates


def _measure(path):
    import cv2
    import numpy as np
    from PIL import Image, ImageOps

    with Image.open(path) as image:
        rgb = ImageOps.exif_transpose(image).convert("RGB")
    gray = cv2.cvtColor(np.asarray(rgb), cv2.COLOR_RGB2GRAY)
    height, width = gray.shape
    center_height = max(1, round(height * 0.6))
    center_width = max(1, round(width * 0.6))
    top = (height - center_height) // 2
    left = (width - center_width) // 2
    center = gray[top:top + center_height, left:left + center_width]
    sharpness = float(cv2.Laplacian(center, cv2.CV_64F).var())
    contrast = float(center.std())
    extreme_pixels = float(np.count_nonzero((gray > 250) | (gray < 5)) / gray.size)
    return sharpness, contrast, extreme_pixels


def _minmax(values):
    import numpy as np

    values = np.asarray(values)
    minimum = values.min(axis=0)
    span = values.max(axis=0) - minimum
    return np.divide(values - minimum, span, out=np.zeros_like(values), where=span > 0)


def score_local_fusion(candidates, config=None):
    """Score a group whose image paths refer to original photographs."""
    if not candidates:
        return []

    settings = dict(config or {})
    if "predict" not in settings:
        model = load_aesthetic_model()

        @lru_cache(maxsize=None)
        def predict(path):
            embeddings = model.encode([path], full_frame=True)
            if settings.get("embedding_cache") is not None:
                settings["embedding_cache"][path] = embeddings[0].numpy().copy()
            return {"overall": model.score_embeddings(embeddings).item()}

        settings["predict"] = predict

    aesthetic = score_candidates(candidates, settings)
    path_by_id = {item["candidate_id"]: item["image_path"] for item in candidates}
    measure = lru_cache(maxsize=None)(_measure)
    features = [measure(path_by_id[item["candidate_id"]]) for item in aesthetic]
    normalized = _minmax([feature[:2] for feature in features])

    for item, (sharpness, contrast, extreme_pixels), relative in zip(aesthetic, features, normalized):
        norm_sharpness, norm_contrast = map(float, relative)
        penalty = 0.8 if extreme_pixels > 0.10 else 1.0
        laion = item["aesthetic_scores"]["overall"]
        item["aesthetic_rank"] = item["rank"]
        item["total_score"] = (0.5 * laion + 0.3 * norm_sharpness + 0.2 * norm_contrast) * penalty
        item["fusion_scores"] = {
            "raw_sharpness": sharpness,
            "raw_contrast": contrast,
            "normalized_sharpness": norm_sharpness,
            "normalized_contrast": norm_contrast,
            "extreme_pixel_fraction": extreme_pixels,
            "exposure_multiplier": penalty,
        }

    aesthetic.sort(key=lambda item: item["total_score"], reverse=True)
    for rank, item in enumerate(aesthetic, start=1):
        item["rank"] = rank
    return aesthetic
