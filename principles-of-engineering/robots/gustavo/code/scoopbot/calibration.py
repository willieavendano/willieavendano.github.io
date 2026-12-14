"""The two calibration files, and the checks that decide if they are usable.

  calibration/colors.json   learned colour models and their held-out score
  calibration/robot.json    servo poses, wheel wiring, turn speed, dock distance

A real run refuses to arm unless both pass the checks below.
"""

import json
import time
from pathlib import Path

from .config import POSES
from .vision import ColorModel

CAL_DIR = Path(__file__).resolve().parent.parent / "calibration"
COLORS_FILE = CAL_DIR / "colors.json"
ROBOT_FILE = CAL_DIR / "robot.json"

TARGETS = ("paper", "dock")
REQUIRED_CHECKS = ("kill_switch_tested", "wheel_directions_checked",
                   "range_clear_with_scoop_up")


def load_json(path):
    path = Path(path)
    if not path.exists():
        return None
    return json.loads(path.read_text())


def save_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


def models_from(colors):
    """{name: ColorModel} from the contents of colors.json."""
    return {name: ColorModel(**colors["models"][name]) for name in TARGETS}


def color_problems(colors, settings, now=None):
    """Why colors.json cannot be used for a real run (empty list = usable)."""
    if not colors:
        return ["no colour file: run step2_colors.py learn, then score"]
    if any(name not in colors.get("models", {}) for name in TARGETS):
        return ["colour file lacks a paper or dock model: run step2_colors.py learn"]
    score = colors.get("score")
    if not score:
        return ["colours were never scored on held-out scenes: run step2_colors.py score"]
    problems = []
    if not score.get("passed"):
        problems.append("colours failed the held-out score: fix the colours and score again")
    if colors.get("simulated"):
        problems.append("simulated photos cannot arm the real robot")
    age_h = ((now if now is not None else time.time()) - score.get("scored_at", 0)) / 3600
    if age_h < 0 or age_h > settings.max_color_age_h:
        problems.append(f"colour score is {age_h:.0f} h old (limit {settings.max_color_age_h:.0f} h): "
                        "take new held-out scenes in today's light and score again")
    return problems


def robot_cal_problems(cal, settings):
    """Why robot.json cannot be used (empty list = usable)."""
    if not cal:
        return ["no robot calibration: run step3_calibrate.py"]
    problems = []
    servo = cal.get("servo", {})
    for name in POSES:
        angle = servo.get(name)
        if not isinstance(angle, (int, float)) or not 0 <= angle <= 180:
            problems.append(f"servo pose {name} is missing or outside 0..180")
    motors = cal.get("motors", {})
    for name in ("creep_pwm", "turn_pwm"):
        value = motors.get(name)
        if not isinstance(value, (int, float)) or not 0.15 <= value <= 0.8:
            problems.append(f"{name} is missing or outside 0.15..0.8")
    turn_s = motors.get("seconds_per_full_turn")
    if not isinstance(turn_s, (int, float)) or not 0.5 <= turn_s <= 20:
        problems.append("seconds_per_full_turn is missing or outside 0.5..20")
    dock = cal.get("dock", {})
    stop_mm = dock.get("stop_mm")
    low, high = settings.obstacle_stop_mm + 20, 400
    if not isinstance(stop_mm, (int, float)) or not low <= stop_mm <= high:
        problems.append(f"dock stop_mm is missing or outside {low:.0f}..{high} mm")
    near = dock.get("near_area_frac")
    if not isinstance(near, (int, float)) or not 0.02 <= near <= 1:
        problems.append("dock near_area_frac is missing or outside 0.02..1")
    for name in REQUIRED_CHECKS:
        if cal.get("checks", {}).get(name) is not True:
            problems.append(f"calibration check not passed: {name}")
    return problems
