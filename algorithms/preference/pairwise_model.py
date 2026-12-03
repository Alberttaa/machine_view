"""A learned linear Bradley–Terry head on frozen CLIP features."""

from functools import lru_cache
import json
from math import isfinite, tanh
from pathlib import Path

from algorithms.aesthetics.model_loader import DEFAULT_CHECKPOINT_DIR, load_aesthetic_model


DEFAULT_PAIRWISE_CHECKPOINT = DEFAULT_CHECKPOINT_DIR / "phototriage_pairwise.json"
PAIRWISE_ENCODER = "CLIP ViT-B/32"


def fit_pairwise_head(differences, targets, regularization=0.01):
    """Fit soft preference ratios against left-minus-right feature vectors."""
    import torch

    weights = torch.zeros(differences.shape[1], requires_grad=True)
    optimizer = torch.optim.LBFGS([weights], max_iter=100, line_search_fn="strong_wolfe")

    def loss():
        optimizer.zero_grad()
        logits = differences @ weights
        value = torch.nn.functional.binary_cross_entropy_with_logits(logits, targets)
        value = value + regularization * weights.square().sum() / 2
        value.backward()
        return value

    optimizer.step(loss)
    return weights.detach()


def signed_margin(left_utility, right_utility):
    """Map the utility difference to B3's signed margin in [-1, 1]."""
    return tanh((left_utility - right_utility) / 2)


def load_pairwise_predictor(checkpoint=DEFAULT_PAIRWISE_CHECKPOINT):
    """Load a predictor suitable for one selection job's pairwise_predict."""
    path, contents = _read_checkpoint(checkpoint)
    return _build_predictor(path, contents)


def load_pairwise_config(checkpoint=DEFAULT_PAIRWISE_CHECKPOINT):
    """Return the predictor and trained threshold for one run_selection job."""
    path, contents = _read_checkpoint(checkpoint)
    threshold = contents.get("confidence_threshold")
    if type(threshold) not in (int, float) or not 0 < threshold <= 1:
        raise ValueError(f"Invalid preference checkpoint {path}: confidence_threshold must be in (0, 1]")
    return {
        "pairwise_predict": _build_predictor(path, contents),
        "confidence_threshold": float(threshold),
    }


def _read_checkpoint(checkpoint):
    path = Path(checkpoint).resolve()
    try:
        contents = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as error:
        raise FileNotFoundError(
            f"Preference checkpoint not found: {path}. Copy the trained weights or run "
            "experiments.scripts.train_pairwise."
        ) from error
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ValueError(f"Invalid preference checkpoint {path}: expected UTF-8 JSON") from error

    if not isinstance(contents, dict) or contents.get("encoder") != PAIRWISE_ENCODER:
        raise ValueError(f"Invalid preference checkpoint {path}: expected encoder {PAIRWISE_ENCODER}")
    return path, contents


def _build_predictor(path, contents):
    raw_weights = contents.get("weights")
    invalid_weights = f"Invalid preference checkpoint {path}: expected 512 finite float32 weights"
    if not isinstance(raw_weights, list) or len(raw_weights) != 512 or any(
        type(weight) not in (int, float) for weight in raw_weights
    ):
        raise ValueError(invalid_weights)

    try:
        import torch
    except ImportError as error:
        raise RuntimeError("Install the preference model dependencies in models/README.md.") from error

    try:
        weights = torch.tensor(raw_weights, dtype=torch.float32)
    except (OverflowError, RuntimeError) as error:
        raise ValueError(invalid_weights) from error
    if not weights.isfinite().all():
        raise ValueError(invalid_weights)

    @lru_cache(maxsize=10)
    def utility(image_path):
        encoder = load_aesthetic_model()
        value = (encoder.encode([image_path])[0] @ weights).item()
        if not isfinite(value):
            raise ValueError(f"Non-finite preference score for {image_path}")
        return value

    def compare(left, right):
        return signed_margin(utility(left["image_path"]), utility(right["image_path"]))

    return compare
