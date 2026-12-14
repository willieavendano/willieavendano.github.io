"""The whole cycle, and every way it is meant to stop, in the simulator."""

from dataclasses import replace

import pytest

from scoopbot import sim
from scoopbot.body import Body, NotReady
from scoopbot.config import Settings
from scoopbot.cycle import run_cycle
from step1_sim import learn_sim_colors

S = Settings()
MODELS = learn_sim_colors(S)
ORDER = ["SEARCH", "CAPTURE", "CARRY", "FIND_DOCK", "DOCK_APPROACH", "DROP", "DONE"]


def run(settings=S, cal=sim.SIM_CAL, setup=None, **world_options):
    world, hw = sim.make_sim(**world_options)
    if setup:
        setup(world)
    body = Body(hw, settings, cal, log=lambda message: None)
    body.arm(lambda: True)
    return world, body, run_cycle(body, MODELS)


def assert_stopped_safely(world, body):
    assert world.left == 0 and world.right == 0
    assert not body.armed
    assert not world.collided
    assert not world.servo_moved_while_driving


@pytest.mark.parametrize("paper", [(1.00, 0.95), (0.60, 1.15), (1.05, 0.55), (0.45, 0.45)])
def test_cycle_puts_the_paper_in_the_tray(paper):
    world, body, outcome = run(paper=paper)
    assert outcome.ok and outcome.reason == "DONE", outcome
    assert world.paper_in_tray
    assert_stopped_safely(world, body)
    seen = [state for _, state in outcome.history]
    assert [state for state in seen if state in ORDER][:1] == ["SEARCH"]
    positions = [seen.index(state) for state in ORDER]
    assert positions == sorted(positions)          # the states happened in order


def test_wheels_only_ever_move_in_short_pulses():
    world, _, _ = run()
    assert world.max_wheel_run_s <= S.max_pulse_s + 0.01


def test_no_paper_gives_a_bounded_search_then_stops():
    world, body, outcome = run(paper=None)
    assert outcome.reason == "PAPER_NOT_FOUND"
    turn_limit = S.search_budget_turns * sim.SIM_CAL["motors"]["seconds_per_full_turn"]
    assert body.wheel_on_s <= turn_limit + S.search_pulse_s + 0.05
    assert_stopped_safely(world, body)


def test_box_in_the_way_stops_the_robot_short_of_it():
    world, body, outcome = run(obstacle=(0.72, 0.80, 0.06))
    assert outcome.reason == "OBSTACLE"
    assert world.min_front_gap_m >= 0.08           # stopped well clear of the box
    assert world.paper_state == "floor"
    assert_stopped_safely(world, body)


def test_kill_switch_stops_the_wheels_within_one_slice_and_latches():
    world, body, outcome = run(setup=lambda w: setattr(w, "kill_at", 5.0))
    assert outcome.reason == "KILL"
    assert outcome.elapsed_s <= 5.0 + S.slice_s + S.settle_s + 0.1
    assert_stopped_safely(world, body)
    # Latched: releasing the switch does not bring the motors back.
    world.kill_at = None
    assert body.fault == "KILL"
    with pytest.raises(NotReady):
        body.arm(lambda: True)
    body.motors.set(0.5, 0.5)
    assert world.left == 0 and world.right == 0


def test_frozen_camera_stops_the_robot():
    world, body, outcome = run(setup=lambda w: setattr(w, "camera_freeze_at", 5.0))
    assert outcome.reason == "CAMERA_FROZEN"
    assert_stopped_safely(world, body)


def test_dead_camera_stops_the_robot():
    world, body, outcome = run(setup=lambda w: setattr(w, "camera_dead_at", 5.0))
    assert outcome.reason == "CAMERA_FAULT"
    assert_stopped_safely(world, body)


def test_range_sensor_error_stops_the_robot():
    world, body, outcome = run(setup=lambda w: setattr(w, "range_fault_at", 5.0))
    assert outcome.reason == "RANGE_FAULT"
    assert_stopped_safely(world, body)


def test_cycle_clock_limit():
    world, body, outcome = run(settings=replace(S, cycle_timeout_s=4.0))
    assert outcome.reason == "TIMEOUT"
    assert outcome.elapsed_s < 4.0 + 1.0
    assert_stopped_safely(world, body)


def test_approach_budget_limits_wheel_time():
    world, body, outcome = run(settings=replace(S, approach_budget_s=0.5))
    assert outcome.reason == "APPROACH_BUDGET"
    assert_stopped_safely(world, body)


def test_one_cycle_per_arming():
    world, body, outcome = run()
    assert outcome.ok
    with pytest.raises(NotReady):
        run_cycle(body, MODELS)                    # needs a person to arm again
