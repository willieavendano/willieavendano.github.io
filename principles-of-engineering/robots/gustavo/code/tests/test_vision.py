"""Colour learning, detection and held-out scoring."""

from dataclasses import replace

import cv2
import numpy as np
import pytest

from scoopbot import sim, vision
from scoopbot.config import Settings
from step1_sim import learn_sim_colors, score_sim_colors

S = Settings()


def solid(bgr, size=(120, 160)):
    return np.full((*size, 3), bgr, np.uint8)


def test_hue_distance_wraps_around():
    assert vision.hue_distance(2, 178) == pytest.approx(4)
    assert vision.hue_distance(90, 100) == pytest.approx(10)


def test_learning_red_handles_the_hue_wrap():
    # Red sits at both ends of the hue scale: about half near 177, half near 3.
    rng = np.random.default_rng(0)
    hue = np.concatenate([rng.uniform(175, 179, 500), rng.uniform(0, 5, 500)])
    px = np.column_stack([hue, np.full(1000, 220), np.full(1000, 220)])
    model = vision.learn_color("red", px)
    assert vision.hue_distance(model.h_center, 0) < 3     # not 90, which is green
    assert vision.match_fraction(model, px) > 0.95


def test_learning_needs_enough_pixels():
    with pytest.raises(ValueError):
        vision.learn_color("paper", np.zeros((10, 3)))


def test_detect_reports_position_and_size():
    models = learn_sim_colors(S)
    frame = solid(sim.FLOOR_BGR)
    cv2.circle(frame, (130, 100), 8, sim.PAPER_BGR, -1)
    det = vision.detect(frame, models["paper"], S.min_paper_area_px)
    assert det.found
    assert det.cx == pytest.approx(130, abs=1) and det.cy == pytest.approx(100, abs=1)
    assert det.x_err > 0.5 and vision.zone_of(det.x_err) == "right"
    assert det.bottom_frac == pytest.approx(108 / 119, abs=0.02)


def test_detect_ignores_specks_and_other_colours():
    models = learn_sim_colors(S)
    frame = solid(sim.FLOOR_BGR)
    cv2.circle(frame, (40, 60), 1, sim.PAPER_BGR, -1)       # too small to trust
    cv2.circle(frame, (100, 60), 15, sim.RED_BGR, -1)       # wrong colour
    assert not vision.detect(frame, models["paper"], S.min_paper_area_px).found
    assert not vision.detect(frame, models["dock"], S.min_dock_area_px).found


def test_learned_colours_pass_on_held_out_scenes():
    models = learn_sim_colors(S, seed=1)
    report = score_sim_colors(models, S, seed=99)     # scenes the learner never saw
    assert report["passed"]
    for name in ("paper", "dock"):
        assert report[name]["recall"] >= 0.9 and report[name]["false_alarms"] == 0


def test_a_wrong_colour_model_fails_the_score():
    models = learn_sim_colors(S)
    models["paper"] = replace(models["paper"], h_center=150.0)   # looks for purple
    report = score_sim_colors(models, S)
    assert not report["passed"] and not report["paper"]["passed"]


def test_a_model_that_matches_the_floor_fails_on_false_alarms():
    floor_hsv = vision.to_hsv(solid(sim.FLOOR_BGR)).reshape(-1, 3)[0]
    greedy = vision.ColorModel("paper", float(floor_hsv[0]), 30.0, 0.0, 0.0)
    models = dict(learn_sim_colors(S), paper=greedy)
    report = score_sim_colors(models, S)
    assert report["paper"]["false_alarms"] > 0 and not report["passed"]


def test_too_few_scenes_cannot_pass():
    models = learn_sim_colors(S)
    assert not score_sim_colors(models, S, scenes=6)["passed"]
