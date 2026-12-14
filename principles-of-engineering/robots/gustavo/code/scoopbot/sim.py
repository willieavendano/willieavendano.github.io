"""A pretend robot in a pretend arena, so the whole lab runs on a laptop.

The simulator stands in for the five hardware devices and nothing else. The
vision code, the safety layer and the cycle are the real ones. Pictures are
drawn as small images and pushed through the same colour detector the robot
uses, so a colour model that is wrong fails here too.

It is a cartoon. It has no wheel slip, no motion blur, no shadows and a
perfectly flat floor. Passing here shows the logic is sound. It does not
show the real robot will work.

World units are metres. x points right, y points up, headings are degrees
counter-clockwise from +x.
"""

import math

import cv2
import numpy as np

from .body import Hardware
from .config import KEEPER_CHANNEL, RANGE_NOTHING_MM, SCOOP_CHANNEL

# ---- Colours (blue, green, red order, as OpenCV stores them) ---------------
PAPER_BGR = (50, 220, 130)       # bright lime paper
DOCK_BGR = (220, 90, 30)         # blue backboard
FLOOR_BGR = (150, 160, 165)      # dull grey floor
WALL_BGR = (200, 200, 200)
BOX_BGR = (40, 70, 110)          # brown box (obstacle and distractor)
RED_BGR = (40, 50, 210)          # red ball (distractor)

# ---- Camera model ----------------------------------------------------------
FOCAL_PX = 133.0                 # 160 px wide with a 62 degree view
HORIZON_ROW = 40                 # the camera tilts down, so the horizon is high
CAMERA_HEIGHT_M = 0.071
FRAME_TIME_S = 1 / 15

# ---- Robot and arena -------------------------------------------------------
ARENA_M = 1.5                    # square arena, walls on all four sides
WHEEL_BASE_M = 0.13
TOP_SPEED_MPS = 0.50             # at full power
DEADBAND = 0.20                  # below this power a TT motor just hums
FRONT_M = 0.08                   # centre to the front edge (and range sensor)
BODY_RADIUS_M = 0.09
MOUTH_NEAR_M, MOUTH_FAR_M, MOUTH_HALF_M = 0.08, 0.17, 0.05   # scoop opening
HELD_AT_M = 0.12                 # where a scooped paper sits
DROP_AT_M = 0.14                 # where a released paper lands
PAPER_RADIUS_M = 0.035

DOCK_X0, DOCK_X1 = 0.60, 0.90    # backboard along the bottom wall
DOCK_FACE_Y = 0.02
DOCK_HEIGHT_M = 0.20
TRAY_DEPTH_M = 0.18              # tray reaches this far out from the backboard

# Calibration that matches this pretend robot.
SIM_CAL = {
    "servo": {"scoop_down": 20, "scoop_carry": 70, "scoop_drop": 10,
              "keeper_open": 110, "keeper_closed": 30},
    "motors": {"left_invert": False, "right_invert": False, "swap_sides": False,
               "creep_pwm": 0.35, "turn_pwm": 0.40, "seconds_per_full_turn": 2.1},
    "dock": {"stop_mm": 160, "near_area_frac": 0.35},
    "checks": {"kill_switch_tested": True, "wheel_directions_checked": True,
               "range_clear_with_scoop_up": True},
}
SCOOP_IS_DOWN_BELOW = 30
KEEPER_IS_CLOSED_BELOW = 45
KEEPER_IS_OPEN_ABOVE = 80


# ---- Drawing ---------------------------------------------------------------

def render(objects, rng, gain=1.0, size=(160, 120)):
    """Draw what the camera sees.

    objects are in camera coordinates (x metres ahead, y metres to the left):
      {"kind": "ball",  "x", "y", "radius", "bgr", "crumpled": bool}
      {"kind": "board", "ends": [(x, y), (x, y)], "height", "bgr"}
    gain scales the brightness, like a brighter or dimmer room.
    """
    w, h = size
    img = np.empty((h, w, 3), np.float32)
    img[:HORIZON_ROW] = WALL_BGR
    img[HORIZON_ROW:] = FLOOR_BGR

    def column(x, y):
        return w / 2 - FOCAL_PX * y / x

    def floor_row(x):
        return HORIZON_ROW + FOCAL_PX * CAMERA_HEIGHT_M / x

    def distance(obj):
        return obj["x"] if obj["kind"] == "ball" else min(e[0] for e in obj["ends"])

    def pixel(value):
        return int(np.clip(value, -5000, 5000))

    for obj in sorted(objects, key=distance, reverse=True):   # far things first
        mask = np.zeros((h, w), np.uint8)
        if obj["kind"] == "ball":
            if obj["x"] < 0.05:
                continue
            r = FOCAL_PX * obj["radius"] / obj["x"]
            centre = (pixel(column(obj["x"], obj["y"])), pixel(floor_row(obj["x"]) - r))
            cv2.circle(mask, centre, max(1, int(round(r))), 255, -1)
        else:
            ends = _clip_in_front(obj["ends"])
            if ends is None:
                continue
            corners = []
            for x, y in ends:
                corners.append((column(x, y), floor_row(x)))
            for x, y in reversed(ends):
                corners.append((column(x, y), floor_row(x) - FOCAL_PX * obj["height"] / x))
            points = np.array([[pixel(c), pixel(r)] for c, r in corners], np.int32)
            cv2.fillPoly(mask, [points], 255)
        colour = np.array(obj["bgr"], np.float32)
        if obj.get("crumpled"):
            shade = rng.uniform(0.75, 1.0, (h, w)).astype(np.float32)
            img[mask > 0] = colour * shade[mask > 0][:, None]
        else:
            img[mask > 0] = colour

    img = img * gain + rng.normal(0, 3, img.shape)   # room light + sensor noise
    return np.clip(img, 0, 255).astype(np.uint8)


def _clip_in_front(ends, near=0.05):
    """Cut a board off where it passes behind the camera."""
    (x1, y1), (x2, y2) = ends
    if x1 < near and x2 < near:
        return None
    if x1 < near:
        f = (near - x1) / (x2 - x1)
        x1, y1 = near, y1 + f * (y2 - y1)
    if x2 < near:
        f = (near - x2) / (x1 - x2)
        x2, y2 = near, y2 + f * (y1 - y2)
    return [(x1, y1), (x2, y2)]


# ---- The world -------------------------------------------------------------

class SimWorld:
    """Robot, paper, dock and (optionally) one box in the way.

    Set these to a time in seconds to inject a failure:
      kill_at, camera_dead_at, camera_freeze_at, range_fault_at
    """

    def __init__(self, seed=0, start=(0.35, 0.80, 90.0), paper=(1.00, 0.95),
                 obstacle=None):
        self.rng = np.random.default_rng(seed)
        self.t = 0.0
        self.x, self.y, self.heading = start
        self.left = self.right = 0.0          # wheel power, -1..+1
        self.paper = None if paper is None else np.array(paper, float)
        self.paper_state = "floor"            # floor, riding, held, dropped
        self.obstacle = obstacle              # (x, y, radius) or None
        self.scoop = 70.0
        self.keeper = 110.0
        self.gain = 1.0
        self.kill_at = self.camera_dead_at = None
        self.camera_freeze_at = self.range_fault_at = None
        self._frozen = None
        # Things the tests check afterwards:
        self.servo_moved_while_driving = False
        self.collided = False
        self.min_front_gap_m = math.inf       # closest the front came to anything
        self.max_wheel_run_s = 0.0            # longest unbroken wheel-on time
        self._wheel_run = 0.0

    # -- geometry --

    def _to_world(self, ahead, left=0.0):
        a = math.radians(self.heading)
        return (self.x + ahead * math.cos(a) - left * math.sin(a),
                self.y + ahead * math.sin(a) + left * math.cos(a))

    def _to_robot(self, px, py):
        a = math.radians(self.heading)
        dx, dy = px - self.x, py - self.y
        return (dx * math.cos(a) + dy * math.sin(a),
                -dx * math.sin(a) + dy * math.cos(a))

    def _ray(self, ox, oy, angle_deg):
        """Distance from (ox, oy) to the first wall, backboard or box."""
        a = math.radians(angle_deg)
        dx, dy = math.cos(a), math.sin(a)
        best = math.inf
        for pos, d, wall in ((ox, dx, 0.0), (ox, dx, ARENA_M), (oy, dy, 0.0), (oy, dy, ARENA_M)):
            if abs(d) > 1e-9 and (wall - pos) / d > 0:
                best = min(best, (wall - pos) / d)
        if abs(dy) > 1e-9:
            t = (DOCK_FACE_Y - oy) / dy
            if t > 0 and DOCK_X0 <= ox + t * dx <= DOCK_X1:
                best = min(best, t)
        if self.obstacle:
            cx, cy, r = self.obstacle
            along = (cx - ox) * dx + (cy - oy) * dy
            off2 = (cx - ox) ** 2 + (cy - oy) ** 2 - along ** 2
            if along > 0 and off2 < r * r:
                best = min(best, along - math.sqrt(r * r - off2))
        return max(best, 0.0)

    def front_gap_m(self):
        """What the range sensor sees: three rays in a narrow fan."""
        ox, oy = self._to_world(FRONT_M)
        return min(self._ray(ox, oy, self.heading + fan) for fan in (-10, 0, 10))

    # -- time --

    def advance(self, seconds):
        steps = max(1, int(round(seconds / 0.005)))
        dt = seconds / steps
        for _ in range(steps):
            vl, vr = self._speed(self.left), self._speed(self.right) * 0.95
            a = math.radians(self.heading)
            self.x += (vl + vr) / 2 * math.cos(a) * dt
            self.y += (vl + vr) / 2 * math.sin(a) * dt
            self.heading += math.degrees((vr - vl) / WHEEL_BASE_M) * dt
            self.t += dt
            self._after_step(dt)

    @staticmethod
    def _speed(power):
        return 0.0 if abs(power) < DEADBAND else power * TOP_SPEED_MPS

    def _after_step(self, dt):
        if self.left or self.right:
            self._wheel_run += dt
            self.max_wheel_run_s = max(self.max_wheel_run_s, self._wheel_run)
        else:
            self._wheel_run = 0.0
        gap = self.front_gap_m()
        self.min_front_gap_m = min(self.min_front_gap_m, gap)
        if gap < 0.02:
            self.collided = True
        if self.obstacle:
            cx, cy, r = self.obstacle
            if math.hypot(cx - self.x, cy - self.y) < r + BODY_RADIUS_M:
                self.collided = True
        self._update_paper()

    def _update_paper(self):
        if self.paper is None:
            return
        scoop_down = self.scoop <= SCOOP_IS_DOWN_BELOW
        if self.paper_state == "floor" and scoop_down and self.keeper >= KEEPER_IS_OPEN_ABOVE:
            ahead, left = self._to_robot(*self.paper)
            if MOUTH_NEAR_M <= ahead <= MOUTH_FAR_M and abs(left) <= MOUTH_HALF_M:
                self.paper_state = "riding"       # on the scoop, not yet held
        elif self.paper_state == "riding" and not scoop_down:
            self.paper_state = "floor"            # lifted without the keeper: it fell off
        if self.paper_state in ("riding", "held"):
            self.paper = np.array(self._to_world(HELD_AT_M))

    def set_servo(self, channel, angle):
        if self.left or self.right:
            self.servo_moved_while_driving = True
        if channel == SCOOP_CHANNEL:
            self.scoop = angle
        elif channel == KEEPER_CHANNEL:
            self.keeper = angle
            if self.paper_state == "riding" and angle <= KEEPER_IS_CLOSED_BELOW:
                self.paper_state = "held"
            elif self.paper_state == "held" and angle >= KEEPER_IS_OPEN_ABOVE:
                self.paper_state = "dropped"
                self.paper = np.array(self._to_world(DROP_AT_M))
        self._update_paper()

    # -- results --

    @property
    def paper_in_tray(self):
        if self.paper is None or self.paper_state != "dropped":
            return False
        px, py = self.paper
        return DOCK_X0 <= px <= DOCK_X1 and DOCK_FACE_Y <= py <= DOCK_FACE_Y + TRAY_DEPTH_M

    # -- camera --

    def picture(self):
        objects = []
        if self.paper is not None and self.paper_state in ("floor", "dropped"):
            ahead, left = self._to_robot(*self.paper)
            objects.append({"kind": "ball", "x": ahead, "y": left,
                            "radius": PAPER_RADIUS_M, "bgr": PAPER_BGR, "crumpled": True})
        objects.append({"kind": "board", "height": DOCK_HEIGHT_M, "bgr": DOCK_BGR,
                        "ends": [self._to_robot(DOCK_X0, DOCK_FACE_Y),
                                 self._to_robot(DOCK_X1, DOCK_FACE_Y)]})
        if self.obstacle:
            cx, cy, r = self.obstacle
            ahead, left = self._to_robot(cx, cy)
            objects.append({"kind": "board", "height": 0.15, "bgr": BOX_BGR,
                            "ends": [(ahead, left - r), (ahead, left + r)]})
        return render(objects, self.rng, self.gain)


# ---- The five pretend devices ----------------------------------------------

class SimClock:
    def __init__(self, world):
        self.world = world

    def now(self):
        return self.world.t

    def sleep(self, seconds):
        self.world.advance(seconds)


class SimCamera:
    def __init__(self, world):
        self.world = world

    def read(self):
        w = self.world
        w.advance(FRAME_TIME_S)
        if w.camera_dead_at is not None and w.t >= w.camera_dead_at:
            return None
        if w.camera_freeze_at is not None and w.t >= w.camera_freeze_at:
            if w._frozen is None:
                w._frozen = w.picture()
            return w._frozen.copy()
        return w.picture()


class SimMotors:
    def __init__(self, world):
        self.world = world

    def set(self, left, right):
        self.world.left, self.world.right = float(left), float(right)

    def stop(self):
        self.world.left = self.world.right = 0.0


class SimServos:
    def __init__(self, world):
        self.world = world

    def set_angle(self, channel, degrees):
        self.world.set_servo(channel, degrees)


class SimRange:
    def __init__(self, world):
        self.world = world

    def read_mm(self):
        w = self.world
        if w.range_fault_at is not None and w.t >= w.range_fault_at:
            raise OSError("simulated I2C error")
        mm = w.front_gap_m() * 1000 + w.rng.uniform(-2, 2)
        return RANGE_NOTHING_MM if mm > 1200 else max(mm, 1.0)


class SimKill:
    def __init__(self, world):
        self.world = world
        self.pressed = False

    def is_safe(self):
        w = self.world
        return not (self.pressed or (w.kill_at is not None and w.t >= w.kill_at))


def make_sim(**world_options):
    """Returns (world, hardware). Pass the hardware to Body."""
    world = SimWorld(**world_options)
    hw = Hardware(SimClock(world), SimCamera(world), SimMotors(world),
                  SimServos(world), SimRange(world), SimKill(world))
    return world, hw


# ---- Pretend photographs for colour training and scoring -------------------

ZONE_COLUMNS = {"left": (8, 45), "centre": (62, 98), "right": (115, 152)}


def _left_offset(column, ahead):
    """The sideways position that lands on a given image column."""
    return (80 - column) / FOCAL_PX * ahead


def _distractor(rng, ahead):
    left = _left_offset(rng.uniform(5, 155), ahead)
    if rng.random() < 0.5:
        return {"kind": "ball", "x": ahead, "y": left, "radius": 0.05, "bgr": RED_BGR}
    return {"kind": "board", "height": 0.15, "bgr": BOX_BGR,
            "ends": [(ahead, left - 0.08), (ahead, left + 0.08)]}


def training_photo(kind, rng):
    """A photo like the ones you take in step 2: the target fills the centre
    box, or (for 'background') neither target is anywhere in view."""
    gain = rng.uniform(0.7, 1.15)
    if kind == "paper":
        objects = [{"kind": "ball", "x": 0.16, "y": rng.uniform(-0.01, 0.01),
                    "radius": PAPER_RADIUS_M, "bgr": PAPER_BGR, "crumpled": True}]
    elif kind == "dock":
        objects = [{"kind": "board", "height": DOCK_HEIGHT_M, "bgr": DOCK_BGR,
                    "ends": [(0.30, -0.15), (0.30, 0.15)]}]
    else:
        objects = [_distractor(rng, rng.uniform(0.4, 1.4)) for _ in range(rng.integers(0, 3))]
    return render(objects, rng, gain)


def heldout_scene(rng):
    """A fresh scene with known answers: (frame, {"paper": zone, "dock": zone})."""
    objects, labels = [], {"paper": None, "dock": None}
    paper_ahead = 0.0
    if rng.random() < 0.65:
        labels["paper"] = str(rng.choice(list(ZONE_COLUMNS)))
        paper_ahead = rng.uniform(0.3, 1.1)
        column = rng.uniform(*ZONE_COLUMNS[labels["paper"]])
        objects.append({"kind": "ball", "x": paper_ahead, "y": _left_offset(column, paper_ahead),
                        "radius": PAPER_RADIUS_M, "bgr": PAPER_BGR, "crumpled": True})
    if rng.random() < 0.55:
        labels["dock"] = str(rng.choice(list(ZONE_COLUMNS)))
        ahead = rng.uniform(max(0.5, paper_ahead + 0.1), 1.3)   # never hides the paper
        left = _left_offset(rng.uniform(*ZONE_COLUMNS[labels["dock"]]), ahead)
        objects.append({"kind": "board", "height": DOCK_HEIGHT_M, "bgr": DOCK_BGR,
                        "ends": [(ahead, left - 0.15), (ahead, left + 0.15)]})
    if rng.random() < 0.6:
        objects.append(_distractor(rng, rng.uniform(1.35, 1.5)))   # always at the back
    return render(objects, rng, rng.uniform(0.75, 1.15)), labels
