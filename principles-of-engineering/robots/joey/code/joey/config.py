"""Every number Joey is expected to change lives in this file.

Read the comment above a value before changing it. Distances are millimetres,
servo pulses are microseconds (us), times are seconds.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

# ---------------------------------------------------------------------------
# Files
# ---------------------------------------------------------------------------
CODE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = CODE_DIR / "data"
CALIBRATION_FILE = DATA_DIR / "calibration.json"
CALIBRATION_RAW_FILE = DATA_DIR / "calibration_raw.csv"
HOLDOUT_FILE = DATA_DIR / "holdout.csv"
POSES_FILE = DATA_DIR / "poses.json"
SENSE_LOG_FILE = DATA_DIR / "sense_log.csv"

# ---------------------------------------------------------------------------
# Sensing station geometry (VL53L0X looking at a backstop)
# ---------------------------------------------------------------------------
# Distance from the VL53L0X lens to the face of the backstop. With no brick
# the sensor should read about this much (plus the sensor's own offset).
SENSOR_TO_STOP_MM = 105.0

# A brick is pushed against the backstop with its LONG side pointing at the
# sensor, so the sensor sees the near end of the brick. Real LEGO lengths:
# 8 mm per stud, minus 0.2 mm play.
BRICK_LENGTH_MM = {
    "2x2": 15.8,
    "2x4": 31.8,
    "2x6": 47.8,
}
EMPTY = "empty"
REJECT = "reject"
BRICK_LABELS = ("2x2", "2x4", "2x6")
ALL_LABELS = (EMPTY,) + BRICK_LABELS


def expected_reading_mm(label: str) -> float:
    """What a perfect sensor would read for this label (no offset, no noise)."""
    if label == EMPTY:
        return SENSOR_TO_STOP_MM
    return SENSOR_TO_STOP_MM - BRICK_LENGTH_MM[label]


# ---------------------------------------------------------------------------
# Sensor reading and calibration
# ---------------------------------------------------------------------------
# One "group" = this many raw readings; we keep the MEDIAN, so one or two
# wild readings cannot fool the classifier. Use an odd number.
GROUP_SIZE = 9
# Readings outside this window are thrown away as invalid (the VL53L0X
# reports about 8190 mm when it sees nothing).
VALID_MIN_MM = 20.0
VALID_MAX_MM = 300.0
# A group needs at least this many valid readings...
MIN_VALID_IN_GROUP = 7
# ...and its median absolute deviation must be at most this (a hand in the
# way or a brick still sliding makes the readings jumpy).
MAX_GROUP_MAD_MM = 2.0
# Sensor timing budget. Longer = less noise but slower. 100 ms -> about
# 1 s for a 9-reading group, well inside the 10 s per-brick limit.
TIMING_BUDGET_US = 100_000

# Calibration: how many times to place each label (re-seat the brick each
# time, so the calibration learns your real placement wobble).
PRESENTATIONS_PER_LABEL = 10
# Extra room added outside the spread seen during calibration.
ACCEPT_MARGIN_MM = 2.0
# Minimum width of the "reject gap" between two neighbouring labels. A
# reading in a gap is never guessed; Joey re-seats the brick instead.
MIN_REJECT_GAP_MM = 3.0

# ---------------------------------------------------------------------------
# Hold-out test (pass criteria)
# ---------------------------------------------------------------------------
HOLDOUT_TRIALS = 30           # 10 of each brick, shuffled
HOLDOUT_REQUIRED_CORRECT = 27  # 27/30 = 90 %
TRIAL_TIME_LIMIT_S = 10.0     # from "brick placed" to a decision

# ---------------------------------------------------------------------------
# Servos on the PCA9685 (50 Hz)
# ---------------------------------------------------------------------------
PWM_FREQUENCY_HZ = 50
PCA9685_ADDRESS = 0x40

# Absolute pulse range the code will ever allow, no matter what the joint
# limits below say. Do not widen these.
HARD_MIN_US = 600
HARD_MAX_US = 2400

# Largest single jog step allowed while teaching.
MAX_JOG_US = 50


@dataclass(frozen=True)
class Joint:
    name: str
    channel: int
    servo: str
    min_us: int          # explicit limit: never commanded below this
    max_us: int          # explicit limit: never commanded above this
    speed_us_per_s: int  # how fast playback moves this joint


# Joint limits START NARROW on purpose. While teaching, jog toward a limit;
# if the joint still has free travel (no binding, no buzzing, no collision),
# widen that limit by 25 us at most, save, restart, and test again.
JOINTS = (
    Joint("base",     0, "MG996R", 1200, 1800, 400),
    Joint("shoulder", 1, "MG996R", 1200, 1800, 300),
    Joint("elbow",    2, "MG996R", 1200, 1800, 300),
    Joint("jaw",      3, "MG90S",  1200, 1800, 600),
)
ARM_JOINTS = ("base", "shoulder", "elbow")
JAW_JOINT = "jaw"

# Time between interpolation steps during playback (one PWM frame = 20 ms).
MOTION_STEP_S = 0.02


def joint_by_name(name: str) -> Joint:
    for joint in JOINTS:
        if joint.name == name:
            return joint
    raise KeyError(f"No joint called {name!r}. Joints: {', '.join(j.name for j in JOINTS)}")


def check_joint_table(joints=JOINTS) -> list:
    """Return a list of problems with the joint table (empty list = OK)."""
    problems = []
    channels = set()
    names = set()
    for j in joints:
        if j.channel in channels:
            problems.append(f"Channel {j.channel} is used twice.")
        if j.name in names:
            problems.append(f"Joint name {j.name} is used twice.")
        channels.add(j.channel)
        names.add(j.name)
        if not 0 <= j.channel <= 15:
            problems.append(f"{j.name}: channel {j.channel} is not 0-15.")
        if not HARD_MIN_US <= j.min_us < j.max_us <= HARD_MAX_US:
            problems.append(
                f"{j.name}: limits {j.min_us}-{j.max_us} us must sit inside "
                f"{HARD_MIN_US}-{HARD_MAX_US} us with min below max."
            )
        if j.speed_us_per_s <= 0 or j.speed_us_per_s > 1000:
            problems.append(f"{j.name}: speed must be 1-1000 us per second.")
    return problems
