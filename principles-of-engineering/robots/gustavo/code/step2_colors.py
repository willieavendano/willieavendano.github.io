"""Step 2: teach the robot its two colours, then test them on new scenes.

    python step2_colors.py capture paper        photos with the paper filling the centre box
    python step2_colors.py capture dock         photos with the backboard filling the box
    python step2_colors.py capture background   photos of the arena with neither in view
    python step2_colors.py learn                measure the two colour models
    python step2_colors.py heldout              NEW photos, and you say what is in each
    python step2_colors.py score                test the models on the held-out photos

To practise the same commands with no robot:

    python step2_colors.py --data data_sim --colors calibration/colors_sim.json sim-data
    python step2_colors.py --data data_sim --colors calibration/colors_sim.json learn
    python step2_colors.py --data data_sim --colors calibration/colors_sim.json score

Only the camera is used. Nothing here can move the robot.
"""

import argparse
import hashlib
import time
from pathlib import Path

import cv2
import numpy as np

from scoopbot import calibration, sim, vision
from scoopbot.config import Settings

HERE = Path(__file__).resolve().parent
TRAIN_KINDS = ("paper", "dock", "background")
ZONE_KEYS = {"l": "left", "c": "centre", "r": "right", "n": None}


def images_in(folder):
    return sorted(Path(folder).glob("*.png"))


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def next_name(folder, prefix):
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{prefix}_{len(images_in(folder)):03d}_{int(time.time())}.png"


def save_preview(image, settings, path):
    """A bigger copy with the sampling box drawn, to check your aim."""
    h, w = image.shape[:2]
    bh, bw = int(h * settings.train_box_frac), int(w * settings.train_box_frac)
    top, left = (h - bh) // 2, (w - bw) // 2
    preview = image.copy()
    cv2.rectangle(preview, (left, top), (left + bw, top + bh), (0, 0, 255), 1)
    cv2.imwrite(str(path), cv2.resize(preview, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST))


def open_camera(settings):
    from scoopbot.hardware import open_hardware
    return open_hardware(settings, camera_only=True).camera


# ---- capture ---------------------------------------------------------------

def cmd_capture(args, settings):
    folder = args.data / "train" / args.kind
    camera = open_camera(settings)
    if args.kind == "background":
        print("Aim at the arena with NO paper and NO dock in view. Include the floor,")
        print("the walls, shoes, the table legs: everything the robot might see.")
    else:
        print(f"Hold the {args.kind} so it completely fills the red centre box.")
        print("Move it between shots: near, far, tilted, in shade, under the lights.")
    print("Enter = take a photo, q = finish. Open data/preview.png to check your aim.")
    try:
        while input("> ").strip().lower() != "q":
            image = camera.read()
            if image is None:
                print("  no picture from the camera, try again")
                continue
            path = next_name(folder, args.kind)
            cv2.imwrite(str(path), image)
            save_preview(image, settings, args.data / "preview.png")
            print(f"  saved {path.name}  ({len(images_in(folder))} so far)")
    finally:
        camera.close()


def cmd_heldout(args, settings):
    folder = args.data / "heldout"
    labels_path = folder / "labels.json"
    labels = calibration.load_json(labels_path) or {}
    camera = open_camera(settings)
    print("Set up a scene the robot might really see, from where the robot would sit.")
    print("Change something every time. Include scenes with no paper, and no dock.")
    print("For each photo answer where each target is: l, c, r, or n for not in view.")
    try:
        while input("Enter = take a photo, q = finish > ").strip().lower() != "q":
            image = camera.read()
            if image is None:
                print("  no picture from the camera, try again")
                continue
            answers = {}
            for name in calibration.TARGETS:
                key = ""
                while key not in ZONE_KEYS:
                    key = input(f"  {name}: l / c / r / n > ").strip().lower()
                answers[name] = ZONE_KEYS[key]
            path = next_name(folder, "scene")
            cv2.imwrite(str(path), image)
            save_preview(image, settings, args.data / "preview.png")
            labels[path.name] = answers
            calibration.save_json(labels_path, labels)
            print(f"  saved {path.name}  ({len(labels)} scenes so far)")
    finally:
        camera.close()


def cmd_sim_data(args, settings):
    """Write pretend photos in the same folders the real commands use."""
    if args.data.resolve() == (HERE / "data").resolve():
        raise SystemExit("Use --data data_sim for simulated photos. Keep real data separate.")
    args.data.mkdir(parents=True, exist_ok=True)
    (args.data / "SIMULATED").touch()
    rng = np.random.default_rng(args.seed)
    for kind in TRAIN_KINDS:
        folder = args.data / "train" / kind
        folder.mkdir(parents=True, exist_ok=True)
        for i in range(8):
            cv2.imwrite(str(folder / f"{kind}_{i:03d}.png"), sim.training_photo(kind, rng))
    folder = args.data / "heldout"
    folder.mkdir(parents=True, exist_ok=True)
    labels = {}
    for i in range(30):
        image, answers = sim.heldout_scene(rng)
        cv2.imwrite(str(folder / f"scene_{i:03d}.png"), image)
        labels[f"scene_{i:03d}.png"] = answers
    calibration.save_json(folder / "labels.json", labels)
    print(f"wrote pretend training photos and 30 held-out scenes under {args.data}")


# ---- learn -----------------------------------------------------------------

def cmd_learn(args, settings):
    background = [vision.to_hsv(cv2.imread(str(p))).reshape(-1, 3)
                  for p in images_in(args.data / "train" / "background")]
    if len(background) < 3:
        raise SystemExit("need at least 3 background photos: capture background")
    background = np.vstack(background)

    colors = {"simulated": (args.data / "SIMULATED").exists(), "models": {}, "leak": {}, "train_counts": {}, "learned_at": time.time()}
    for name in calibration.TARGETS:
        photos = images_in(args.data / "train" / name)
        if len(photos) < 5:
            raise SystemExit(f"need at least 5 {name} photos, found {len(photos)}: capture {name}")
        samples = np.vstack([vision.center_box(vision.to_hsv(cv2.imread(str(p))),
                                               settings.train_box_frac) for p in photos])
        model = vision.learn_color(name, samples)
        leak = vision.match_fraction(model, background)
        colors["models"][name] = model.to_dict()
        colors["leak"][name] = round(leak, 4)
        colors["train_counts"][name] = len(photos)
        print(f"{name}: hue {model.h_center:.0f} +/- {model.h_half:.0f}, "
              f"saturation >= {model.s_min:.0f}, value >= {model.v_min:.0f}")
        print(f"  matches {leak:.2%} of your background pixels", end="")
        print("  <-- too much: pick a colour the room does not contain" if leak > 0.01 else "")
        if model.h_half >= 20:
            print("  the hue range is wide: were all the photos really filling the box?")
        if model.s_min <= 60:
            print("  the colour is pale: brighter paper or more light will work better")

    paper, dock = (vision.ColorModel(**colors["models"][n]) for n in calibration.TARGETS)
    gap = float(vision.hue_distance(paper.h_center, dock.h_center)) - paper.h_half - dock.h_half
    print(f"hue gap between paper and dock: {gap:.0f}", end="")
    print("  <-- they overlap: change one of the colours" if gap <= 0 else "")
    calibration.save_json(args.colors, colors)
    print(f"saved {args.colors}  (not usable for a real run until it passes: score)")


# ---- score -----------------------------------------------------------------

def cmd_score(args, settings):
    colors = calibration.load_json(args.colors)
    if not colors:
        raise SystemExit("no colour file yet: run learn first")
    folder = args.data / "heldout"
    labels = calibration.load_json(folder / "labels.json") or {}
    if not labels:
        raise SystemExit("no held-out scenes yet: run heldout first")

    # Held-out means the learner never saw it. Refuse a copied training photo.
    trained_on = {file_hash(p) for kind in TRAIN_KINDS
                  for p in images_in(args.data / "train" / kind)}
    scenes = []
    for name, answers in sorted(labels.items()):
        path = folder / name
        if file_hash(path) in trained_on:
            raise SystemExit(f"{name} is a copy of a training photo: held-out scenes must be new")
        scenes.append((cv2.imread(str(path)), answers))

    models = calibration.models_from(colors)
    min_areas = {"paper": settings.min_paper_area_px, "dock": settings.min_dock_area_px}
    report = vision.score_scenes(scenes, models, min_areas, settings)
    print(f"{report['scene_count']} held-out scenes (need {settings.min_heldout_scenes})")
    for name in calibration.TARGETS:
        r = report[name]
        print(f"{name}: found {r['hits']} of {r['positives']}, "
              f"false alarms {r['false_alarms']} in {r['negatives']} empty scenes, "
              f"zone accuracy {r['zone_accuracy']:.2f}")
        for problem in r["problems"]:
            print(f"  FAIL: {problem}")
    report["scored_at"] = time.time()
    if (args.data / "SIMULATED").exists():
        colors["simulated"] = True
    else:
        report["scored_at"] = min(report["scored_at"], *( (folder / name).stat().st_mtime for name in labels ))
    colors["score"] = report
    calibration.save_json(args.colors, colors)
    print("PASSED" if report["passed"] else "FAILED: the robot will refuse to run on these colours")
    print(f"saved {args.colors}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--data", type=Path, default=HERE / "data")
    parser.add_argument("--colors", type=Path, default=calibration.COLORS_FILE)
    commands = parser.add_subparsers(dest="command", required=True)
    capture = commands.add_parser("capture")
    capture.add_argument("kind", choices=TRAIN_KINDS)
    commands.add_parser("heldout")
    commands.add_parser("learn")
    commands.add_parser("score")
    sim_data = commands.add_parser("sim-data")
    sim_data.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    run = {"capture": cmd_capture, "heldout": cmd_heldout, "learn": cmd_learn,
           "score": cmd_score, "sim-data": cmd_sim_data}[args.command]
    run(args, Settings())


if __name__ == "__main__":
    main()
