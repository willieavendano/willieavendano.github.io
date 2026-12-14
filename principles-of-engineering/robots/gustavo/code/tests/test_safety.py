"""The safety rules in body.py, one test per rule."""

import copy

import pytest

from scoopbot import calibration, sim
from scoopbot.body import Body, NotReady, SafetyFault, WatchedMotors
from scoopbot.config import KEEPER_CHANNEL, SCOOP_CHANNEL, Settings

S = Settings()


def make(cal=sim.SIM_CAL, **world_options):
    world, hw = sim.make_sim(**world_options)
    return world, hw, Body(hw, S, cal, log=lambda message: None)


def moved(world):
    return (world.x, world.y, world.heading) != (0.35, 0.80, 90.0)


# ---- Rule 1: nothing moves until armed -------------------------------------

def test_nothing_moves_before_arming():
    world, _, body = make()
    with pytest.raises(NotReady):
        body.drive_pulse(0.4, 0.4, 0.2)
    with pytest.raises(NotReady):
        body.move_servo(SCOOP_CHANNEL, 20)
    with pytest.raises(NotReady):
        body.pose("scoop_down")
    assert not moved(world) and world.scoop == 70.0


def test_arming_needs_the_person_to_say_yes():
    _, _, body = make()
    with pytest.raises(NotReady):
        body.arm(lambda: False)
    with pytest.raises(NotReady):
        body.arm(lambda: "yes")        # only True counts
    assert not body.armed


def test_cannot_arm_without_calibration():
    _, _, body = make(cal=None)
    with pytest.raises(NotReady, match="calibration"):
        body.arm(lambda: True)


def test_cannot_arm_with_an_incomplete_calibration():
    cal = copy.deepcopy(sim.SIM_CAL)
    cal["checks"]["kill_switch_tested"] = False
    _, _, body = make(cal=cal)
    with pytest.raises(NotReady, match="kill_switch_tested"):
        body.arm(lambda: True)


def test_cannot_arm_with_the_kill_switch_at_stop():
    _, hw, body = make()
    hw.kill.pressed = True
    with pytest.raises(NotReady, match="kill switch"):
        body.arm(lambda: True)


def test_cannot_arm_with_a_dead_camera_or_range_sensor():
    world, _, body = make()
    world.camera_dead_at = 0.0
    world.range_fault_at = 0.0
    problems = body.preflight()
    assert any("camera" in p for p in problems)
    assert any("distance sensor" in p for p in problems)


def test_even_an_armed_robot_will_not_drive_uncalibrated():
    world, _, body = make(cal=None)
    body.arm(lambda: True, need_cal=False)     # what the calibration script does
    with pytest.raises(NotReady):
        body.drive_pulse(0.4, 0.4, 0.2)
    assert not moved(world)


# ---- Rule 2: faults latch --------------------------------------------------

def test_kill_during_a_pulse_cuts_it_short():
    world, _, body = make()
    body.arm(lambda: True)
    world.kill_at = 0.1
    with pytest.raises(SafetyFault, match="KILL"):
        body.drive_pulse(0.4, -0.4, 1.0)
    assert world.t <= 0.1 + S.slice_s + 0.01
    assert world.left == 0 and world.right == 0 and body.motors.latched


def test_guard_poll_trips_on_kill_even_if_the_main_loop_is_stuck():
    world, hw, body = make()
    body.arm(lambda: True)
    body.motors.set(0.4, 0.4)          # pretend the main loop hung right here
    hw.kill.pressed = True
    body.guard_poll()                  # the background thread's job
    assert body.fault == "KILL" and world.left == 0 and world.right == 0


# ---- Rule 3: forward motion respects the distance sensor -------------------

def test_forward_pulse_refuses_when_something_is_close():
    world, _, body = make(start=(0.35, 1.5 - 0.08 - 0.10, 90.0))   # wall 10 cm ahead
    body.arm(lambda: True)
    assert body.creep(0.3, frame_t=None) == "blocked"
    assert not moved_from(world, 0.35, 1.32)


def moved_from(world, x, y):
    return abs(world.x - x) > 1e-6 or abs(world.y - y) > 1e-6


def test_forward_pulse_stops_before_a_wall():
    world, _, body = make(start=(0.35, 1.0, 90.0))
    body.arm(lambda: True)
    results = [body.creep(1.0, frame_t=None) for _ in range(6)]
    assert "blocked" in results
    assert world.min_front_gap_m * 1000 >= S.obstacle_stop_mm - 15   # one slice of travel
    assert not world.collided


def test_reverse_pulses_are_kept_short():
    world, _, body = make()
    body.arm(lambda: True)
    body.drive_pulse(-0.4, -0.4, 5.0)
    assert world.max_wheel_run_s <= S.max_reverse_s + 0.01


# ---- Rule 4: never act on an old picture -----------------------------------

def test_stale_picture_is_refused():
    world, _, body = make()
    body.arm(lambda: True)
    frame = body.look()
    body.clock.sleep(S.max_frame_age_s + 0.1)      # "thinking" for too long
    with pytest.raises(SafetyFault, match="STALE_FRAME"):
        body.creep(0.2, frame.t)
    assert world.left == 0 and world.right == 0 and body.fault == "STALE_FRAME"


def test_fresh_picture_is_accepted():
    world, _, body = make()
    body.arm(lambda: True)
    assert body.turn(1, 0.1, body.look().t) == "ok"
    assert world.heading < 90.0                    # +1 is a right turn


# ---- Rule 5: servos and wheels never move together -------------------------

def test_servo_move_stops_the_wheels_first():
    world, _, body = make()
    body.arm(lambda: True)
    body.motors.set(0.4, 0.4)                      # wheels left running by mistake
    body.move_servo(KEEPER_CHANNEL, 30)
    assert not world.servo_moved_while_driving
    assert world.left == 0 and world.right == 0 and world.keeper == pytest.approx(30)


def test_wheel_command_during_a_servo_move_is_a_fault():
    world, _, body = make()
    body.arm(lambda: True)
    body._servo_moving = True
    with pytest.raises(SafetyFault, match="WHEELS_DURING_SERVO"):
        body.drive_pulse(0.4, 0.4, 0.2)
    assert world.left == 0 and world.right == 0


def test_servo_walks_in_small_steps():
    world, hw, body = make()
    body.arm(lambda: True)
    body.move_servo(SCOOP_CHANNEL, 70)
    angles = []
    real_set = hw.servos.set_angle
    hw.servos.set_angle = lambda ch, a: (angles.append(a), real_set(ch, a))
    body.move_servo(SCOOP_CHANNEL, 20)
    steps = [abs(b - a) for a, b in zip([70] + angles, angles)]
    assert max(steps) <= S.servo_step_deg + 1e-6 and angles[-1] == pytest.approx(20)


# ---- Rule 6: the watchdog --------------------------------------------------

class FakeClock:
    t = 0.0

    def now(self):
        return self.t


class FakeMotors:
    value = (0, 0)

    def set(self, left, right):
        self.value = (left, right)

    def stop(self):
        self.value = (0, 0)


def test_watchdog_cuts_motors_that_are_not_refreshed():
    clock, motors = FakeClock(), FakeMotors()
    watched = WatchedMotors(motors, clock, timeout_s=0.3)
    watched.set(0.5, 0.5)
    clock.t = 0.2
    assert not watched.poll() and motors.value == (0.5, 0.5)
    watched.set(0.5, 0.5)              # refreshed in time
    clock.t = 0.45
    assert not watched.poll()
    clock.t = 0.6                      # the program has gone quiet
    assert watched.poll() and motors.value == (0, 0)


def test_watchdog_trip_latches_a_fault():
    world, _, body = make()
    body.arm(lambda: True)
    body.motors.set(0.4, 0.4)
    world.t += 1.0                     # time passes with no refresh
    body.guard_poll()
    assert body.fault == "WATCHDOG" and world.left == 0 and world.right == 0


# ---- Calibration files -----------------------------------------------------

def test_sim_calibration_is_complete():
    assert calibration.robot_cal_problems(sim.SIM_CAL, S) == []


def test_dock_stop_must_sit_outside_the_obstacle_limit():
    cal = copy.deepcopy(sim.SIM_CAL)
    cal["dock"]["stop_mm"] = S.obstacle_stop_mm       # the guard would stop us first
    assert any("stop_mm" in p for p in calibration.robot_cal_problems(cal, S))


def test_colours_must_be_scored_passed_and_recent():
    model = {"name": "x", "h_center": 1, "h_half": 6, "s_min": 50, "v_min": 50}
    colors = {"models": {"paper": model, "dock": model}}
    assert calibration.color_problems(None, S)
    assert any("never scored" in p for p in calibration.color_problems(colors, S))
    colors["score"] = {"passed": False, "scored_at": 1000.0}
    assert any("failed" in p for p in calibration.color_problems(colors, S, now=1000.0))
    colors["score"]["passed"] = True
    assert calibration.color_problems(colors, S, now=1000.0) == []
    too_old = 1000.0 + (S.max_color_age_h + 1) * 3600
    assert any("old" in p for p in calibration.color_problems(colors, S, now=too_old))


@pytest.mark.parametrize("bad", [8190, 8191, 0, float("nan")])
def test_physical_no_return_is_not_clear(bad):
    from types import SimpleNamespace
    from scoopbot.hardware import Vl53l0xRange
    device = Vl53l0xRange.__new__(Vl53l0xRange)
    device.sensor = SimpleNamespace(range=bad)
    with pytest.raises(RuntimeError):
        device.read_mm()
