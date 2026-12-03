import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from algorithms.preference.pairwise_model import (
    PAIRWISE_ENCODER,
    load_pairwise_config,
    load_pairwise_predictor,
)


class PairwiseCheckpointTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.checkpoint = Path(directory) / "model.json"
        self.contents = {"encoder": PAIRWISE_ENCODER, "weights": [0.0] * 512,
                         "confidence_threshold": 0.01}

    def write_checkpoint(self):
        self.checkpoint.write_text(json.dumps(self.contents), encoding="utf-8")

    def test_returns_predictor_and_threshold_from_same_checkpoint(self):
        self.write_checkpoint()
        with patch("algorithms.preference.pairwise_model._build_predictor") as build:
            config = load_pairwise_config(self.checkpoint)

        self.assertEqual(config["confidence_threshold"], 0.01)
        self.assertIs(config["pairwise_predict"], build.return_value)
        build.assert_called_once_with(self.checkpoint.resolve(), self.contents)

    def test_reports_missing_and_malformed_checkpoint(self):
        with self.assertRaisesRegex(FileNotFoundError, "model.json"):
            load_pairwise_config(self.checkpoint)
        self.checkpoint.write_text("not JSON", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "UTF-8 JSON"):
            load_pairwise_config(self.checkpoint)

    def test_rejects_invalid_threshold_encoder_and_weight_shape(self):
        for field, value, message in (
            ("confidence_threshold", False, "confidence_threshold"),
            ("encoder", "other", "encoder"),
            ("weights", [0], "512"),
        ):
            with self.subTest(field=field):
                self.contents[field], original = value, self.contents[field]
                self.write_checkpoint()
                with self.assertRaisesRegex(ValueError, message):
                    load_pairwise_config(self.checkpoint)
                self.contents[field] = original

    def test_predictor_only_still_accepts_a_checkpoint_without_threshold(self):
        del self.contents["confidence_threshold"]
        self.write_checkpoint()
        with patch("algorithms.preference.pairwise_model._build_predictor") as build:
            self.assertIs(load_pairwise_predictor(self.checkpoint), build.return_value)
