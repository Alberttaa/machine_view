"""Learn a local ranking direction from one explicit choice per photo group."""

from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageOps

from ..aesthetics.model_loader import load_aesthetic_model


# v1: 512 full-frame CLIP values and five style measurements. Each task
# contributes one difference vector, regardless of how many photos it has.
DIMENSION = 517
MAX_ADJUSTMENT = 0.32


def _features(candidate, embeddings):
    path = candidate["image_path"]
    clip = embeddings.get(path)
    if clip is None:
        clip = load_aesthetic_model().encode([path], full_frame=True)[0].numpy()
        embeddings[path] = clip
    with Image.open(path) as image:
        rgb = ImageOps.exif_transpose(image).convert("RGB")
        rgb.thumbnail((256, 256))
        pixels = np.asarray(rgb, dtype=np.float32) / 255
        gray = np.asarray(rgb.convert("L"), dtype=np.float32) / 255
        saturation = np.asarray(rgb.convert("HSV"), dtype=np.float32)[:, :, 1] / 255
    warmth = (pixels[:, :, 0] - pixels[:, :, 2]).mean()
    detail = sum(np.abs(np.diff(gray, axis=i)).mean() for i in (0, 1) if gray.shape[i] > 1)
    style = [gray.mean(), gray.std() * 2, saturation.mean(), warmth, detail]
    return np.concatenate((clip, np.asarray(style, dtype=np.float32) * 0.6))


def _direction(delta):
    # Don't amplify tiny differences between nearly identical pictures.
    return delta / max(float(np.linalg.norm(delta)), 0.08)


def choice_vector(candidates, selected_id, recommended_id, embeddings):
    """Compare the chosen photo with alternatives, emphasizing an explicit override."""
    features = {c["candidate_id"]: _features(c, embeddings) for c in candidates}
    selected = features[selected_id]
    alternatives = [v for key, v in features.items() if key != selected_id]
    reference = np.mean(alternatives, axis=0)
    if recommended_id != selected_id:
        reference = (reference + features[recommended_id]) / 2
    return _direction(selected - reference)


@dataclass(frozen=True)
class PersonalModel:
    count: int
    weights: np.ndarray

    @classmethod
    def fit(cls, vectors):
        # Minimize sum ||w - direction_i||² + ||w||². Replaying the compact
        # vectors makes replacing a choice or deleting it exactly reversible.
        total = np.zeros(DIMENSION, dtype=np.float64)
        count = 0
        for vector in vectors:
            if vector.shape != (DIMENSION,) or not np.isfinite(vector).all():
                raise ValueError("本地偏好样本格式有误")
            total += vector
            count += 1
        return cls(count, total / (count + 1)) if count else None

    def rerank(self, ranked, embeddings):
        features = np.stack([_features(c, embeddings) for c in ranked])
        center = features.mean(axis=0)
        adjusted = []
        for candidate, feature in zip(ranked, features):
            alignment = float(_direction(feature - center) @ self.weights)
            base = candidate["total_score"]
            score = min(1.0, max(0.0, base + MAX_ADJUSTMENT * alignment))
            adjusted.append({
                **candidate,
                "base_score": base,
                "personal_adjustment": score - base,
                "total_score": score,
                "in_preference": True,
            })
        return sorted(adjusted, key=lambda row: row["total_score"], reverse=True)
