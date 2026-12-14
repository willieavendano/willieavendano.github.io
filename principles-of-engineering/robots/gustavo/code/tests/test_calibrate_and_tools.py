"""The guided calibration and the step-2 colour commands, with no robot."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from scoopbot import calibration, sim
from scoopbot.body import Body, NotReady
from scoopbot.calibrate import CalibrationFailed, calibrate
from scoopbot.config import Settings
from scoopbot.cycle import run_cycle
from step1_sim import learn_sim_colors

S = Settings()
MODELS = learn_sim_colors(S)
CODE = Path(__file__).resolve().parent.parent
POSE_ANGLES = {"keeper_open": 110, "keeper_closed": 30, "scoop_down": 20,
               "scoop_carry": 70, "scoop_drop": 10}


class Student:
    """Answers the calibration questions the way a careful student would,
    and moves the pretend robot when the instructions say to."""

    def __init__(self, world, hw, arm_word="ARM"):
        self.world, self.hw, self.arm_word = world, hw, arm_word
        self.pose_turn = {}
        self.spin_start = None
        self.questions = []

    def __call__(self, question):
        self.questions.append(question)
        w = self.world
        if "to STOP" in question:
            self.hw.kill.pressed = True
        elif "back to RUN" in question:
            self.hw.kill.pressed = False
        elif "Type ARM" in question:
            self.spin_start = w.heading
            return self.arm_word
        elif "> " in question and "[" in question:          # a servo pose prompt
            name = question.split()[0]
            self.pose_turn[name] = self.pose_turn.get(name, 0) + 1
            return str(POSE_ANGLES[name]) if self.pose_turn[name] == 1 else "ok"
        elif "view ahead is clear" in question:
            w.x, w.y, w.heading = 0.75, 0.30, 90.0           # facing the far wall
        elif "wheel spin FORWARD" in question:
            return "y"
        elif "How many degrees" in question:
            return str(abs(w.heading - self.spin_start))
        elif "in place" in question:
            w.x, w.y, w.heading = 0.75, 0.26, -90.0          # at the drop position
        return ""


def run_calibration(**student_options):
    world, hw = sim.make_sim(start=(0.75, 0.75, 90.0))
    body = Body(hw, S, log=lambda message: None)
    student = Student(world, hw, **student_options)
    return world, body, student, calibrate(body, MODELS, ask=student, say=lambda m: None)


def test_calibration_produces_a_complete_file():
    world, body, student, cal = run_calibration()
    assert calibration.robot_cal_problems(cal, S) == []
    assert cal["servo"] == POSE_ANGLES
    assert 150 <= cal["dock"]["stop_mm"] <= 170              # 16 cm in the pretend arena
    assert 1.5 <= cal["motors"]["seconds_per_full_turn"] <= 2.6
    assert not body.armed                                    # it never leaves you armed
    assert sum("Type ARM" in q for q in student.questions) == 2
    assert not world.servo_moved_while_driving


def test_a_cycle_runs_on_the_calibration_it_produced():
    _, _, _, cal = run_calibration()
    world, hw = sim.make_sim()
    body = Body(hw, S, cal, log=lambda message: None)
    body.arm(lambda: True)
    assert run_cycle(body, MODELS).ok and world.paper_in_tray


def test_calibration_moves_nothing_unless_you_type_arm():
    world, hw = sim.make_sim(start=(0.75, 0.75, 90.0))
    body = Body(hw, S, log=lambda message: None)
    with pytest.raises(NotReady):
        calibrate(body, MODELS, ask=Student(world, hw, arm_word="arm"), say=lambda m: None)
    assert (world.x, world.y, world.scoop, world.keeper) == (0.75, 0.75, 70.0, 110.0)


def test_calibration_fails_if_the_kill_switch_is_not_wired():
    world, hw = sim.make_sim()
    body = Body(hw, S, log=lambda message: None)
    with pytest.raises(CalibrationFailed, match="still reads RUN"):
        calibrate(body, MODELS, ask=lambda question: "", say=lambda m: None)


class MiswiredMotors:
    """A robot built with the motor plugs swapped and one motor backwards."""

    def __init__(self, world):
        self.world = world
        self.last_run = (0.0, 0.0)       # what the real wheels last did

    def set(self, wire_left, wire_right):
        self.world.left, self.world.right = -float(wire_right), float(wire_left)
        if wire_left or wire_right:
            self.last_run = (self.world.left, self.world.right)

    def stop(self):
        self.world.left = self.world.right = 0.0


def test_wheel_check_finds_swapped_and_reversed_motors():
    world, hw = sim.make_sim(start=(0.75, 0.75, 90.0))
    hw.motors = MiswiredMotors(world)
    body = Body(hw, S, log=lambda message: None)
    student = Student(world, hw)

    def honest_wheel_answer(question):
        if "wheel spin FORWARD" not in question:
            return student(question)
        left, right = hw.motors.last_run
        mine, other = (left, right) if "LEFT" in question else (right, left)
        return "o" if other else ("y" if mine > 0 else "b")

    cal = calibrate(body, MODELS, ask=honest_wheel_answer, say=lambda m: None)
    assert cal["motors"]["swap_sides"] and cal["motors"]["left_invert"]
    assert not cal["motors"]["right_invert"]

    # The proof: the same badly wired robot now completes a cycle.
    world, hw = sim.make_sim()
    hw.motors = MiswiredMotors(world)
    body = Body(hw, S, cal, log=lambda message: None)
    body.arm(lambda: True)
    assert run_cycle(body, MODELS).ok and world.paper_in_tray and not world.collided


# ---- step2_colors.py commands on pretend photos ----------------------------

def step2(tmp_path, *command):
    return subprocess.run(
        [sys.executable, str(CODE / "step2_colors.py"), "--data", str(tmp_path / "data"),
         "--colors", str(tmp_path / "colors.json"), *command],
        capture_output=True, text=True, cwd=CODE)


def test_learn_then_score_from_photo_folders(tmp_path):
    assert step2(tmp_path, "sim-data").returncode == 0
    learned = step2(tmp_path, "learn")
    assert learned.returncode == 0, learned.stderr
    colors = calibration.load_json(tmp_path / "colors.json")
    assert any("never scored" in p for p in calibration.color_problems(colors, S))

    scored = step2(tmp_path, "score")
    assert scored.returncode == 0 and "PASSED" in scored.stdout, scored.stdout + scored.stderr
    colors = calibration.load_json(tmp_path / "colors.json")
    assert calibration.color_problems(colors, S) == ["simulated photos cannot arm the real robot"]


def test_score_refuses_a_training_photo_passed_off_as_held_out(tmp_path):
    step2(tmp_path, "sim-data")
    step2(tmp_path, "learn")
    data = tmp_path / "data"
    shutil.copy(data / "train" / "paper" / "paper_000.png", data / "heldout" / "scene_000.png")
    cheated = step2(tmp_path, "score")
    assert cheated.returncode != 0 and "copy of a training photo" in cheated.stderr
    assert "score" not in calibration.load_json(tmp_path / "colors.json")
