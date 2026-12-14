"""Hold-out testing: is the sorter good enough?

Hold-out means the test bricks are placed AFTER calibration and are never
used to build the bands. Pass criteria (from config.py):

* 30 trials, 10 of each brick, in a shuffled order;
* at least 27 correct;
* a trial only counts as correct if the decision came within 10 seconds.

A reject is safe (the arm does not move) but it is not a correct answer.
A wrong label is the dangerous kind of mistake, so it is reported separately.
"""
from __future__ import annotations

import csv
import random
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Sequence, Tuple

from . import config
from .calibration import Calibration, GroupRecord
from .sensors import read_stable_group


@dataclass
class Trial:
    number: int
    label: str        # what the brick really was
    predicted: str    # what the code decided (may be "reject")
    reading_mm: float
    seconds: float

    @property
    def in_time(self) -> bool:
        return self.seconds <= config.TRIAL_TIME_LIMIT_S

    @property
    def correct(self) -> bool:
        return self.predicted == self.label and self.in_time


@dataclass
class Report:
    trials: List[Trial]
    required_trials: int = config.HOLDOUT_TRIALS
    required_correct: int = config.HOLDOUT_REQUIRED_CORRECT
    time_limit_s: float = config.TRIAL_TIME_LIMIT_S

    @property
    def correct(self) -> int:
        return sum(t.correct for t in self.trials)

    @property
    def rejected(self) -> int:
        return sum(t.predicted == config.REJECT for t in self.trials)

    @property
    def wrong(self) -> int:
        return sum(t.predicted not in (t.label, config.REJECT) for t in self.trials)

    @property
    def too_slow(self) -> int:
        return sum(not t.in_time for t in self.trials)

    @property
    def slowest_s(self) -> float:
        return max((t.seconds for t in self.trials), default=0.0)

    @property
    def passed(self) -> bool:
        return len(self.trials) == self.required_trials and self.correct >= self.required_correct

    def summary(self) -> str:
        verdict = "PASS" if self.passed else "NOT YET"
        lines = [
            f"Hold-out result: {verdict}",
            f"  Correct within {self.time_limit_s:.0f} s: {self.correct} of {len(self.trials)} "
            f"(need {self.required_correct} of {self.required_trials})",
            f"  Rejected (safe, arm did not move): {self.rejected}",
            f"  Wrong label (would go to the wrong bin): {self.wrong}",
            f"  Slower than {self.time_limit_s:.0f} s: {self.too_slow}; slowest trial {self.slowest_s:.1f} s",
        ]
        if len(self.trials) != self.required_trials:
            lines.append(f"  Not a complete test: ran {len(self.trials)} trials, need {self.required_trials}.")
        return "\n".join(lines)


def balanced_plan(n: int = config.HOLDOUT_TRIALS, labels: Sequence[str] = config.BRICK_LABELS,
                  seed=None) -> List[str]:
    """n trials split evenly across labels, shuffled (n must divide evenly)."""
    if n % len(labels):
        raise ValueError(f"{n} trials cannot be split evenly over {len(labels)} labels")
    plan = [label for label in labels for _ in range(n // len(labels))]
    random.Random(seed).shuffle(plan)
    return plan


def holdout_split(records: Iterable[GroupRecord], holdout_per_label: int, seed=0
                  ) -> Tuple[List[GroupRecord], List[GroupRecord]]:
    """Split recorded placements into (calibration, hold-out) by placement.

    Whole placements are kept together, so no placement can be in both sets.
    """
    by_label: Dict[str, List[GroupRecord]] = {}
    for r in records:
        by_label.setdefault(r.label, []).append(r)
    rng = random.Random(seed)
    calib, hold = [], []
    for label in sorted(by_label):
        group = sorted(by_label[label], key=lambda r: r.presentation)
        rng.shuffle(group)
        hold.extend(group[:holdout_per_label])
        calib.extend(group[holdout_per_label:])
    return calib, hold


def run_trial(number: int, label: str, sensor, calibration: Calibration,
              clock: Callable[[], float] = time.monotonic) -> Trial:
    """Time one decision, starting the moment the brick is reported placed."""
    start = clock()
    group = read_stable_group(sensor, clock=clock)
    decision = calibration.classify(group.median if group.stable else None)
    seconds = clock() - start
    return Trial(number, label, decision.label, decision.reading_mm or float("nan"), round(seconds, 3))


TRIAL_FIELDS = ["number", "label", "predicted", "reading_mm", "seconds"]


def save_trials(trials: Iterable[Trial], path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=TRIAL_FIELDS)
        writer.writeheader()
        for t in trials:
            writer.writerow(asdict(t))
    return path


def load_trials(path: Path) -> List[Trial]:
    with Path(path).open(newline="") as f:
        return [
            Trial(int(r["number"]), r["label"], r["predicted"], float(r["reading_mm"]), float(r["seconds"]))
            for r in csv.DictReader(f)
        ]
