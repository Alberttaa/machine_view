import unittest
from algorithms.preprocessing.pipeline import preprocess_images
from algorithms.cropping.pipeline import generate_candidates
from pathlib import Path
from PIL import Image, ImageDraw
from algorithms.image_pipeline import prepare_candidates
from algorithms.quality.pipeline import check_image_quality


class TestImagePipeline(unittest.TestCase):
    def setUp(self):
        self.tmp = Path("tests/data/test_tmp")
        self.tmp.mkdir(parents=True, exist_ok=True)
        for i in range(3):
            im = Image.new("RGB", (60, 40), "white")
            draw = ImageDraw.Draw(im)
            draw.rectangle((5 + i * 15, 5, 20 + i * 15, 35), fill="black")
            im.save(self.tmp / f"t{i}.jpg")


    def test_mapping(self):
        paths = [str(self.tmp / f"t{i}.jpg") for i in range(3)]
        r = prepare_candidates(paths, "tests/data/working")
        self.assertEqual(len(r["candidates"]), 3)
        ids = [c["candidate_id"] for c in r["candidates"]]
        self.assertEqual(len(ids), len(set(ids)))
        source_ids = [x["image_id"] for x in r["images"]]
        for c in r["candidates"]:
            self.assertIn(c["source_image_id"], source_ids)

    def test_quality_alignment(self):
        paths = [str(self.tmp / f"t{i}.jpg") for i in range(3)]
        imgs = preprocess_images(paths, "tests/data/working")
        cands = generate_candidates(imgs, "tests/data/candidates")
        q = check_image_quality(cands)
        self.assertEqual(len(q), len(cands))
        self.assertEqual([r["candidate_id"] for r in q],
                         [c["candidate_id"] for c in cands])
        for r in q:
            self.assertIn("is_valid", r)
            self.assertIn("defects", r)
            self.assertIn("quality_scores", r)


    def test_crop_mapping(self):
        paths = [str(self.tmp / f"t{i}.jpg") for i in range(3)]
        imgs = preprocess_images(paths, "tests/data/working")
        off = generate_candidates(imgs, "tests/data/candidates")
        on = generate_candidates(imgs, "tests/data/candidates", {"smart_crop": True})
        self.assertEqual(len(off), 3)
        self.assertEqual(len(on), 6)
        for c in on:
            self.assertIn(c["source_image_id"], [x["image_id"] for x in imgs])
            if c["candidate_type"] == "crop":
                self.assertEqual(len(c["crop_box"]), 4)
                self.assertTrue(all(0 <= v <= 1 for v in c["crop_box"]))


    def test_empty(self):
        r = prepare_candidates([], "tests/data/working")
        self.assertEqual(r["candidates"], [])


if __name__ == "__&#8203;main__":
    unittest.main()
