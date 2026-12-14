import io
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from joey import config
from joey.calibration import GroupRecord, fit
from joey.cli import main, simulation_poses
from joey.playback import REQUIRED_POSES, Sorter, routine_for
from joey.servos import Arm, Pose, PoseBook, SimServoDriver, StopRequested
from joey.teach import run_teach

CODE_DIR = Path(__file__).resolve().parent.parent


class FixedSensor:
    """Always reads the same value (or a scripted list)."""

    def __init__(self, *values):
        self.values = list(values)

    def read_mm(self):
        return self.values[0] if len(self.values) == 1 else self.values.pop(0)


def calibration():
    recs = []
    for label in config.ALL_LABELS:
        for k in range(5):
            recs.append(GroupRecord(len(recs), label, config.expected_reading_mm(label) + (k % 3) - 1))
    return fit(recs)


def ticking_clock(step=0.5):
    """A fake clock that moves forward every time it is read (no real waiting)."""
    t = [0.0]

    def clock():
        t[0] += step
        return t[0]
    return clock


def sorter(sensor, **kw):
    arm = Arm(SimServoDriver(), sleep=lambda s: None)
    return Sorter(arm, sensor, calibration(), simulation_poses(), say=lambda s: None,
                  sleep=lambda s: None, clock=ticking_clock(), **kw), arm


class PlaybackTests(unittest.TestCase):
    def test_reject_and_empty_never_move(self):
        cal = calibration()
        bands = sorted(cal.bands, key=lambda b: b.center_mm)
        gap = (bands[0].high_mm + bands[1].low_mm) / 2
        for value in (gap, config.SENSOR_TO_STOP_MM, 10_000):
            s, arm = sorter(FixedSensor(value))
            s.start()
            arm.driver.log.clear()
            result = s.sort_one()
            self.assertFalse(result.moved)
            self.assertEqual(arm.driver.log, [])

    def test_good_brick_runs_routine_to_its_bin(self):
        class Station:
            label = "2x4"

            def read_mm(self):
                return config.expected_reading_mm(self.label)

        station = Station()

        def taken(step):
            if step == ("pose", "jaw_closed"):
                station.label = config.EMPTY

        s, arm = sorter(station, on_step=taken)
        s.start()
        result = s.sort_one()
        self.assertTrue(result.moved)
        self.assertEqual(result.steps_done, routine_for("2x4"))
        self.assertIn(("pose", "bin_2x4"), result.steps_done)
        home = simulation_poses().get("home").pulses
        self.assertEqual(arm.current["base"], home["base"])

    def test_brick_not_lifted_stops(self):
        s, arm = sorter(FixedSensor(config.expected_reading_mm("2x2")))
        s.start()
        with self.assertRaisesRegex(StopRequested, "still at the station"):
            s.sort_one()

    def test_missing_poses_refused(self):
        book = PoseBook(source="simulation")
        book.add(Pose("home", {"base": 1500, "shoulder": 1500, "elbow": 1500}))
        with self.assertRaisesRegex(ValueError, "Teach these poses"):
            Sorter(Arm(SimServoDriver()), FixedSensor(100), calibration(), book)
        self.assertEqual(len(book.missing(REQUIRED_POSES)), len(REQUIRED_POSES) - 1)


class TeachTests(unittest.TestCase):
    def test_teach_session(self):
        script = iter(["base + ", "enable base 1500", "enable shoulder 1500", "enable elbow 1500",
                       "base ++", "base ++", "shoulder -", "save home", "shoulder = 1300",
                       "base = 2000", "goto home", "save jaw_open jaw", "poses", "quit"])
        out = []
        arm = Arm(SimServoDriver(), sleep=lambda s: None)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "poses.json"
            book = run_teach(arm, PoseBook(source="simulation"), path, read=lambda p: next(script), say=out.append)
            self.assertEqual(book.get("home").pulses, {"base": 1600, "shoulder": 1490, "elbow": 1500})
            self.assertTrue(path.exists())
        text = "\n".join(out)
        self.assertIn("REFUSED: base is limp", text)
        self.assertIn("REFUSED: 2000 us is outside base limits", text)
        self.assertIn("Cannot save", text)
        self.assertTrue(all(v is None for v in arm.current.values()))

    def test_stop_command_releases(self):
        script = iter(["enable jaw 1500", "s"])
        arm = Arm(SimServoDriver(), sleep=lambda s: None)
        with tempfile.TemporaryDirectory() as d:
            run_teach(arm, PoseBook(), Path(d) / "p.json", read=lambda p: next(script), say=lambda s: None)
        self.assertTrue(arm.stop_requested)
        self.assertEqual(arm.driver.log[-1], (config.JOINTS[-1].channel, None))


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(list(args))
        return code, buf.getvalue()

    def test_sim_demo_passes(self):
        code, out = self.run_cli("sim")
        self.assertEqual(code, 0, out)
        self.assertIn("Hold-out result: PASS", out)

    def test_calibrate_score_play_sense_in_sim(self):
        with tempfile.TemporaryDirectory() as d:
            cal, raw = os.path.join(d, "c.json"), os.path.join(d, "r.csv")
            self.assertEqual(self.run_cli("calibrate", "--out", cal, "--raw", raw)[0], 0)
            self.assertEqual(self.run_cli("calibrate", "--from-csv", raw, "--out", cal)[0], 0)
            code, out = self.run_cli("score", "--calibration", cal, "--out", os.path.join(d, "h.csv"))
            self.assertEqual(code, 0, out)
            code, out = self.run_cli("play", "--calibration", cal, "--poses", os.path.join(d, "none.json"))
            self.assertEqual(out.count("DONE:"), 3, out)
            self.assertIn("STOPPED", out)
            log = os.path.join(d, "s.csv")
            code, out = self.run_cli("sense", "--count", "4", "--interval", "0", "--calibration", cal, "--log", log)
            self.assertEqual(len(Path(log).read_text().splitlines()), 5)

    def test_sense_never_imports_servo_code(self):
        probe = ("import sys; from joey.cli import main; "
                 "main(['sense','--count','2','--interval','0']); "
                 "print('SERVOS_LOADED' if 'joey.servos' in sys.modules else 'SERVOS_ABSENT')")
        out = subprocess.run([sys.executable, "-c", probe], cwd=CODE_DIR, capture_output=True, text=True)
        self.assertIn("SERVOS_ABSENT", out.stdout, out.stderr)

    def test_systemd_unit_is_sense_only(self):
        unit = (CODE_DIR / "systemd" / "joey-sense.service").read_text()
        exec_lines = [l for l in unit.splitlines() if l.startswith("ExecStart=")]
        self.assertEqual(len(exec_lines), 1)
        self.assertIn("-m joey sense", exec_lines[0])
        for word in ("teach", "play", "calibrate", "score"):
            self.assertNotIn(word, exec_lines[0])

    def test_hardware_libraries_not_needed_offline(self):
        out = subprocess.run([sys.executable, "-c", "import joey.cli, joey.servos, joey.sensors, joey.teach, "
                              "joey.playback; import sys; print('adafruit_pca9685' in sys.modules)"],
                             cwd=CODE_DIR, capture_output=True, text=True)
        self.assertEqual(out.stdout.strip(), "False", out.stderr)


if __name__ == "__main__":
    unittest.main()
