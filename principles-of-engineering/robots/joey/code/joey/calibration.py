"""Turn labelled sensor groups into a classifier with reject gaps.

The idea, in plain words:

1. Place each label (empty, 2x2, 2x4, 2x6) about 10 times, re-seating the
   brick each time. Every placement gives one group median.
2. For each label, the CENTRE is the median of its group medians, and the
   SPREAD is how far the furthest group landed from the centre.
3. Each label gets an ACCEPT BAND: centre +/- (spread + margin). Between two
   neighbouring bands there must be a REJECT GAP of at least
   MIN_REJECT_GAP_MM. A reading in a gap, or outside every band, is rejected:
   the arm does not move and Joey re-seats the brick.

If two labels are too close to leave a gap, calibration fails on purpose.
"""
from __future__ import annotations

import csv
import json
import statistics
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from . import config


class CalibrationError(Exception):
    """Calibration data cannot make a safe classifier."""


@dataclass
class GroupRecord:
    """One placement: which label it really was, and its group median."""

    presentation: int
    label: str
    median_mm: float
    mad_mm: float = 0.0


@dataclass
class Band:
    label: str
    center_mm: float
    spread_mm: float
    low_mm: float
    high_mm: float
    count: int


@dataclass
class Decision:
    label: str            # a real label, or config.REJECT
    reading_mm: Optional[float]
    reason: str


@dataclass
class Calibration:
    bands: List[Band]
    sensor_to_stop_mm: float = config.SENSOR_TO_STOP_MM
    group_size: int = config.GROUP_SIZE
    min_gap_mm: float = config.MIN_REJECT_GAP_MM
    created: str = field(default_factory=lambda: time.strftime("%Y-%m-%d %H:%M:%S"))

    # -- using it -----------------------------------------------------------
    def classify(self, reading_mm: Optional[float]) -> Decision:
        if reading_mm is None:
            return Decision(config.REJECT, None, "no stable reading; re-seat the brick")
        ordered = sorted(self.bands, key=lambda b: b.center_mm)
        for band in ordered:
            if band.low_mm <= reading_mm <= band.high_mm:
                return Decision(band.label, reading_mm, f"inside the {band.label} band")
        if reading_mm < ordered[0].low_mm:
            why = f"closer than any calibrated brick (below {ordered[0].low_mm:.1f} mm)"
        elif reading_mm > ordered[-1].high_mm:
            why = f"farther than the empty backstop (above {ordered[-1].high_mm:.1f} mm)"
        else:
            lower = max((b for b in ordered if b.high_mm < reading_mm), key=lambda b: b.high_mm)
            upper = min((b for b in ordered if b.low_mm > reading_mm), key=lambda b: b.low_mm)
            why = f"in the reject gap between {lower.label} and {upper.label}"
        return Decision(config.REJECT, reading_mm, why + "; re-seat the brick")

    def offset_mm(self) -> float:
        """How far the sensor reads from the ideal geometry (median over labels)."""
        return statistics.median(b.center_mm - config.expected_reading_mm(b.label) for b in self.bands)

    def describe(self) -> str:
        lines = [f"Calibration from {self.created}; sensor {self.sensor_to_stop_mm:.0f} mm from the stop."]
        for b in sorted(self.bands, key=lambda b: -b.center_mm):
            lines.append(
                f"  {b.label:>5}: centre {b.center_mm:6.1f} mm, accepted {b.low_mm:6.1f} to "
                f"{b.high_mm:6.1f} mm ({b.count} placements, spread {b.spread_mm:.1f} mm)"
            )
        lines.append(f"  Sensor offset versus ideal geometry: {self.offset_mm():+.1f} mm")
        return "\n".join(lines)

    # -- saving -------------------------------------------------------------
    def to_dict(self) -> dict:
        data = asdict(self)
        data["format"] = "joey-calibration-1"
        return data

    def save(self, path: Path = config.CALIBRATION_FILE) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2) + "\n")
        return path

    @classmethod
    def load(cls, path: Path = config.CALIBRATION_FILE) -> "Calibration":
        data = json.loads(Path(path).read_text())
        if data.get("format") != "joey-calibration-1":
            raise CalibrationError(f"{path} is not a Joey calibration file")
        data.pop("format")
        data["bands"] = [Band(**b) for b in data["bands"]]
        return cls(**data)


def fit(
    records: Iterable[GroupRecord],
    labels: Tuple[str, ...] = config.ALL_LABELS,
    margin_mm: float = config.ACCEPT_MARGIN_MM,
    min_gap_mm: float = config.MIN_REJECT_GAP_MM,
    min_per_label: int = 3,
) -> Calibration:
    by_label: Dict[str, List[float]] = {label: [] for label in labels}
    for r in records:
        if r.label not in by_label:
            raise CalibrationError(f"Unknown label {r.label!r} in calibration data")
        by_label[r.label].append(r.median_mm)

    for label, values in by_label.items():
        if len(values) < min_per_label:
            raise CalibrationError(f"{label}: need at least {min_per_label} placements, have {len(values)}")

    stats = []
    for label, values in by_label.items():
        center = statistics.median(values)
        spread = max(abs(v - center) for v in values)
        stats.append((label, center, spread, len(values)))

    # Physical order check: longer bricks reach closer to the sensor.
    expected_order = sorted(labels, key=config.expected_reading_mm)
    measured_order = [s[0] for s in sorted(stats, key=lambda s: s[1])]
    if measured_order != expected_order:
        raise CalibrationError(
            "Labels came out in the wrong order (closest to farthest: "
            f"{', '.join(measured_order)}). Expected {', '.join(expected_order)}. "
            "Were bricks mislabelled or placed sideways?"
        )

    stats.sort(key=lambda s: s[1])
    low = [s[1] - s[2] - margin_mm for s in stats]
    high = [s[1] + s[2] + margin_mm for s in stats]
    for i in range(len(stats) - 1):
        a, b = stats[i], stats[i + 1]
        free = (b[1] - b[2]) - (a[1] + a[2])
        if free < min_gap_mm:
            raise CalibrationError(
                f"{a[0]} and {b[0]} overlap: only {free:.1f} mm between them, need {min_gap_mm:.1f} mm. "
                "Check the backstop is square and the brick sits flat against it."
            )
        room = min(margin_mm, (free - min_gap_mm) / 2)
        high[i] = a[1] + a[2] + room
        low[i + 1] = b[1] - b[2] - room

    bands = [
        Band(label, round(c, 2), round(s, 2), round(lo, 2), round(hi, 2), n)
        for (label, c, s, n), lo, hi in zip(stats, low, high)
    ]
    return Calibration(bands=bands, min_gap_mm=min_gap_mm)


# ---------------------------------------------------------------------------
# Raw data files (CSV, one row per placement)
# ---------------------------------------------------------------------------
CSV_FIELDS = ["presentation", "label", "median_mm", "mad_mm"]


def save_records(records: Iterable[GroupRecord], path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for r in records:
            writer.writerow(asdict(r))
    return path


def load_records(path: Path) -> List[GroupRecord]:
    with Path(path).open(newline="") as f:
        return [
            GroupRecord(int(row["presentation"]), row["label"], float(row["median_mm"]), float(row.get("mad_mm") or 0))
            for row in csv.DictReader(f)
        ]
