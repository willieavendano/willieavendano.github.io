"""Step 1: run the whole lab in the simulator. Works on any laptop.

    python step1_sim.py                    a normal cycle
    python step1_sim.py --fault kill       press the kill switch at 5 s
    python step1_sim.py --fault camera     the camera freezes at 5 s
    python step1_sim.py --fault range      the distance sensor fails at 5 s
    python step1_sim.py --fault obstacle   a box sits between robot and paper
    python step1_sim.py --fault nopaper    there is no paper to find
    python step1_sim.py --save-frames out  also save what the camera saw

Nothing here touches GPIO, I2C or a camera.
"""

import argparse
from pathlib import Path

import cv2
import numpy as np

from scoopbot import sim, vision
from scoopbot.body import Body
from scoopbot.config import Settings
from scoopbot.cycle import run_cycle


def learn_sim_colors(settings, seed=1, photos=8):
    """Learn both colours from pretend training photos."""
    rng = np.random.default_rng(seed)
    models = {}
    for name in ("paper", "dock"):
        samples = [vision.center_box(vision.to_hsv(sim.training_photo(name, rng)),
                                     settings.train_box_frac) for _ in range(photos)]
        models[name] = vision.learn_color(name, np.vstack(samples))
    return models


def score_sim_colors(models, settings, seed=99, scenes=40):
    """Score them on pretend scenes the learner never saw."""
    rng = np.random.default_rng(seed)
    held_out = [sim.heldout_scene(rng) for _ in range(scenes)]
    min_areas = {"paper": settings.min_paper_area_px, "dock": settings.min_dock_area_px}
    return vision.score_scenes(held_out, models, min_areas, settings)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--fault", choices=["kill", "camera", "range", "obstacle", "nopaper"])
    parser.add_argument("--save-frames", metavar="FOLDER")
    args = parser.parse_args()
    settings = Settings()

    models = learn_sim_colors(settings)
    report = score_sim_colors(models, settings)
    for name in ("paper", "dock"):
        r = report[name]
        print(f"{name:5s} model {models[name].to_dict()}")
        print(f"      held-out: recall {r['recall']:.2f}, false alarms {r['false_alarms']}, "
              f"zone accuracy {r['zone_accuracy']:.2f}")
    if not report["passed"]:
        raise SystemExit("colours failed the held-out score, so the cycle will not run")

    options = {}
    if args.fault == "obstacle":
        options["obstacle"] = (0.72, 0.80, 0.06)
    if args.fault == "nopaper":
        options["paper"] = None
    world, hw = sim.make_sim(**options)
    if args.fault == "kill":
        world.kill_at = 5.0
    if args.fault == "camera":
        world.camera_freeze_at = 5.0
    if args.fault == "range":
        world.range_fault_at = 5.0

    if args.save_frames:
        folder = Path(args.save_frames)
        folder.mkdir(parents=True, exist_ok=True)
        read, count = hw.camera.read, [0]

        def read_and_save():
            image = read()
            if image is not None:
                cv2.imwrite(str(folder / f"frame_{count[0]:04d}.png"), image)
                count[0] += 1
            return image
        hw.camera.read = read_and_save

    body = Body(hw, settings, sim.SIM_CAL)
    body.arm(lambda: True)          # in the simulator, arming needs no person
    outcome = run_cycle(body, models)

    print()
    print(f"result            {outcome.reason}")
    print(f"paper in tray     {world.paper_in_tray}")
    print(f"hit anything      {world.collided}")
    print(f"closest approach  {world.min_front_gap_m * 100:.0f} cm")
    print(f"servo moved while wheels turned   {world.servo_moved_while_driving}")
    print(f"longest single wheel pulse        {world.max_wheel_run_s:.2f} s")


if __name__ == "__main__":
    main()
