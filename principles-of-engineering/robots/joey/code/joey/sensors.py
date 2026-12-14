"""Distance sensors: the real VL53L0X and a simulated bench for offline work.

Both have one method that matters: ``read_mm()`` returns a distance in mm,
or ``None`` when the reading is invalid.
"""
from __future__ import annotations

import random
import statistics
import time
from dataclasses import dataclass, field
from typing import Callable, List, Optional

from . import config


class SimClock:
    """A fake clock so simulated runs and tests take no real time."""

    def __init__(self, start: float = 0.0):
        self.now = start

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += max(0.0, seconds)


class VL53L0XSensor:
    """The real sensor on the Pi's I2C bus (address 0x29).

    Hardware libraries are imported here, not at the top of the file, so the
    simulator and the tests run on any laptop.
    """

    def __init__(self, i2c=None, timing_budget_us: int = config.TIMING_BUDGET_US):
        import adafruit_vl53l0x  # noqa: WPS433 (imported late on purpose)

        if i2c is None:
            import board
            import busio

            i2c = busio.I2C(board.SCL, board.SDA)
        self._sensor = adafruit_vl53l0x.VL53L0X(i2c)
        self._sensor.measurement_timing_budget = timing_budget_us

    def read_mm(self) -> Optional[float]:
        try:
            value = self._sensor.range
        except (OSError, RuntimeError):
            return None  # bus fault or ranging timeout
        if value is None or value <= 0 or value >= 8000:
            return None
        return float(value)


@dataclass
class SimulatedBench:
    """A pretend sensing station.

    ``place(label)`` puts a brick (or ``"empty"``) against the backstop. Each
    placement gets its own small seating error, like a real hand. Readings add
    a fixed sensor offset, noise, and rare wild outliers so the median-of-a-
    group idea is actually tested.
    """

    seed: int = 0
    offset_mm: float = 6.0        # VL53L0X units often read a few mm long
    noise_sd_mm: float = 1.2
    seat_sd_mm: float = 0.6
    outlier_prob: float = 0.03
    seconds_per_read: float = config.TIMING_BUDGET_US / 1_000_000
    clock: SimClock = field(default_factory=SimClock)
    label: str = config.EMPTY

    def __post_init__(self):
        self._rng = random.Random(self.seed)
        self._seat_error = 0.0

    def place(self, label: str) -> None:
        if label not in config.ALL_LABELS:
            raise ValueError(f"Unknown label {label!r}")
        self.label = label
        # A brick not quite against the stop sits closer to the sensor.
        self._seat_error = 0.0 if label == config.EMPTY else -abs(self._rng.gauss(0, self.seat_sd_mm))

    def remove(self) -> None:
        self.place(config.EMPTY)

    def read_mm(self) -> Optional[float]:
        self.clock.sleep(self.seconds_per_read)
        if self._rng.random() < self.outlier_prob:
            return self._rng.choice([None, 8190.0, self._rng.uniform(25, 140)])
        true_mm = config.expected_reading_mm(self.label) + self._seat_error
        return round(true_mm + self.offset_mm + self._rng.gauss(0, self.noise_sd_mm))


@dataclass
class Group:
    """The result of reading the sensor GROUP_SIZE times in a row."""

    readings: List[Optional[float]]
    median: Optional[float]
    mad: Optional[float]   # median absolute deviation, a robust "spread"
    valid: int
    stable: bool
    problem: str = ""


def summarize_group(
    readings: List[Optional[float]],
    min_valid: int = config.MIN_VALID_IN_GROUP,
    max_mad: float = config.MAX_GROUP_MAD_MM,
) -> Group:
    good = [r for r in readings if r is not None and config.VALID_MIN_MM <= r <= config.VALID_MAX_MM]
    if len(good) < min_valid:
        return Group(readings, None, None, len(good), False,
                     f"only {len(good)} of {len(readings)} readings were valid")
    med = statistics.median(good)
    mad = statistics.median(abs(r - med) for r in good)
    if mad > max_mad:
        return Group(readings, med, mad, len(good), False,
                     f"readings jumped around (spread {mad:.1f} mm); is something moving?")
    return Group(readings, med, mad, len(good), True)


def read_group(sensor, size: int = config.GROUP_SIZE) -> Group:
    return summarize_group([sensor.read_mm() for _ in range(size)])


def read_stable_group(
    sensor,
    clock: Callable[[], float] = time.monotonic,
    time_limit_s: float = config.TRIAL_TIME_LIMIT_S,
) -> Group:
    """Keep reading groups until one is stable or the time limit passes."""
    start = clock()
    group = read_group(sensor)
    while not group.stable and clock() - start < time_limit_s:
        group = read_group(sensor)
    return group
