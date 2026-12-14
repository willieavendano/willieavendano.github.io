"""Run with the optional camera dependencies. No webcam or motor hardware required."""

import csv
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = None
else:
    import vision


@unittest.skipIf(cv2 is None, "Install requirements-vision.txt for the camera lab")
class CameraLab(unittest.TestCase):
    def setUp(self):
        self.samples = {
            size: [
                vision.measure(vision.synthetic(i, a))[0] for a in (0, 10, 20, 30, 40)
            ]
            for i, size in enumerate(vision.SIZES, 1)
        }
        self.model = vision.fit(self.samples)

    def test_size_across_colors_and_angles(self):
        for i, label in enumerate(vision.SIZES, 1):
            for a in (0, 29, 90, 155):
                frame = vision.synthetic(i, a)
                frame[frame[:, :, 0] != 245] = (30, 205, 70)
                m, _, _ = vision.measure(frame)
                self.assertEqual(vision.predict(m, self.model), label)
                if i > 1:
                    self.assertLess(abs((m["angle"] - a + 90) % 180 - 90), 2)

    def test_controls_reject(self):
        frame = np.full((200, 245, 3), 255, np.uint8)
        self.assertIsNone(vision.measure(frame)[0])
        cv2.rectangle(frame, (0, 10), (50, 60), (255, 0, 0), -1)
        self.assertIsNone(vision.measure(frame)[0])
        cv2.rectangle(frame, (100, 10), (150, 60), (255, 0, 0), -1)
        self.assertIsNone(vision.measure(frame)[0])

    def test_out_of_range_and_bad_training(self):
        for m in [dict(width=50, ratio=1.5), dict(width=90, ratio=2)]:
            self.assertEqual(vision.predict(m, self.model), "reject")
        self.samples["2x6"] = self.samples["2x2"]
        with self.assertRaises(ValueError):
            vision.fit(self.samples)

    def test_complete_session(self):
        def take_photo(camera, prompt):
            if "Clear" in prompt:
                return np.full((200, 245, 3), 255, np.uint8)
            for i, label in enumerate(vision.SIZES, 1):
                if label in prompt:
                    return vision.synthetic(i, 25)
            frame = vision.synthetic(1, 0)
            if "edge" in prompt:
                return np.roll(frame, -100, axis=1)
            cv2.rectangle(frame, (12, 55), (62, 105), (20, 30, 230), -1)
            return frame

        with (
            tempfile.TemporaryDirectory() as d,
            patch.object(vision, "ROOT", Path(d)),
            patch.object(vision, "capture", take_photo),
            patch("builtins.print"),
        ):
            for mode in ["train", "score"]:
                folder = Path(d) / mode
                folder.mkdir()
                vision.run(mode, None, folder)
            with (folder / "results.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 33)
            self.assertTrue(all(r["actual"] == r["prediction"] for r in rows[:30]))
            self.assertTrue(all(r["prediction"] == "reject" for r in rows[30:]))
            self.assertEqual(len(list(folder.glob("*-mask.png"))), 33)
