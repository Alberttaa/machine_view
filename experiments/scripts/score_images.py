"""Rank a group of local photographs with LAION or local feature fusion."""

import argparse
import json
from pathlib import Path
from time import perf_counter

from algorithms.aesthetics.model_loader import load_aesthetic_model
from algorithms.aesthetics.scorer import score_candidates
from algorithms.quality.local_fusion import score_local_fusion


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", nargs="+", type=Path)
    parser.add_argument("--local-fusion", action="store_true", help="Rank originals by aesthetics and central quality")
    args = parser.parse_args()

    for image in args.images:
        if not image.is_file():
            parser.error(f"image file not found: {image}")

    candidates = [
        {"candidate_id": str(image), "image_path": image}
        for image in args.images
    ]

    start = perf_counter()
    load_aesthetic_model()
    loaded = perf_counter()
    score_group = score_local_fusion if args.local_fusion else score_candidates
    rankings = score_group(candidates)
    finished = perf_counter()

    print(json.dumps({
        "model_load_seconds": round(loaded - start, 3),
        "scoring_seconds": round(finished - loaded, 3),
        "rankings": rankings,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
