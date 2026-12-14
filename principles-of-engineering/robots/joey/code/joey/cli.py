"""Command line for Joey's arm.  Run ``python3 -m joey --help``.

Without ``--hardware`` every command runs on the simulator: no I2C, no servo
pulses, nothing moves. Servo code is only imported by teach, play and stop,
so ``sense`` can never move the arm.
"""
from __future__ import annotations

import argparse
import csv
import random
import signal
import sys
import time
from pathlib import Path
from typing import Callable, List

from . import config
from .calibration import Calibration, CalibrationError, GroupRecord, fit, load_records, save_records
from .scoring import Report, balanced_plan, run_trial, save_trials
from .sensors import SimulatedBench, read_stable_group

SIM_DIR = config.DATA_DIR / "sim"


def say(text: str) -> None:
    print(text, flush=True)


def describe(label: str) -> str:
    if label == config.EMPTY:
        return "NOTHING: clear the station completely"
    return f"ONE {label} brick, long side toward the sensor, pushed flat against the backstop"


def default_paths(hardware: bool) -> dict:
    if hardware:
        return {"calibration": config.CALIBRATION_FILE, "raw": config.CALIBRATION_RAW_FILE,
                "holdout": config.HOLDOUT_FILE, "poses": config.POSES_FILE, "sense": config.SENSE_LOG_FILE}
    return {"calibration": SIM_DIR / "calibration.json", "raw": SIM_DIR / "calibration_raw.csv",
            "holdout": SIM_DIR / "holdout.csv", "poses": SIM_DIR / "poses.json", "sense": SIM_DIR / "sense_log.csv"}


def require_word(word: str, prompt: str, read: Callable[[str], str] = input) -> bool:
    answer = read(f"{prompt} Type {word} to continue, anything else to cancel: ").strip()
    if answer != word:
        say("Cancelled. Nothing moved.")
        return False
    return True


class _Terminate(Exception):
    pass


def _on_sigterm(signum, frame):
    raise _Terminate()


# ---------------------------------------------------------------------------
# Sensor setup shared by several commands
# ---------------------------------------------------------------------------
def make_station(args):
    """Return (sensor, place_fn, clock). place_fn(label) gets that label placed."""
    if args.hardware:
        from .sensors import VL53L0XSensor

        sensor = VL53L0XSensor()

        def place(label):
            input(f"Place {describe(label)}. Press Enter when your hand is clear. ")

        return sensor, place, time.monotonic
    bench = SimulatedBench(seed=args.seed)
    return bench, bench.place, bench.clock


def collect(sensor, place, plan: List[str], clock=time.monotonic, start_number: int = 1) -> List[GroupRecord]:
    records = []
    for i, label in enumerate(plan, start=start_number):
        for attempt in range(3):
            say(f"Placement {i} of {len(plan) + start_number - 1}: {label}")
            place(label)
            group = read_stable_group(sensor, clock=clock)
            if group.stable:
                records.append(GroupRecord(i, label, round(group.median, 2), round(group.mad, 2)))
                say(f"  recorded {group.median:.1f} mm")
                break
            say(f"  unstable reading: {group.problem}. Re-seat and try again.")
        else:
            say(f"  skipped placement {i} after 3 unstable tries")
    return records


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------
def cmd_check(args) -> int:
    problems = config.check_joint_table()
    say("Joints (PCA9685 at 50 Hz):")
    for j in config.JOINTS:
        say(f"  channel {j.channel}: {j.name} ({j.servo}), limits {j.min_us}-{j.max_us} us, speed {j.speed_us_per_s} us/s")
    say(f"Sensor to backstop: {config.SENSOR_TO_STOP_MM:.0f} mm. Ideal readings: " + ", ".join(
        f"{l} {config.expected_reading_mm(l):.1f} mm" for l in config.ALL_LABELS))
    paths = default_paths(args.hardware)
    if Path(paths["calibration"]).exists():
        say(Calibration.load(paths["calibration"]).describe())
    else:
        say(f"No calibration yet at {paths['calibration']}.")
    if Path(paths["poses"]).exists():
        from .playback import REQUIRED_POSES
        from .servos import PoseBook

        book = PoseBook.load(paths["poses"], for_hardware=args.hardware)
        missing = book.missing(REQUIRED_POSES)
        say(f"Poses: {len(book.poses)} saved. " + ("All required poses present." if not missing
                                                    else "Still to teach: " + "; ".join(missing)))
    else:
        say(f"No poses yet at {paths['poses']}.")
    for p in problems:
        say("PROBLEM: " + p)
    return 1 if problems else 0


def cmd_calibrate(args) -> int:
    paths = default_paths(args.hardware)
    out = Path(args.out or paths["calibration"])
    raw = Path(args.raw or paths["raw"])
    if args.from_csv:
        records = load_records(args.from_csv)
    else:
        sensor, place, clock = make_station(args)
        plan = [label for label in config.ALL_LABELS for _ in range(args.presentations)]
        random.Random(args.seed).shuffle(plan)
        say(f"Calibration: {len(plan)} placements in a shuffled order. One brick at a time.")
        records = collect(sensor, place, plan, clock=clock)
        save_records(records, raw)
        say(f"Raw placements saved to {raw}")
    try:
        calibration = fit(records)
    except CalibrationError as exc:
        say(f"CALIBRATION FAILED: {exc}")
        return 1
    calibration.save(out)
    say(calibration.describe())
    say(f"Saved to {out}")
    return 0


def cmd_score(args) -> int:
    paths = default_paths(args.hardware)
    calibration = Calibration.load(args.calibration or paths["calibration"])
    sensor, place, clock = make_station(args)
    plan = balanced_plan(args.trials, seed=args.seed)
    say(f"Hold-out test: {len(plan)} trials. The timer starts when you press Enter.")
    trials = []
    for n, label in enumerate(plan, start=1):
        say(f"Trial {n} of {len(plan)}: {label}")
        place(label)
        trial = run_trial(n, label, sensor, calibration, clock=clock)
        verdict = "correct" if trial.correct else ("REJECT" if trial.predicted == config.REJECT else "WRONG")
        say(f"  decided {trial.predicted} in {trial.seconds:.1f} s: {verdict}")
        trials.append(trial)
        if args.hardware:
            input("Remove the brick. Press Enter. ")
    report = Report(trials, required_trials=args.trials)
    out = save_trials(trials, Path(args.out or paths["holdout"]))
    say(report.summary())
    say(f"Trials saved to {out}")
    return 0 if report.passed else 2


def cmd_sense(args) -> int:
    """Sense only. Never imports servo code, so it is safe to run at boot."""
    paths = default_paths(args.hardware)
    cal_path = Path(args.calibration or paths["calibration"])
    calibration = Calibration.load(cal_path) if cal_path.exists() else None
    if args.hardware:
        from .sensors import VL53L0XSensor

        sensor, clock, sleep = VL53L0XSensor(), time.monotonic, time.sleep
    else:
        sensor = SimulatedBench(seed=args.seed)
        clock, sleep = sensor.clock, sensor.clock.sleep
        rng = random.Random(args.seed)
    log = Path(args.log) if args.log else None
    if log:
        log.parent.mkdir(parents=True, exist_ok=True)
        new = not log.exists()
        handle = log.open("a", newline="")
        writer = csv.writer(handle)
        if new:
            writer.writerow(["unix_time", "median_mm", "label"])
    say("SENSE ONLY: servos are never touched by this command. Ctrl+C to end.")
    n = 0
    try:
        while args.count == 0 or n < args.count:
            if not args.hardware:
                sensor.place(rng.choice(config.ALL_LABELS))
            group = read_stable_group(sensor, clock=clock)
            median = group.median if group.stable else None
            label = calibration.classify(median).label if calibration else "uncalibrated"
            reading = f"{median:.1f} mm" if median is not None else "no stable reading"
            say(f"{reading}: {label}")
            if log:
                writer.writerow([round(time.time(), 2), "" if median is None else round(median, 2), label])
                handle.flush()
            n += 1
            sleep(args.interval)
    except KeyboardInterrupt:
        say("Sensing ended.")
    finally:
        if log:
            handle.close()
    return 0


def simulation_poses():
    from .servos import SOURCE_SIM, Pose, PoseBook

    book = PoseBook(source=SOURCE_SIM)
    base = {"home": 1500, "station_above": 1350, "station": 1350,
            "bin_2x2": 1600, "bin_2x4": 1680, "bin_2x6": 1760}
    for name, b in base.items():
        low = name == "station"
        book.add(Pose(name, {"base": b, "shoulder": 1600 if low else 1450, "elbow": 1650 if low else 1500}))
    book.add(Pose("jaw_open", {"jaw": 1300}))
    book.add(Pose("jaw_closed", {"jaw": 1700}))
    return book


def _open_arm(args):
    from .servos import Arm, PCA9685Driver, SimServoDriver

    if args.hardware:
        return Arm(PCA9685Driver())
    return Arm(SimServoDriver(), sleep=lambda s: None)


def _safety_banner():
    say("SAFETY: the motor supply must be on its own switch, separate from the Pi's power.")
    say("SAFETY: keep hands out of the arm's reach while it is enabled. Ctrl+C or s stops it;")
    say("        the servos go limp and the arm sags. Then switch OFF the motor supply.")


def _finish(arm):
    try:
        arm.stop()
    finally:
        arm.driver.close()
    say("STOPPED. All servo signals are off. Switch OFF the motor supply now.")


def cmd_teach(args) -> int:
    from .servos import PoseBook
    from .teach import run_teach

    path = Path(args.poses or default_paths(args.hardware)["poses"])
    poses = PoseBook.load(path, for_hardware=args.hardware) if path.exists() else PoseBook(
        source="taught-on-hardware" if args.hardware else "simulation")
    _safety_banner()
    if args.hardware and not require_word("YES", "Is the arm clamped down and the area clear?"):
        return 1
    arm = _open_arm(args)   # opening the board sends no pulses
    try:
        run_teach(arm, poses, path)
    except (KeyboardInterrupt, _Terminate):
        say("Stop requested.")
    finally:
        _finish(arm)
    return 0


def cmd_play(args) -> int:
    from .playback import Sorter
    from .servos import PoseBook, StopRequested

    paths = default_paths(args.hardware)
    calibration = Calibration.load(args.calibration or paths["calibration"])
    pose_path = Path(args.poses or paths["poses"])
    if args.hardware:
        poses = PoseBook.load(pose_path, for_hardware=True)
    else:
        poses = PoseBook.load(pose_path) if pose_path.exists() else simulation_poses()

    sensor, place, clock = make_station(args)
    arm = _open_arm(args)
    on_step = None
    if not args.hardware:
        def on_step(step):   # the simulated gripper really takes the brick
            if step == ("pose", "jaw_closed"):
                sensor.remove()
    sorter = Sorter(arm, sensor, calibration, poses, say=say, clock=clock,
                    sleep=time.sleep if args.hardware else (lambda s: None), on_step=on_step)
    _safety_banner()
    try:
        if args.hardware:
            if not require_word("YES", "Outputs cleared. Arm clamped, area clear, teacher has now switched ON the motor supply?"):
                return 1
            if not require_word("MOVE", "The first move JUMPS straight to the home pose."):
                return 1
        sorter.start()
        say("At home. One brick at a time.")
        done = 0
        rng = random.Random(args.seed)
        while args.count == 0 or done < args.count:
            if not sorter.station_empty():
                say("The station is not empty. Remove everything, then continue.")
                if args.hardware:
                    input("Press Enter when the station is clear. ")
                    continue
                sensor.remove()
            if args.hardware:
                answer = input("Place ONE brick, long side to the sensor. Enter = sort, q = quit, s = stop: ").strip()
                if answer in ("q", "s"):
                    break
            else:
                place(rng.choice(config.BRICK_LABELS))
            started = time.monotonic()
            result = sorter.sort_one()
            if args.hardware:
                elapsed = time.monotonic() - started
                say(f"FULL CYCLE: {elapsed:.2f} s, decision {result.decision.label}. Check the actual bin.")

            done += 1
    except StopRequested as exc:
        say(f"SAFE STOP: {exc}.")
    except (KeyboardInterrupt, _Terminate):
        say("Stop requested.")
    finally:
        _finish(arm)
    return 0


def cmd_stop(args) -> int:
    if not args.hardware:
        say("Simulator: nothing to stop. With --hardware this turns off all 16 PCA9685 outputs.")
        return 0
    from .servos import PCA9685Driver

    driver = PCA9685Driver()   # opening it turns every output off
    driver.close()
    say("All 16 PCA9685 outputs are off. Switch OFF the motor supply.")
    return 0


def cmd_sim(args) -> int:
    """Whole pipeline offline, nothing saved: calibrate, hold-out score, sort 3 bricks."""
    bench = SimulatedBench(seed=args.seed)
    plan = [l for l in config.ALL_LABELS for _ in range(config.PRESENTATIONS_PER_LABEL)]
    random.Random(args.seed).shuffle(plan)
    say("1. Calibrating on the simulated bench.")
    records = []
    for i, label in enumerate(plan, start=1):
        bench.place(label)
        group = read_stable_group(bench, clock=bench.clock)
        if group.stable:
            records.append(GroupRecord(i, label, group.median, group.mad))
    calibration = fit(records)
    say(calibration.describe())
    say("2. Hold-out test with fresh placements.")
    trials = []
    for n, label in enumerate(balanced_plan(seed=args.seed + 1), start=1):
        bench.place(label)
        trials.append(run_trial(n, label, bench, calibration, clock=bench.clock))
    report = Report(trials)
    say(report.summary())
    say("3. Sorting three bricks with simulated servos and simulation-only poses.")
    from .playback import Sorter
    from .servos import Arm, SimServoDriver

    arm = Arm(SimServoDriver(), sleep=bench.clock.sleep)
    sorter = Sorter(arm, bench, calibration, simulation_poses(), say=say, clock=bench.clock,
                    sleep=bench.clock.sleep,
                    on_step=lambda step: bench.remove() if step == ("pose", "jaw_closed") else None)
    sorter.start()
    for label in config.BRICK_LABELS:
        bench.place(label)
        sorter.sort_one()
    arm.stop()
    say(f"Simulated servo commands sent: {len(arm.driver.log)}. Nothing was saved.")
    return 0 if report.passed else 2


# ---------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python3 -m joey", description="Joey's brick-sorting arm.")
    sub = p.add_subparsers(dest="command", required=True)

    def add(name, func, help_text, hardware=True):
        sp = sub.add_parser(name, help=help_text, description=help_text)
        if hardware:
            sp.add_argument("--hardware", action="store_true",
                            help="use the real Pi hardware (default: simulator)")
        sp.add_argument("--seed", type=int, default=1, help="simulator random seed")
        sp.set_defaults(func=func)
        return sp

    add("sim", cmd_sim, "run the whole pipeline offline; saves nothing", hardware=False)
    add("check", cmd_check, "show settings, calibration and pose status; moves nothing")
    c = add("calibrate", cmd_calibrate, "place labelled bricks and build the classifier")
    c.add_argument("--presentations", type=int, default=config.PRESENTATIONS_PER_LABEL)
    c.add_argument("--from-csv", help="refit from a saved raw CSV instead of placing bricks")
    c.add_argument("--out"), c.add_argument("--raw")
    s = add("score", cmd_score, "hold-out test: 30 trials, need 27 correct within 10 s each")
    s.add_argument("--trials", type=int, default=config.HOLDOUT_TRIALS)
    s.add_argument("--calibration"), s.add_argument("--out")
    se = add("sense", cmd_sense, "sense only, never moves servos (safe for systemd)")
    se.add_argument("--count", type=int, default=0, help="readings to take; 0 = forever")
    se.add_argument("--interval", type=float, default=1.0)
    se.add_argument("--calibration"), se.add_argument("--log")
    t = add("teach", cmd_teach, "jog joints and save named poses")
    t.add_argument("--poses")
    pl = add("play", cmd_play, "sort bricks one at a time with taught poses")
    pl.add_argument("--poses"), pl.add_argument("--calibration")
    pl.add_argument("--count", type=int, default=0, help="bricks to sort; 0 = until you quit (simulator default 3)")
    add("stop", cmd_stop, "turn off every PCA9685 output")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "play" and not getattr(args, "hardware", False) and args.count == 0:
        args.count = 3
    if getattr(args, "hardware", False):
        try:
            signal.signal(signal.SIGTERM, _on_sigterm)
        except ValueError:
            pass   # not in the main thread (tests)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
