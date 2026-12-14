"""Colour vision: learn a colour from samples, find it in a frame, score it.

OpenCV stores a pixel as HSV = (hue, saturation, value):

  hue         which colour, 0..179, and it wraps around (179 is next to 0)
  saturation  how vivid, 0..255 (grey floor is low, bright paper is high)
  value       how bright, 0..255

A ColorModel is "hue within h_half of h_center, and vivid and bright enough".
Nothing here is typed in by hand: learn_color() measures those numbers from
pixels you photographed.
"""

from dataclasses import dataclass, asdict

import cv2
import numpy as np


@dataclass(frozen=True)
class ColorModel:
    name: str
    h_center: float   # 0..179
    h_half: float     # allowed hue distance either side of the centre
    s_min: float
    v_min: float

    def to_dict(self):
        return asdict(self)


@dataclass(frozen=True)
class Detection:
    found: bool
    cx: float = 0.0           # blob centre, pixels
    cy: float = 0.0
    area: int = 0             # pixels
    x_err: float = 0.0        # -1 = far left edge, 0 = centre, +1 = far right
    bottom_frac: float = 0.0  # 0 = blob ends at the top row, 1 = bottom row
    area_frac: float = 0.0    # share of the whole frame the blob covers


def to_hsv(bgr):
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)


def hue_distance(h, center):
    """Distance between hues going the short way round the 0..179 circle."""
    d = np.abs(np.asarray(h, dtype=np.float32) - center)
    return np.minimum(d, 180.0 - d)


def center_box(frame, frac):
    """The pixels inside the centre box, as an (N, 3) array."""
    h, w = frame.shape[:2]
    bh, bw = max(2, int(h * frac)), max(2, int(w * frac))
    top, left = (h - bh) // 2, (w - bw) // 2
    return frame[top:top + bh, left:left + bw].reshape(-1, 3)


def learn_color(name, hsv_pixels):
    """Measure a ColorModel from an (N, 3) array of HSV sample pixels."""
    px = np.asarray(hsv_pixels, dtype=np.float32).reshape(-1, 3)
    if len(px) < 50:
        raise ValueError(f"need at least 50 sample pixels for {name}, got {len(px)}")
    h, s, v = px[:, 0], px[:, 1], px[:, 2]

    # Hue is a circle, so average it as an angle (a plain mean of 2 and 178
    # would say 90, which is the wrong colour entirely).
    angle = h * (2 * np.pi / 180.0)
    mean_angle = np.arctan2(np.sin(angle).mean(), np.cos(angle).mean())
    h_center = float((mean_angle * 180.0 / (2 * np.pi)) % 180.0)

    spread = hue_distance(h, h_center)
    h_half = float(np.clip(np.percentile(spread, 98) + 4.0, 6.0, 30.0))
    s_min = float(max(50.0, np.percentile(s, 5) - 25.0))
    v_min = float(max(50.0, np.percentile(v, 5) - 30.0))
    return ColorModel(name, round(h_center, 1), round(h_half, 1),
                      round(s_min, 1), round(v_min, 1))


def color_mask(hsv, model):
    """True where a pixel matches the model."""
    return ((hue_distance(hsv[..., 0], model.h_center) <= model.h_half)
            & (hsv[..., 1] >= model.s_min)
            & (hsv[..., 2] >= model.v_min))


def match_fraction(model, hsv_pixels):
    """Share of the given pixels that match. On background pixels this is
    the 'leak': how much of the room the model mistakes for the target."""
    px = np.asarray(hsv_pixels).reshape(-1, 3)
    return float(color_mask(px, model).mean()) if len(px) else 0.0


def detect(frame_bgr, model, min_area):
    """Find the biggest blob of the model's colour in one frame."""
    h, w = frame_bgr.shape[:2]
    mask = color_mask(to_hsv(frame_bgr), model).astype(np.uint8)
    # "Opening" erases specks smaller than the 3x3 kernel.
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    count, _, stats, centroids = cv2.connectedComponentsWithStats(mask, connectivity=8)
    if count <= 1:                      # label 0 is the background
        return Detection(False)
    best = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    area = int(stats[best, cv2.CC_STAT_AREA])
    if area < min_area:
        return Detection(False)
    cx, cy = centroids[best]
    bottom = stats[best, cv2.CC_STAT_TOP] + stats[best, cv2.CC_STAT_HEIGHT] - 1
    return Detection(
        found=True, cx=float(cx), cy=float(cy), area=area,
        x_err=float((cx - (w - 1) / 2) / ((w - 1) / 2)),
        bottom_frac=float(bottom / (h - 1)),
        area_frac=float(area / (h * w)),
    )


def zone_of(x_err):
    """Which third of the frame: 'left', 'centre' or 'right'."""
    if x_err < -1 / 3:
        return "left"
    if x_err > 1 / 3:
        return "right"
    return "centre"


def score_scenes(scenes, models, min_areas, settings):
    """Test the models on held-out scenes.

    scenes     list of (frame_bgr, labels); labels maps a colour name to
               'left' / 'centre' / 'right', or None when it is not in view
    models     {name: ColorModel}
    min_areas  {name: minimum blob area in pixels}

    Returns {name: {...numbers..., 'passed': bool}, 'passed': bool}.
    """
    report = {}
    for name, model in models.items():
        hits = misses = false_alarms = quiet = zone_ok = 0
        for frame, labels in scenes:
            truth = labels.get(name)
            det = detect(frame, model, min_areas[name])
            if truth is None:
                false_alarms += det.found
                quiet += not det.found
            elif det.found:
                hits += 1
                zone_ok += zone_of(det.x_err) == truth
            else:
                misses += 1
        positives, negatives = hits + misses, false_alarms + quiet
        recall = hits / positives if positives else 0.0
        zone_accuracy = zone_ok / hits if hits else 0.0
        problems = []
        if positives < settings.min_positive_scenes:
            problems.append(f"only {positives} scenes contain it (need {settings.min_positive_scenes})")
        if negatives < settings.min_negative_scenes:
            problems.append(f"only {negatives} scenes lack it (need {settings.min_negative_scenes})")
        if recall < settings.min_recall:
            problems.append(f"recall {recall:.2f} is under {settings.min_recall}")
        if false_alarms > settings.max_false_alarms:
            problems.append(f"{false_alarms} false alarm(s)")
        if hits and zone_accuracy < settings.min_zone_accuracy:
            problems.append(f"zone accuracy {zone_accuracy:.2f} is under {settings.min_zone_accuracy}")
        report[name] = {
            "positives": positives, "negatives": negatives,
            "hits": hits, "misses": misses, "false_alarms": int(false_alarms),
            "recall": round(recall, 3), "zone_accuracy": round(zone_accuracy, 3),
            "problems": problems, "passed": not problems,
        }
    enough = len(scenes) >= settings.min_heldout_scenes
    report["scene_count"] = len(scenes)
    report["passed"] = enough and all(report[name]["passed"] for name in models)
    return report
