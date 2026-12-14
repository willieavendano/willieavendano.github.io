"""Step 3: calibrate the real robot. Run this on the Pi, with a teacher present.

    python step3_calibrate.py

You need a passing colour score from step 2 first, because the last part
measures how the dock looks from the drop position.

Start with the robot on a stand so both wheels are off the ground.
"""

from scoopbot import calibration
from scoopbot.body import Body, NotReady, SafetyFault
from scoopbot.calibrate import CalibrationFailed, calibrate
from scoopbot.config import Settings
from scoopbot.hardware import close_hardware, open_hardware, start_guard


def main():
    settings = Settings()
    colors = calibration.load_json(calibration.COLORS_FILE)
    problems = calibration.color_problems(colors, settings)
    if problems:
        raise SystemExit("Colours are not ready:\n  " + "\n  ".join(problems))

    hw = open_hardware(settings)
    body = Body(hw, settings)
    start_guard(body)
    try:
        cal = calibrate(body, calibration.models_from(colors), ask=input, say=print)
        calibration.save_json(calibration.ROBOT_FILE, cal)
        print(f"\nSaved {calibration.ROBOT_FILE}")
    except (CalibrationFailed, NotReady, SafetyFault, ValueError) as error:
        print(f"\nCalibration stopped, nothing was saved: {error}")
    except KeyboardInterrupt:
        print("\nCalibration cancelled, nothing was saved.")
    finally:
        body.disarm()
        close_hardware(hw)


if __name__ == "__main__":
    main()
