import tempfile
import unittest
from pathlib import Path

from joey import config
from joey.calibration import Calibration, CalibrationError, GroupRecord, fit, load_records, save_records
from joey.sensors import SimClock, SimulatedBench, read_stable_group, summarize_group


def records_from(centers, spread=1.0, n=10):
    out, i = [], 0
    for label, c in centers.items():
        for k in range(n):
            i += 1
            out.append(GroupRecord(i, label, c + spread * ((k % 3) - 1)))
    return out


IDEAL = {l: config.expected_reading_mm(l) + 6 for l in config.ALL_LABELS}


class GroupTests(unittest.TestCase):
    def test_median_ignores_outliers_and_invalid(self):
        g = summarize_group([80, 81, 79, 80, 8190, None, 80, 81, 30])
        self.assertTrue(g.stable)
        self.assertEqual(g.median, 80)

    def test_jumpy_group_is_unstable(self):
        g = summarize_group([60, 70, 80, 90, 100, 65, 75, 85, 95])
        self.assertFalse(g.stable)
        self.assertIn("jumped", g.problem)

    def test_too_few_valid_is_unstable(self):
        g = summarize_group([None, None, None, 80, 80, 80, 80, 80, 80])
        self.assertFalse(g.stable)

    def test_stable_group_stops_at_time_limit(self):
        bench = SimulatedBench(seed=0, noise_sd_mm=50)  # hopelessly noisy
        g = read_stable_group(bench, clock=bench.clock, time_limit_s=3)
        self.assertFalse(g.stable)
        self.assertLess(bench.clock(), 3 + 2)


class FitTests(unittest.TestCase):
    def test_every_label_classified_and_gaps_reject(self):
        cal = fit(records_from(IDEAL))
        for label, c in IDEAL.items():
            self.assertEqual(cal.classify(c).label, label)
        bands = sorted(cal.bands, key=lambda b: b.center_mm)
        for a, b in zip(bands, bands[1:]):
            self.assertGreaterEqual(b.low_mm - a.high_mm, config.MIN_REJECT_GAP_MM - 1e-9)
            middle = (a.high_mm + b.low_mm) / 2
            d = cal.classify(middle)
            self.assertEqual(d.label, config.REJECT)
            self.assertIn(f"between {a.label} and {b.label}", d.reason)

    def test_out_of_range_and_missing_reading_reject(self):
        cal = fit(records_from(IDEAL))
        self.assertEqual(cal.classify(20).label, config.REJECT)
        self.assertEqual(cal.classify(200).label, config.REJECT)
        self.assertEqual(cal.classify(None).label, config.REJECT)

    def test_all_calibration_groups_are_accepted(self):
        recs = records_from(IDEAL, spread=2.5)
        cal = fit(recs)
        for r in recs:
            self.assertEqual(cal.classify(r.median_mm).label, r.label)

    def test_overlap_fails(self):
        centers = dict(IDEAL)
        centers["2x4"] = centers["2x2"] - 3
        with self.assertRaises(CalibrationError):
            fit(records_from(centers))

    def test_swapped_labels_fail(self):
        centers = dict(IDEAL)
        centers["2x2"], centers["2x6"] = centers["2x6"], centers["2x2"]
        with self.assertRaisesRegex(CalibrationError, "wrong order"):
            fit(records_from(centers))

    def test_too_few_placements_fail(self):
        with self.assertRaises(CalibrationError):
            fit(records_from(IDEAL, n=2))

    def test_offset_reported(self):
        self.assertAlmostEqual(fit(records_from(IDEAL)).offset_mm(), 6.0, places=5)

    def test_save_load_roundtrip(self):
        cal = fit(records_from(IDEAL))
        with tempfile.TemporaryDirectory() as d:
            p = cal.save(Path(d) / "c.json")
            again = Calibration.load(p)
            self.assertEqual(again.bands, cal.bands)
            raw = save_records(records_from(IDEAL), Path(d) / "r.csv")
            self.assertEqual(len(load_records(raw)), 40)


if __name__ == "__main__":
    unittest.main()
