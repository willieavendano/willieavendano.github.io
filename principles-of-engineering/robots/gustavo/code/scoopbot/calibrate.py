"""The guided hardware calibration (step 3).

calibrate() asks questions through `ask` and prints through `say`, so the
tests can run the whole procedure against the simulator with scripted
answers. On the robot, ask is input() and say is print().

The only motion here is: servos stepped to angles you type, each wheel run
once for 0.4 s with the robot on a stand, and one timed spin on the floor.
None of it is driving.
"""

import statistics
import time

from . import calibration
from .body import NotReady
from .config import POSES
from .vision import detect

POSE_HELP = {
    "keeper_open": "keeper flap fully clear of the scoop mouth",
    "keeper_closed": "keeper flap resting on a paper ball in the scoop, not crushing it",
    "scoop_down": "scoop lip 1–2 mm above the floor, servo not straining",
    "scoop_carry": "scoop raised about 2 cm, and below the range sensor's view",
    "scoop_drop": "scoop tipped so a paper ball slides out forward",
}


class CalibrationFailed(Exception):
    pass


def type_arm(ask):
    """The arming question. Only the exact word ARM counts."""
    return ask("Type ARM (capitals) to allow motion, anything else to refuse: ").strip() == "ARM"


def calibrate(body, models, ask, say, creep_pwm=0.35, turn_pwm=0.40):
    """Run the whole procedure. Returns the calibration dict (not yet saved)."""
    hw, s = body.hw, body.settings
    cal = {"servo": {}, "dock": {}, "checks": {},
           "motors": {"left_invert": False, "right_invert": False, "swap_sides": False,
                      "creep_pwm": creep_pwm, "turn_pwm": turn_pwm}}
    body.cal = cal

    # ---- 1. Kill switch (no motion, not armed) -------------------------
    say("\n1. KILL SWITCH. Put the robot on its stand, wheels off the ground.")
    ask("   Flip the kill switch to STOP, then press Enter: ")
    if hw.kill.is_safe():
        raise CalibrationFailed("the Pi still reads RUN with the switch at STOP: fix the wiring")
    ask("   Flip it back to RUN, then press Enter: ")
    if not hw.kill.is_safe():
        raise CalibrationFailed("the Pi reads STOP with the switch at RUN: fix the wiring")
    cal["checks"]["kill_switch_tested"] = True
    say("   Kill switch reads correctly both ways.")

    # ---- 2. Servo poses (armed, on the stand) --------------------------
    say("\n2. SERVO POSES. Hands clear: the first move of each servo is a jump.")
    say("   Type an angle 0..180 to move there, +, -, ++ or -- to nudge, ok to keep it.")
    body.arm(lambda: type_arm(ask), need_cal=False)
    for name in ("keeper_open", "keeper_closed", "scoop_down", "scoop_carry", "scoop_drop"):
        cal["servo"][name] = _jog(body, POSES[name], name, ask, say)

    # ---- 3. Does the raised scoop block the range sensor? --------------
    say("\n3. RANGE SENSOR. Aim at a matte target 60–80 cm away, with the path clear.")
    body.move_servo(POSES["keeper_closed"], cal["servo"]["keeper_closed"])
    body.move_servo(POSES["scoop_carry"], cal["servo"]["scoop_carry"])
    ask("   Press Enter when the view ahead is clear: ")
    clear_mm = _median_range(body)
    if clear_mm < 400:
        raise CalibrationFailed(
            f"range reads {clear_mm:.0f} mm in open space: the raised scoop or the keeper "
            "is in the sensor's view. Lower scoop_carry or raise the sensor.")
    cal["checks"]["range_clear_with_scoop_up"] = True
    say(f"   Range reads {clear_mm:.0f} mm with the scoop up. Good.")

    # ---- 4. Wheel directions (armed, still on the stand) ---------------
    say("\n4. WHEELS. Still on the stand. Each wheel will run for 0.4 s.")
    _check_wheel(body, "LEFT", ask, say)
    _check_wheel(body, "RIGHT", ask, say)
    cal["checks"]["wheel_directions_checked"] = True
    body.disarm()

    # ---- 5. Turn speed (on the floor, re-armed) ------------------------
    say("\n5. TURN SPEED. Put the robot on the floor in the middle of the arena.")
    say("   Mark where its nose points. It will spin to the RIGHT for 1 second.")
    body.arm(lambda: type_arm(ask), need_cal=False)
    body.drive_pulse(turn_pwm, -turn_pwm, 1.0, need_cal=False)
    body.disarm()
    degrees = float(ask("   How many degrees did it turn? (a full turn is 360): "))
    if not 18 <= degrees <= 720:
        raise CalibrationFailed("that turn is too small or too large: change turn_pwm and retry")
    cal["motors"]["seconds_per_full_turn"] = round(360.0 / degrees, 2)

    # ---- 6. Dock distance (no motion: you place the robot) -------------
    say("\n6. DOCK. Place the robot by hand, square to the backboard, with the")
    say("   scoop over the middle of the tray, exactly where it should drop.")
    ask("   Press Enter when it is in place: ")
    stop_mm = _median_range(body)
    frame = body.look()
    dock = detect(frame.image, models["dock"], s.min_dock_area_px)
    if not dock.found:
        raise CalibrationFailed("the camera does not see the dock colour from the drop position")
    cal["dock"] = {"stop_mm": round(stop_mm), "near_area_frac": round(dock.area_frac * 0.6, 3)}
    say(f"   Drop position: {stop_mm:.0f} mm from the backboard, "
        f"dock fills {dock.area_frac:.0%} of the picture.")

    problems = calibration.robot_cal_problems(cal, s)
    if problems:
        raise CalibrationFailed("; ".join(problems))
    cal["saved_at"] = time.time()
    return cal


def _jog(body, channel, name, ask, say):
    say(f"   {name}: {POSE_HELP[name]}")
    angle = None
    while True:
        shown = "not set" if angle is None else f"{angle:.0f}"
        answer = ask(f"     {name} [{shown}] > ").strip().lower()
        nudges = {"+": 2, "-": -2, "++": 10, "--": -10}
        if answer == "ok":
            if angle is not None:
                return angle
            say("     Move it somewhere first.")
            continue
        if answer in nudges:
            if angle is None:
                say("     Type a starting angle first (90 is the middle).")
                continue
            target = angle + nudges[answer]
        else:
            try:
                target = float(answer)
            except ValueError:
                say("     Type a number, +, -, ++, -- or ok.")
                continue
        angle = max(0.0, min(180.0, target))
        body.move_servo(channel, angle)


def _median_range(body, readings=5):
    return statistics.median(body.range_mm() for _ in range(readings))


def _check_wheel(body, side, ask, say):
    """Run one wheel and fix the wiring flags until it is the right wheel
    turning the right way."""
    motors = body.cal["motors"]
    pwm = motors["creep_pwm"]
    for _ in range(4):
        left, right = (pwm, 0.0) if side == "LEFT" else (0.0, pwm)
        try:
            result = body.drive_pulse(left, right, 0.4, need_cal=False)
        except NotReady as error:
            raise CalibrationFailed(str(error)) from error
        if result == "blocked":
            raise CalibrationFailed("something is within 12 cm of the range sensor: clear it")
        answer = ask(f"   Did ONLY the {side} wheel spin FORWARD? "
                     "y = yes, b = it spun backward, o = the other wheel spun: ").strip().lower()
        if answer == "y":
            return
        if answer == "o":
            motors["swap_sides"] = not motors["swap_sides"]
        elif answer == "b":
            key = "left_invert" if side == "LEFT" else "right_invert"
            motors[key] = not motors[key]
        else:
            say("   Answer y, b or o.")
    raise CalibrationFailed(f"the {side} wheel never ran correctly: check the motor wiring")
