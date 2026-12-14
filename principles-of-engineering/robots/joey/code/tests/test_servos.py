import json
import tempfile
import unittest
from pathlib import Path

from joey import config
from joey.cli import simulation_poses
from joey.servos import (SOURCE_HARDWARE, Arm, LimitError, NotEnabledError, Pose, PoseBook,
                         SimServoDriver, StopRequested, pulse_to_duty)


def new_arm():
    return Arm(SimServoDriver(), sleep=lambda s: None)


class DriverTests(unittest.TestCase):
    def test_pulse_to_duty_at_50hz(self):
        self.assertEqual(pulse_to_duty(1500), round(1500 / 20000 * 65535))
        self.assertEqual(pulse_to_duty(0), 0)

    def test_no_pulses_on_start(self):
        arm = new_arm()
        self.assertEqual(arm.driver.log, [])
        self.assertTrue(all(v is None for v in arm.current.values()))

    def test_channel_map(self):
        self.assertEqual({j.name: j.channel for j in config.JOINTS},
                         {"base": 0, "shoulder": 1, "elbow": 2, "jaw": 3})
        self.assertEqual(config.joint_by_name("jaw").servo, "MG90S")
        self.assertEqual(config.check_joint_table(), [])

    def test_bad_joint_table_refused(self):
        bad = (config.Joint("base", 0, "MG996R", 500, 2500, 300),)
        self.assertTrue(config.check_joint_table(bad))
        with self.assertRaises(ValueError):
            Arm(SimServoDriver(), joints=bad)


class ArmTests(unittest.TestCase):
    def test_limp_joint_cannot_move(self):
        arm = new_arm()
        with self.assertRaises(NotEnabledError):
            arm.jog("base", 10)
        with self.assertRaises(NotEnabledError):
            arm.move_to(Pose("p", {"base": 1500}))

    def test_enable_outside_limits_refused(self):
        arm = new_arm()
        with self.assertRaises(LimitError):
            arm.enable("shoulder", 2000)
        self.assertEqual(arm.driver.log, [])

    def test_jog_stops_at_limit(self):
        arm = new_arm()
        j = config.joint_by_name("elbow")
        arm.enable("elbow", j.max_us - 20)
        value, hit = arm.jog("elbow", 50)
        self.assertEqual(value, j.max_us)
        self.assertTrue(hit)
        with self.assertRaises(LimitError):
            arm.jog("elbow", 51)

    def test_move_is_interpolated_at_speed_limit(self):
        arm = new_arm()
        arm.enable("base", 1300)
        arm.driver.log.clear()
        arm.move_to(Pose("p", {"base": 1700}))
        pulses = [p for ch, p in arm.driver.log if ch == 0]
        speed = config.joint_by_name("base").speed_us_per_s
        self.assertEqual(pulses[-1], 1700)
        self.assertGreaterEqual(len(pulses), 400 / speed / config.MOTION_STEP_S)
        steps = [b - a for a, b in zip([1300] + pulses, pulses)]
        self.assertLessEqual(max(steps), speed * config.MOTION_STEP_S + 1)

    def test_pose_outside_limits_refused(self):
        arm = new_arm()
        arm.enable("base", 1500)
        with self.assertRaises(LimitError):
            arm.move_to(Pose("p", {"base": 2300}))

    def test_stop_releases_everything_and_blocks_moves(self):
        arm = new_arm()
        arm.enable("base", 1500)
        arm.stop()
        self.assertEqual(arm.driver.log[-4:], [(j.channel, None) for j in config.JOINTS])
        self.assertFalse(arm.enabled("base"))
        arm.enable("base", 1500)
        with self.assertRaises(StopRequested):
            arm.move_to(Pose("p", {"base": 1600}))


class PoseFileTests(unittest.TestCase):
    def test_roundtrip_and_source_guard(self):
        with tempfile.TemporaryDirectory() as d:
            sim_path = simulation_poses().save(Path(d) / "sim.json")
            with self.assertRaisesRegex(ValueError, "only plays poses taught"):
                PoseBook.load(sim_path, for_hardware=True)
            book = PoseBook(source=SOURCE_HARDWARE)
            book.add(Pose("home", {"base": 1500, "shoulder": 1500, "elbow": 1500}))
            p = book.save(Path(d) / "hw.json")
            self.assertEqual(PoseBook.load(p, for_hardware=True).get("home").pulses["base"], 1500)

    def test_pose_file_outside_current_limits_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "p.json"
            p.write_text(json.dumps({"format": "joey-poses-1", "source": SOURCE_HARDWARE,
                                     "poses": {"home": {"base": 2200}}}))
            with self.assertRaises(LimitError):
                PoseBook.load(p, for_hardware=True)


if __name__ == "__main__":
    unittest.main()
