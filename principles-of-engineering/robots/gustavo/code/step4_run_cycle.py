"""Step 4: one supervised autonomous cycle on the real robot.

    python step4_run_cycle.py --check    preflight only: nothing moves
    python step4_run_cycle.py            checklist, arm, then ONE cycle

The program runs one cycle and exits. There is no way to steer the robot
from the keyboard, and there is no network control. During the cycle the
only human input is the physical kill switch.
"""

import argparse
import signal

from scoopbot import calibration
from scoopbot.body import Body, NotReady
from scoopbot.calibrate import type_arm
from scoopbot.config import Settings
from scoopbot.cycle import run_cycle
from scoopbot.hardware import close_hardware, open_hardware, start_guard

CHECKLIST = [
    "A teacher is standing at the arena",
    "One person has a hand on the kill switch and will watch the robot the whole time",
    "The robot is on the floor inside the arena, scoop pointing away from the walls",
    "One paper ball and the dock are in the arena, and nothing else is on the floor",
    "No hands, feet, hair or cables are inside the arena",
    "The light is the same as when you scored the colours",
]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--check", action="store_true", help="preflight only, no motion")
    args = parser.parse_args()
    settings = Settings()

    colors = calibration.load_json(calibration.COLORS_FILE)
    cal = calibration.load_json(calibration.ROBOT_FILE)
    problems = (calibration.color_problems(colors, settings)
                + calibration.robot_cal_problems(cal, settings))
    if problems:
        raise SystemExit("Not ready, nothing was powered:\n  " + "\n  ".join(problems))

    def stop_on_signal(signum, frame):      # Ctrl-C, or the terminal closing
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, stop_on_signal)
    signal.signal(signal.SIGHUP, stop_on_signal)

    hw = open_hardware(settings)
    body = Body(hw, settings, cal)
    start_guard(body)
    try:
        problems = body.preflight()
        if problems:
            raise SystemExit("Preflight failed:\n  " + "\n  ".join(problems))
        print("Preflight passed: kill switch RUN, camera live, distance sensor live, "
              "calibration complete.")
        if args.check:
            return

        def confirm():
            for line in CHECKLIST:
                if input(f"  {line}?  y/n > ").strip().lower() != "y":
                    return False
            return type_arm(input)

        try:
            body.arm(confirm)
        except NotReady as error:
            raise SystemExit(str(error))

        outcome = run_cycle(body, calibration.models_from(colors))
        print(f"\nResult: {outcome.reason}")
        if outcome.ok:
            print("The sequence finished. The robot cannot tell whether the paper is in the")
            print("tray: look, and record what you see.")
    except KeyboardInterrupt:
        print("\nStopped from the keyboard.")
    finally:
        body.disarm()
        body.motors.latch_off()      # motors off for good before the pins are released
        close_hardware(hw)


if __name__ == "__main__":
    main()
