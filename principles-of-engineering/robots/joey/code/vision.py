"""Optional camera lab. Reads pixels and writes evidence. No GPIO or arm commands."""

import argparse
import csv
from datetime import datetime
import json
from pathlib import Path
import random
from statistics import median

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent / "data" / "vision"
SIZES = ("2x2", "2x4", "2x6")
CONTROLS = ("empty", "two separate bricks", "brick cut by image edge")


def measure(frame):
    """Measure one saturated rectangle on a white mat. Angles run clockwise."""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, (0, 85, 55), (179, 255, 255))
    kernel = np.ones((3, 3), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    objects = [c for c in contours if cv2.contourArea(c) >= 150]
    if len(objects) != 1:
        return None, "expected one colored object", mask
    c = objects[0]
    x, y, w, h = cv2.boundingRect(c)
    height, width = mask.shape
    if min(x, y, width - x - w, height - y - h) < 3:
        return None, "clipped at edge", mask
    (cx, cy), (a, b), angle = cv2.minAreaRect(c)
    short, long = sorted((a, b))
    if short < 20 or cv2.contourArea(c) < 0.78 * short * long:
        return None, "too small or irregular", mask
    angle = (angle + (90 if b > a else 0)) % 180
    return (
        dict(
            x=round(cx),
            y=round(cy),
            width=round(short, 1),
            ratio=round(long / short, 3),
            angle=round(angle, 1),
        ),
        "",
        mask,
    )


def fit(samples):
    """Learn typical widths and aspect ratios from five placements per size."""
    model = {}
    for expected, label in enumerate(SIZES, 1):
        group = samples[label]
        if len(group) < 5:
            raise ValueError("Need five examples of " + label)
        ratio = median(m["ratio"] for m in group)
        width = median(m["width"] for m in group)
        if abs(ratio - expected) > 0.25 or any(
            abs(m["ratio"] - ratio) > 0.30 or abs(m["width"] / width - 1) > 0.20
            for m in group
        ):
            raise ValueError("Check labels, camera position and masks for " + label)
        model[label] = dict(ratio=ratio, width=width)
    return model


def predict(m, model):
    matches = [
        k
        for k, ref in model.items()
        if abs(m["ratio"] - ref["ratio"]) <= 0.30
        and abs(m["width"] / ref["width"] - 1) <= 0.20
    ]
    return matches[0] if len(matches) == 1 else "reject"


def annotate(frame, m, label):
    image = frame.copy()
    if m:
        pt = (m["x"], m["y"])
        cv2.drawMarker(image, pt, (0, 0, 0), cv2.MARKER_CROSS, 18, 2)
        if label in ("2x4", "2x6"):
            theta = np.radians(m["angle"])
            delta = (
                np.array([np.cos(theta), np.sin(theta)])
                * m["width"]
                * m["ratio"]
                * 0.45
            )
            cv2.line(
                image,
                tuple(np.int32(pt - delta)),
                tuple(np.int32(pt + delta)),
                (0, 0, 0),
                2,
            )
    cv2.rectangle(image, (0, 0), (image.shape[1], 33), (64, 41, 18), -1)
    cv2.putText(
        image, label, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.68, (255, 255, 255), 2
    )
    return image


def synthetic(size, angle):
    """Practice scene with a known footprint. This never replaces real training."""
    image = np.full((200, 245, 3), 245, np.uint8)
    rect = ((122, 113), (50 * size, 50), angle)
    color = [(50, 68, 221), (205, 115, 20), (70, 155, 16)][size - 1]
    cv2.fillConvexPoly(image, np.int32(cv2.boxPoints(rect)), color)
    return image


def demo():
    samples = {
        label: [measure(synthetic(i, a))[0] for a in range(0, 50, 10)]
        for i, label in enumerate(SIZES, 1)
    }
    model = fit(samples)
    scenes = [synthetic(i, angle) for i, angle in enumerate((5, 145, 32), 1)]
    pair = synthetic(1, 0)
    cv2.rectangle(pair, (12, 55), (62, 105), (20, 30, 230), -1)
    panels = []
    for frame in scenes + [pair]:
        m, reason, _ = measure(frame)
        label = predict(m, model) if m else "reject"
        print(label, m or reason)
        panels.append(annotate(frame, m, label))
    save_image(ROOT / "demo.png", np.hstack(panels))


def save_image(path, image):
    if not cv2.imwrite(str(path), image):
        raise OSError("Could not write " + str(path))


def capture(camera, prompt):
    input(prompt + " • hands clear, then Enter > ")
    # Discard queued frames after moving the brick.
    for _ in range(8):
        ok, frame = camera.read()
        if not ok or frame is None:
            raise RuntimeError(
                "No camera frame. Check USB, camera index and permissions."
            )
    return frame


def run(mode, camera, folder):
    model_path = ROOT / "model.json"
    training = mode == "train"
    if not training:
        model = json.loads(model_path.read_text())
        (folder / "model.json").write_text(json.dumps(model, indent=2))
    samples = {key: [] for key in SIZES}
    plan = list(SIZES) * (5 if training else 10)
    random.shuffle(plan)
    if not training:
        plan.extend(CONTROLS)
    correct = controls = 0
    with (folder / "results.csv").open("w", newline="") as f:
        log = csv.writer(f)
        log.writerow(
            [
                "trial",
                "actual",
                "prediction",
                "x_px",
                "y_px",
                "width_px",
                "ratio",
                "clockwise_deg",
                "reason",
            ]
        )
        for i, truth in enumerate(plan, 1):
            prompt = (
                f"{i}/{len(plan)} • place {truth}"
                if truth != "empty"
                else "Clear the mat"
            )
            while True:
                frame = capture(camera, prompt)
                m, reason, mask = measure(frame)
                save_image(folder / f"{i:02}-mask.png", mask)
                if m or not training:
                    break
                print(reason, "• inspect the mask and retry this training placement")
            if training:
                samples[truth].append(m)
                label = "training"
            else:
                label = predict(m, model) if m else "reject"
                if label == "reject" and m:
                    reason = "outside learned dimensions"
                correct += int(label == truth)
                controls += int(truth in CONTROLS and label == "reject")
            save_image(folder / f"{i:02}.png", annotate(frame, m, label))
            values = m or {}
            angle = values.get("angle") if label in ("2x4", "2x6") else None
            log.writerow(
                [
                    i,
                    truth,
                    label,
                    values.get("x"),
                    values.get("y"),
                    values.get("width"),
                    values.get("ratio"),
                    angle,
                    reason,
                ]
            )
            f.flush()
            print(label, reason, "ratio", values.get("ratio"), "angle", angle)
    if training:
        model = fit(samples)
        model_path.write_text(json.dumps(model, indent=2))
        print("Saved", model_path, model)
    else:
        print(f"Size {correct}/30 • control rejects {controls}/3 • camera only")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["demo", "train", "score"])
    parser.add_argument("--camera", type=int, default=0)
    args = parser.parse_args()
    ROOT.mkdir(parents=True, exist_ok=True)
    if args.mode == "demo":
        demo()
        return
    if args.mode == "score" and not (ROOT / "model.json").exists():
        raise SystemExit("Run train with real bricks first.")
    camera = cv2.VideoCapture(args.camera)
    try:
        if not camera.isOpened():
            raise SystemExit(
                "Camera unavailable. Check the USB cable and --camera index."
            )
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        folder = ROOT / datetime.now().strftime(args.mode + "-%Y%m%d-%H%M%S-%f")
        folder.mkdir()
        print("Evidence folder", folder)
        run(args.mode, camera, folder)
    finally:
        camera.release()


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, cv2.error) as error:
        raise SystemExit(str(error)) from error
