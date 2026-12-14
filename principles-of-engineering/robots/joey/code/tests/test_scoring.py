import random
import unittest
from collections import Counter

from joey import config
from joey.calibration import GroupRecord, fit
from joey.scoring import Report, Trial, balanced_plan, holdout_split, run_trial
from joey.sensors import SimulatedBench, read_stable_group


def trials(correct, total=30, seconds=1.0):
    out = []
    for n in range(total):
        label = config.BRICK_LABELS[n % 3]
        out.append(Trial(n + 1, label, label if n < correct else config.REJECT, 80.0, seconds))
    return out


class CriteriaTests(unittest.TestCase):
    def test_27_of_30_passes(self):
        self.assertTrue(Report(trials(27)).passed)

    def test_26_of_30_fails(self):
        self.assertFalse(Report(trials(26)).passed)

    def test_slow_trial_does_not_count(self):
        ts = trials(30)
        for t in ts[:4]:
            t.seconds = 10.01
        report = Report(ts)
        self.assertEqual(report.correct, 26)
        self.assertEqual(report.too_slow, 4)
        self.assertFalse(report.passed)

    def test_exactly_10_seconds_counts(self):
        self.assertTrue(Report(trials(30, seconds=10.0)).passed)

    def test_incomplete_test_fails(self):
        self.assertFalse(Report(trials(29, total=29)).passed)

    def test_wrong_and_reject_counted_separately(self):
        ts = trials(28)
        ts[-1].predicted = "2x6" if ts[-1].label != "2x6" else "2x2"
        r = Report(ts)
        self.assertEqual((r.rejected, r.wrong), (1, 1))
        self.assertIn("PASS", r.summary())


class PlanTests(unittest.TestCase):
    def test_balanced_plan(self):
        plan = balanced_plan(seed=3)
        self.assertEqual(Counter(plan), {"2x2": 10, "2x4": 10, "2x6": 10})

    def test_holdout_split_has_no_leakage(self):
        recs = [GroupRecord(i, config.ALL_LABELS[i % 4], 80.0) for i in range(80)]
        calib, hold = holdout_split(recs, holdout_per_label=5)
        self.assertFalse({r.presentation for r in calib} & {r.presentation for r in hold})
        self.assertEqual(Counter(r.label for r in hold), {l: 5 for l in config.ALL_LABELS})
        self.assertEqual(len(calib) + len(hold), 80)


class SimulatedHoldoutTests(unittest.TestCase):
    def test_simulated_station_passes_holdout_on_fresh_placements(self):
        for seed in range(5):
            bench = SimulatedBench(seed=seed)
            plan = [l for l in config.ALL_LABELS for _ in range(10)]
            random.Random(seed).shuffle(plan)
            recs = []
            for i, label in enumerate(plan):
                bench.place(label)
                g = read_stable_group(bench, clock=bench.clock)
                recs.append(GroupRecord(i, label, g.median, g.mad))
            cal = fit(recs)
            ts = []
            for n, label in enumerate(balanced_plan(seed=seed + 100)):
                bench.place(label)
                ts.append(run_trial(n, label, bench, cal, clock=bench.clock))
            report = Report(ts)
            self.assertTrue(report.passed, report.summary())
            self.assertEqual(report.wrong, 0)
            self.assertLessEqual(report.slowest_s, config.TRIAL_TIME_LIMIT_S)


if __name__ == "__main__":
    unittest.main()
