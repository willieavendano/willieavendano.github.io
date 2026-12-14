"""Parametric 3D-printable rover CAD ("Gustavo") for 25-35 mm paper ball collection
with short 4-bar MG90S lifting scoop arm and MG90S retaining flap + low floor tray drop.

Run via uv:
    uv run --no-project --python 3.12 --with cadquery --with trimesh python build_gustavo.py

Coordinate system (global assembly, units in mm):
    +X : Forward (toward scoop)
    +Y : Left (port)
    -Y : Right (starboard)
    +Z : Up (Z = 0.0 mm is the flat arena floor)
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import cadquery as cq
import trimesh


ROOT = Path(__file__).resolve().parent
STL_DIR = ROOT / "stl"
STL_DIR.mkdir(parents=True, exist_ok=True)


# =============================================================================
# Parametric Constants (mm, deg, g)
# =============================================================================

# Print / tolerance parameters (tuned for 0.4 mm nozzle, 0.20 mm layers, PLA)
NOZZLE_CLEARANCE = 0.25          # Nominal per-side fit clearance
M3_CLEAR = 3.4                   # M3 through-hole clearance diameter
M3_PIVOT = 3.35                  # M3 free-running hinge bore diameter
M25_CLEAR = 2.8                  # M2.5 through-hole clearance diameter
M2_CLEAR = 2.25                  # M2 servo mounting hole diameter
HORN_SCREW_HOLE = 1.9            # M2 / servo-horn retention hole diameter

# Drivetrain: 2x standard yellow TT geared motors + 65 mm wheels + rear caster
WHEEL_D = 65.0
WHEEL_R = WHEEL_D / 2.0          # 32.5 mm
WHEEL_W = 26.0
X_AXLE = 44.0                    # Forward drive axle for CG stability & tight scoop turning
Z_AXLE = WHEEL_R                 # 32.5 mm above floor (Z = 0)

# Chassis lower deck
BASE_X_MIN = -94.0
BASE_X_MAX = 70.0                # 164.0 mm total length (<= 165 mm)
BASE_Y_HALF = 60.0               # 120.0 mm total width (<= 165 mm)
BASE_Z_BOT = 18.0                # 18.0 mm ground clearance under chassis floor
BASE_THICK = 3.0
BASE_Z_TOP = BASE_Z_BOT + BASE_THICK  # 21.0 mm

# TT motor envelope & inner bulkhead walls
TT_W = 19.0                      # Gearbox thickness (nominal 18.8 mm + 0.2 mm clearance)
TT_H = 22.5                      # Gearbox height
TT_FRONT_FROM_AXLE = 11.2        # Gearbox nose ahead of output shaft
TT_REAR_FROM_AXLE = 58.8         # Motor body + clip behind output shaft
TT_MOUNT_X_BEHIND = 19.7         # Two M3 holes behind shaft center
TT_MOUNT_Z_SEP = 17.5            # Vertical M3 hole spacing
TT_BOSS_X_BEHIND = 11.0          # Alignment nub behind shaft center
BULKHEAD_Y_IN = 37.5             # 75.0 mm clear width between left/right inner motor walls
BULKHEAD_THICK = 3.5
BULKHEAD_Y_OUT = BULKHEAD_Y_IN + BULKHEAD_THICK  # 41.0 mm
MOTOR_Y_OUT = BULKHEAD_Y_OUT + TT_W              # 60.0 mm
WHEEL_Y_IN = 64.0                # 4.0 mm clearance outside motor outer face
WHEEL_Y_OUT = WHEEL_Y_IN + WHEEL_W               # 90.0 mm -> 180.0 mm total wheel track width

# Rear caster (printable dome skid caster, also compatible with 16 mm metal ball caster)
X_CASTER = -78.0
CASTER_HOLE_SEP = 29.0           # Standard 16 mm ball caster M3 spacing (slotted 25-33 mm on base)

# Deck pillars & upper electronics deck
PILLAR_POSITIONS = [
    (-89.5, -51.0),
    (-89.5,  51.0),
    ( 62.5, -51.0),
    ( 62.5,  51.0),
]
DECK_Z_BOT = 60.0
DECK_THICK = 3.0
DECK_Z_TOP = DECK_Z_BOT + DECK_THICK             # 63.0 mm
PILLAR_H = DECK_Z_BOT - BASE_Z_TOP               # 39.0 mm (uses M3x50 mm through-bolts)
DECK_X_MIN = -94.0
DECK_X_MAX = 68.0                # 162.0 mm length (<= 165 mm)
DECK_Y_HALF = 58.0               # 116.0 mm width (6.0 mm clearance to 65 mm tires at |Y|=64)

# Battery bays on lower deck
# 69 x 65 x 20 enclosed AA holder and 105 x 69 x 15.15 Energizer UE5035C.
AA_X_MIN, AA_X_MAX, AA_Y_HALF = -30.5, 38.5, 32.5
PB_X_MIN, PB_X_MAX = -84.45, -15.45
PB_FLOOR = 42.0     # 1 mm clearance above a 20 mm AA enclosure
assert PB_FLOOR + 15.15 < DECK_Z_BOT

# Upper electronics layout (top of upper deck Z = 63.0 mm)
# Raspberry Pi 3 (85 x 56 mm, holes 58 x 49 mm inset 3.5 mm from non-USB edge & sides)
PI_X_MIN = -84.0
PI_X_MAX = -28.0                 # 56.0 mm along X (GPIO faces +X, HDMI/micro-USB face -X)
PI_Y_HALF = 42.5                 # 85.0 mm along Y (USB-A/Ethernet face +Y, microSD faces -Y)
PI_STANDOFF_H = 5.0

# PCA9685 16-ch PWM driver (62.5 x 25.4 mm, holes 55.88 x 19.05 mm)
PCA_X_CENTER = -6.0
PCA_Y_CENTER = 0.0
PCA_HOLE_X = 19.05
PCA_HOLE_Y = 55.88
PCA_STANDOFF_H = 4.0

# DRV8833 universal motor driver bay (fits Pololu/Adafruit/generic breakouts up to 26x24 mm)
DRV_X_CENTER = 26.0
DRV_Y_CENTER = 0.0

# Front 4-bar short lifting scoop linkage (tuned for flat pickup + nose-down low floor tray drop)
PIVOT_A = (72.0, 28.0)           # Lower driven pivot (Lift MG90S axis on -Y, M3 passive on +Y)
PIVOT_B = (64.0, 51.0)           # Upper passive pivot (M3 passive on both sides)
L1_LOWER = 36.0                  # Center-to-center A -> C
L2_UPPER = 45.3                  # Center-to-center B -> D
H_CD = 18.0                      # Vertical distance C -> D on scoop bucket rear

# Linkage Y-planes (dedicated planes prevent any link-to-link interference)
MOUNT_Y_IN = 29.0                # Scoop mount inner wall face
MOUNT_Y_OUT = 32.5               # Scoop mount outer wall face (3.5 mm thick)
UPPER_LINK_Y_IN = 33.5           # Upper passive link BD (4.0 mm thick: 33.5..37.5)
UPPER_LINK_THICK = 4.0
LOWER_ARM_Y_IN = 39.5            # Lower driven arm AC (5.5 mm thick: 39.5..45.0)
LOWER_ARM_THICK = 5.5            # 19.0 mm lateral clearance to front tires (|Y|=64.0)

# Scoop bucket local geometry (origin at pivot C: x_s=0 back inner wall, z_s=0 pivot C height)
SCOOP_IN_Y_HALF = 28.0           # 56.0 mm clear interior width (fits 25-35 mm paper balls easily)
SCOOP_WALL = 2.5                 # Outer bucket width = 61.0 mm (|Y|=30.5)
SCOOP_FLOOR_Z_OFF = -2.5         # Floor bottom is 2.5 mm below C_z; floor top at z_s = -0.3 mm
SCOOP_FLOOR_T = 2.2
SCOOP_DEPTH = 42.0               # Floor extends x_s = 0..42 mm (with beveled lip at tip)
SCOOP_WALL_H = 32.0              # Side wall height above floor bottom -> z_s up to +29.5 mm

# Retaining flap geometry (in scoop-local coordinates)
FLAP_PIVOT_XS = 25.5             # x_s = 25.5 mm forward of back wall (clears upper link D cleanly)
FLAP_PIVOT_ZS = 31.5             # z_s = 31.5 mm above pivot C (34.0 mm above floor bottom)
FLAP_RADIUS = 22.5               # Pivot to retention bar center
FLAP_CLOSED_DEG = -42.0          # Bar at x_s=42.2, z_s=16.4 (fingers clear 35mm ball, trap 25-35mm balls)
FLAP_OPEN_DEG = 55.0             # Bar at x_s=38.4, z_s=49.9 (52+ mm clear opening above floor)

# MG90S servo pocket geometry (nominal body 22.8 x 12.2 mm, flange holes 27.5 mm apart)
MG90S_CUT_L = 23.3               # 22.8 + 0.5 mm clearance
MG90S_CUT_W = 12.7               # 12.2 + 0.5 mm clearance
MG90S_HOLE_SEP = 27.5
MG90S_SPLINE_OFF = 5.5           # Offset of spline center from body center along length
# MG90S single-arm nylon horn pocket (press-fit capture + M2/screw tie-down)
HORN_HUB_D = 7.4                 # Horn hub clearance bore
HORN_CENTER_ACCESS_D = 5.6       # Access bore for MG90S spline mounting screw
HORN_ARM_LEN = 15.5              # Pocket length from spline center
HORN_ARM_W0 = 5.6                # Width at hub end
HORN_ARM_W1 = 4.0                # Width at tip end
HORN_POCKET_DEPTH = 2.0

# Front sensor mast (VL53L0X + USB webcam looking over scoop)
MAST_X_MIN = 44.0
MAST_X_MAX = 66.0
MAST_FOOT_Y = 35.0               # Mounting feet bolt pattern Y = ±35.0 mm (X = 48, 62)
VL53_X = 60.0
VL53_Z = 100.0                   # 37 mm above upper deck (+5 mm optical cone clearance over scoop)
VL53_TILT_DEG = -10.0            # Tilted 10 deg down to look over scoop toward balls/tray
WEBCAM_Z_BOT = 118.0             # 55 mm above upper deck (total mast height 59 mm)
WEBCAM_THICK = 4.0

# Kinematic target poses for lift servo angle theta1 (angle of AC from +X)
POSE_PICKUP_DEG = -42.0
POSE_CARRY_DEG = -15.0
POSE_DUMP_DEG = 46.0


# =============================================================================
# Geometry & Kinematic Helpers
# =============================================================================

def box_at(lx: float, ly: float, lz: float, cx: float, cy: float, cz: float) -> cq.Workplane:
    return cq.Workplane("XY").box(lx, ly, lz).translate((cx, cy, cz))


def cyl_z(d: float, h: float, cx: float, cy: float, cz: float) -> cq.Workplane:
    return cq.Workplane("XY").circle(d / 2.0).extrude(h / 2.0, both=True).translate((cx, cy, cz))


def cyl_y(d: float, length: float, cx: float, cy: float, cz: float) -> cq.Workplane:
    return cq.Workplane("XZ").circle(d / 2.0).extrude(length / 2.0, both=True).translate((cx, cy, cz))


def cyl_x(d: float, length: float, cx: float, cy: float, cz: float) -> cq.Workplane:
    return cq.Workplane("YZ").circle(d / 2.0).extrude(length / 2.0, both=True).translate((cx, cy, cz))


def slot_z(length_x: float, width_y: float, h: float, cx: float, cy: float, cz: float) -> cq.Workplane:
    if abs(length_x - width_y) < 1e-3:
        return cyl_z(length_x, h, cx, cy, cz)
    if length_x > width_y:
        solid = cq.Workplane("XY").slot2D(length_x, width_y).extrude(h / 2.0, both=True)
    else:
        solid = (
            cq.Workplane("XY")
            .slot2D(width_y, length_x)
            .extrude(h / 2.0, both=True)
            .rotate((0, 0, 0), (0, 0, 1), 90.0)
        )
    return solid.translate((cx, cy, cz))


def slot_y(length_x: float, width_z: float, length_y: float, cx: float, cy: float, cz: float) -> cq.Workplane:
    if abs(length_x - width_z) < 1e-3:
        return cyl_y(length_x, length_y, cx, cy, cz)
    if length_x > width_z:
        solid = cq.Workplane("XZ").slot2D(length_x, width_z).extrude(length_y / 2.0, both=True)
    else:
        solid = (
            cq.Workplane("XZ")
            .slot2D(width_z, length_x)
            .extrude(length_y / 2.0, both=True)
            .rotate((0, 0, 0), (0, 1, 0), 90.0)
        )
    return solid.translate((cx, cy, cz))


def solve_4bar(theta1_deg: float) -> dict:
    """Solve 4-bar linkage A-C-D-B for lower arm angle theta1_deg (from +X)."""
    th = math.radians(theta1_deg)
    cx = PIVOT_A[0] + L1_LOWER * math.cos(th)
    cz = PIVOT_A[1] + L1_LOWER * math.sin(th)
    dx = cx - PIVOT_B[0]
    dz = cz - PIVOT_B[1]
    d = math.hypot(dx, dz)
    if d > L2_UPPER + H_CD or d < abs(L2_UPPER - H_CD) or d == 0:
        raise ValueError(f"4-bar unreachable at theta1={theta1_deg} deg")
    a = (L2_UPPER**2 - H_CD**2 + d**2) / (2.0 * d)
    h = math.sqrt(max(0.0, L2_UPPER**2 - a**2))
    xm = PIVOT_B[0] + a * dx / d
    zm = PIVOT_B[1] + a * dz / d
    d1 = (xm - h * dz / d, zm + h * dx / d)
    d2 = (xm + h * dz / d, zm - h * dx / d)
    D = d1 if d1[1] > d2[1] else d2
    # Scoop pitch phi: 0 = level floor, negative = nose-down dump
    phi_deg = math.degrees(math.atan2(-(D[0] - cx), D[1] - cz))
    # Upper link angle from +X
    alpha2_deg = math.degrees(math.atan2(D[1] - PIVOT_B[1], D[0] - PIVOT_B[0]))
    # Transmission angle mu at D (between DB and DC)
    v1 = (PIVOT_B[0] - D[0], PIVOT_B[1] - D[1])
    v2 = (cx - D[0], cz - D[1])
    cos_mu = (v1[0] * v2[0] + v1[1] * v2[1]) / (math.hypot(*v1) * math.hypot(*v2))
    mu_deg = math.degrees(math.acos(max(-1.0, min(1.0, cos_mu))))
    rad = math.radians(phi_deg)
    # Scoop front tip (x_s = SCOOP_DEPTH, z_s = SCOOP_FLOOR_Z_OFF)
    tip_x = cx + SCOOP_DEPTH * math.cos(rad) - SCOOP_FLOOR_Z_OFF * math.sin(rad)
    tip_z = cz + SCOOP_DEPTH * math.sin(rad) + SCOOP_FLOOR_Z_OFF * math.cos(rad)
    back_z = cz + SCOOP_FLOOR_Z_OFF * math.cos(rad)
    return {
        "theta1_deg": round(theta1_deg, 2),
        "C": (round(cx, 3), round(cz, 3)),
        "D": (round(D[0], 3), round(D[1], 3)),
        "phi_deg": round(phi_deg, 2),
        "alpha2_deg": round(alpha2_deg, 2),
        "mu_deg": round(mu_deg, 2),
        "floor_back_z": round(back_z, 2),
        "tip_x": round(tip_x, 2),
        "tip_z": round(tip_z, 2),
        "total_length_mm": round(tip_x - BASE_X_MIN, 2),
    }


def horn_pocket_cutout_z(depth: float, total_thickness: float) -> cq.Workplane:
    """Create MG90S single-arm nylon horn recess centered at (0,0), pointing +X,
    cut downward from z = +total_thickness/2 by `depth`, plus center screw access & 2x M2 holes.
    """
    z_top = total_thickness / 2.0
    # Hub counterbore + tapered arm recess
    pts = [
        (0.0, -HORN_ARM_W0 / 2.0),
        (HORN_ARM_LEN, -HORN_ARM_W1 / 2.0),
        (HORN_ARM_LEN,  HORN_ARM_W1 / 2.0),
        (0.0,  HORN_ARM_W0 / 2.0),
    ]
    arm_rec = (
        cq.Workplane("XY")
        .polyline(pts)
        .close()
        .extrude(-depth - 0.5)
        .translate((0, 0, z_top + 0.5))
    )
    hub_rec = (
        cq.Workplane("XY")
        .circle(HORN_HUB_D / 2.0)
        .extrude(-depth - 0.5)
        .translate((0, 0, z_top + 0.5))
    )
    tip_rec = (
        cq.Workplane("XY")
        .circle(HORN_ARM_W1 / 2.0)
        .extrude(-depth - 0.5)
        .translate((HORN_ARM_LEN, 0, z_top + 0.5))
    )
    # Center access hole for MG90S spline screw
    center_hole = cyl_z(HORN_CENTER_ACCESS_D, total_thickness + 4.0, 0, 0, 0)
    # Two horn fastener holes aligned with standard MG90S single-arm holes (at 8.5 & 12.5 mm)
    h1 = cyl_z(HORN_SCREW_HOLE, total_thickness + 4.0, 8.5, 0, 0)
    h2 = cyl_z(HORN_SCREW_HOLE, total_thickness + 4.0, 12.5, 0, 0)
    return arm_rec.union(hub_rec).union(tip_rec).union(center_hole).union(h1).union(h2)


# =============================================================================
# Part Builders (built in global assembly coordinates unless noted)
# =============================================================================

def build_chassis_base() -> cq.Workplane:
    """Lower structural chassis base with integrated TT motor inner bulkheads,
    4xAA NiMH bay, rear open-sided USB power bank bay, and rear caster mount.
    """
    lx = BASE_X_MAX - BASE_X_MIN         # 164.0 mm
    cx = (BASE_X_MAX + BASE_X_MIN) / 2.0 # -12.0 mm
    cz = BASE_Z_BOT + BASE_THICK / 2.0   # 19.25 mm

    # Main floor plate with chamfered corners
    base = (
        cq.Workplane("XY")
        .rect(lx, 2.0 * BASE_Y_HALF)
        .extrude(BASE_THICK)
        .translate((cx, 0.0, BASE_Z_BOT))
        .edges("|Z")
        .chamfer(4.0)
    )

    # Slight wheel-zone side relief (keep |Y| <= 58.0 mm beside wheels X = 11..70 for 6 mm tire clearance)
    for sy in (-1, 1):
        base = base.cut(box_at(65.0, 6.0, BASE_THICK + 2.0, 40.0, sy * 61.0, cz))
    # Front lift-arm hub clearance notches at |Y| = 38..46, X = 64..70 (clears lower arm hub at Pivot A)
    for sy in (-1, 1):
        base = base.cut(box_at(8.0, 9.0, BASE_THICK + 2.0, 68.0, sy * 42.25, cz))

    # Integrated TT motor inner bulkheads (left & right, support-free vertical walls)
    bh_x_min = -13.5  # Clear the elevated power bank.
    bh_x_max = X_AXLE + TT_FRONT_FROM_AXLE - 0.8 # +54.4 mm (clears Lift MG90S at X>=55.1)
    bh_lx = bh_x_max - bh_x_min                  # 72.5 mm
    bh_cx = (bh_x_max + bh_x_min) / 2.0
    bh_h = 26.0                                  # Z = 21.0 to 47.0 mm
    bh_cz = BASE_Z_TOP + bh_h / 2.0

    for sy in (-1, 1):
        wall_cy = sy * (BULKHEAD_Y_IN + BULKHEAD_THICK / 2.0)  # ±39.25 mm
        wall = box_at(bh_lx, BULKHEAD_THICK, bh_h, bh_cx, wall_cy, bh_cz)
        # Fillet/rib foot along inside base for stiffness without intruding into 4xAA bay (|Y|=32.5)
        foot_rib = box_at(bh_lx, 3.0, 4.0, bh_cx, sy * (BULKHEAD_Y_IN - 1.5), BASE_Z_TOP + 2.0)
        # Outer front & rear TT gearbox alignment stops (outside TT body X=-14.8..+55.2, clear of front pillars |Y|=46.5..55.5)
        stop_front = box_at(2.5, 4.0, 8.0, X_AXLE + TT_FRONT_FROM_AXLE + 1.6, sy * (BULKHEAD_Y_OUT + 2.0), BASE_Z_TOP + 4.0)
        stop_rear = box_at(2.5, 14.0, 8.0, X_AXLE - TT_REAR_FROM_AXLE - 1.6, sy * (BULKHEAD_Y_OUT + 7.0), BASE_Z_TOP + 4.0)
        base = base.union(wall).union(foot_rib).union(stop_front).union(stop_rear)

        # Slotted M3 mounting holes (19.7 mm behind axle, ±8.75 mm vertical)
        mx = X_AXLE - TT_MOUNT_X_BEHIND  # 24.3 mm
        for sz in (-1, 1):
            mz = Z_AXLE + sz * (TT_MOUNT_Z_SEP / 2.0)
            base = base.cut(slot_y(5.0, M3_CLEAR, 10.0, mx, wall_cy, mz))

        # Ø4.6 mm alignment boss hole (11.0 mm behind axle)
        base = base.cut(cyl_y(4.6, 10.0, X_AXLE - TT_BOSS_X_BEHIND, wall_cy, Z_AXLE))
        # Ø10.0 mm inner dual-shaft stub clearance hole (at axle)
        base = base.cut(cyl_y(10.0, 10.0, X_AXLE, wall_cy, Z_AXLE))
        # Weight-saving window in rear half of motor bulkhead
        base = base.cut(slot_y(20.0, 12.0, 10.0, X_AXLE - 40.0, wall_cy, Z_AXLE))
        # Outer motor zip-tie retention slots in baseplate (under TT motor)
        for zx in (X_AXLE - 38.0, X_AXLE - 6.0):
            base = base.cut(box_at(6.0, 3.2, BASE_THICK + 2.0, zx, sy * 54.0, cz))

    # The wider bank crosses above the rear edge of the AA case.
    # Two transverse saddles are joined by the centre web of the base.
    lip_h = 5.5
    lip_cz = BASE_Z_TOP + lip_h / 2
    for x in (-72.5,-36.5):
        base = base.union(box_at(3.2, 77, PB_FLOOR-BASE_Z_TOP, x,0,(PB_FLOOR+BASE_Z_TOP)/2))
    # Back stop and two front stops keep the case away from motor stubs.
    base = base.union(box_at(2,62,lip_h,-32,0,lip_cz))
    # Front 4xAA stop tabs (leave center open for wires)
    for sy in (-1, 1):
        base = base.union(box_at(2.5, 16.0, lip_h, 40.5, sy * 20.0, lip_cz))
    # Rear USB power bank stop rib (keeps bank clear of rear deck pillars at X=-89.5)
    base = base.union(box_at(2.5, 76.0, lip_h + 2.0, -86.5, 0.0, BASE_Z_TOP + (lip_h + 2.0) / 2.0))

    # Battery Velcro / zip-tie strap slots (4xAA pack + USB power bank)
    for sx in (-6.0, 22.0):
        for sy in (-1, 1):
            base = base.cut(box_at(16.0, 3.2, BASE_THICK + 2.0, sx, sy * 33.5, cz))
    # Route two hook-and-loop bands under the bank through these saddle slots.
    for sx in (-72.5,-36.5):
        for sy in (-27.0,27.0):
            base=base.cut(box_at(6,12,4,sx,sy,PB_FLOOR-6))

    # Weight-saving floor truss cutouts (stay clear of caster mount, ribs, and bolt zones)
    # Rear USB power bank floor vents (X = -70..-32)
    for sy in (-1, 1):
        base = base.cut(slot_z(34.0, 22.0, BASE_THICK + 2.0, -52.0, sy * 22.0, cz))
        base = base.cut(slot_z(34.0, 12.0, BASE_THICK + 2.0, -52.0, sy * 46.0, cz))
    # Center 4xAA floor vents (X = -10..+30)
    for sy in (-1, 1):
        base = base.cut(slot_z(36.0, 18.0, BASE_THICK + 2.0, 10.0, sy * 16.0, cz))
    # Outer TT motor floor cutouts (keeps motor side edges supported while saving PLA)
    for sy in (-1, 1):
        base = base.cut(slot_z(44.0, 10.0, BASE_THICK + 2.0, 16.0, sy * 49.0, cz))

    # 4x M3 deck pillar mounting holes
    for px, py in PILLAR_POSITIONS:
        base = base.cut(cyl_z(M3_CLEAR, BASE_THICK + 4.0, px, py, cz))

    # Rear caster mounting slots (nominal 29.0 mm spacing along Y at X = -78.0, slotted 25..33 mm)
    for sy in (-1, 1):
        base = base.cut(slot_z(M3_CLEAR, 8.0, BASE_THICK + 4.0, X_CASTER, sy * (CASTER_HOLE_SEP / 2.0), cz))

    # Front scoop_mount M3 bolt holes (4x M3: rear pair X=51.5, Y=±20; front pair X=65.0, Y=-2,+16 clear of Lift MG90S)
    for mx, my in [(51.5, -20.0), (51.5, 20.0), (65.0, -2.0), (65.0, 18.0)]:
        base = base.cut(cyl_z(M3_CLEAR, BASE_THICK + 4.0, mx, my, cz))

    return base


def build_electronics_deck() -> cq.Workplane:
    """Upper electronics deck mounting Raspberry Pi 3, PCA9685, DRV8833, and sensor mast."""
    lx = DECK_X_MAX - DECK_X_MIN         # 162.0 mm
    cx = (DECK_X_MAX + DECK_X_MIN) / 2.0 # -13.0 mm
    cz = DECK_Z_BOT + DECK_THICK / 2.0   # 61.5 mm

    deck = (
        cq.Workplane("XY")
        .rect(lx, 2.0 * DECK_Y_HALF)
        .extrude(DECK_THICK)
        .translate((cx, 0.0, DECK_Z_BOT))
        .edges("|Z")
        .chamfer(4.0)
    )

    # Front relief notches at |Y| = 29..41, X > 58 so upper 4-bar links BD have generous clearance
    for sy in (-1, 1):
        deck = deck.cut(box_at(14.0, 13.0, DECK_THICK + 4.0, 64.0, sy * 35.5, cz))

    # --- Raspberry Pi 3 standoffs (85 x 56 mm, holes 58 x 49 mm) ---
    # Oriented: 56 mm along X (-84..-28), 85 mm along Y (-42.5..+42.5)
    # Non-USB end at Y = -42.5 -> holes at Y = -42.5 + 3.5 = -39.0 and -39.0 + 58.0 = +19.0
    # X edges at -84.0 and -28.0 -> holes inset 3.5 mm -> X = -80.5 and -31.5 (span = 49.0 mm!)
    pi_holes = [
        (PI_X_MIN + 3.5, -PI_Y_HALF + 3.5),
        (PI_X_MIN + 3.5, -PI_Y_HALF + 3.5 + 58.0),
        (PI_X_MAX - 3.5, -PI_Y_HALF + 3.5),
        (PI_X_MAX - 3.5, -PI_Y_HALF + 3.5 + 58.0),
    ]
    for hx, hy in pi_holes:
        deck = deck.union(cyl_z(6.4, PI_STANDOFF_H, hx, hy, DECK_Z_TOP + PI_STANDOFF_H / 2.0))
        deck = deck.cut(cyl_z(M25_CLEAR, DECK_THICK + PI_STANDOFF_H + 4.0, hx, hy, DECK_Z_TOP))

    # Cooling & weight-saving grid beneath Raspberry Pi 3
    for gx in (-68.0, -56.0, -44.0):
        deck = deck.cut(slot_z(7.0, 48.0, DECK_THICK + 4.0, gx, -8.0, cz))

    # --- PCA9685 standoffs (62.5 x 25.4 mm, holes 55.88 x 19.05 mm) ---
    for sx in (-1, 1):
        for sy in (-1, 1):
            hx = PCA_X_CENTER + sx * (PCA_HOLE_X / 2.0)
            hy = PCA_Y_CENTER + sy * (PCA_HOLE_Y / 2.0)
            deck = deck.union(cyl_z(6.0, PCA_STANDOFF_H, hx, hy, DECK_Z_TOP + PCA_STANDOFF_H / 2.0))
            deck = deck.cut(cyl_z(M25_CLEAR, DECK_THICK + PCA_STANDOFF_H + 4.0, hx, hy, DECK_Z_TOP))

    # --- DRV8833 universal mounting bay (center at X=26, Y=0) ---
    # Raised 2.5 mm perimeter corner stops + universal M2.5 slots + zip-tie slots + vent
    for sx in (-1, 1):
        for sy in (-1, 1):
            deck = deck.union(
                box_at(5.0, 2.2, 2.5, DRV_X_CENTER + sx * 11.5, DRV_Y_CENTER + sy * 13.5, DECK_Z_TOP + 1.25)
            )
            deck = deck.union(
                box_at(2.2, 5.0, 2.5, DRV_X_CENTER + sx * 14.0, DRV_Y_CENTER + sy * 11.0, DECK_Z_TOP + 1.25)
            )
    # Universal M2.5 mounting slots (fit Pololu 12.7x20.3, Adafruit 18x26, generic 18x16 boards)
    for sy in (-1, 1):
        deck = deck.cut(slot_z(16.0, M25_CLEAR, DECK_THICK + 4.0, DRV_X_CENTER, sy * 8.5, cz))
    # Central cooling vent + zip-tie slots flanking DRV8833
    deck = deck.cut(slot_z(10.0, 10.0, DECK_THICK + 4.0, DRV_X_CENTER, 0.0, cz))
    for sx in (-1, 1):
        deck = deck.cut(box_at(3.0, 14.0, DECK_THICK + 4.0, DRV_X_CENTER + sx * 15.5, 0.0, cz))

    # Dedicated wire routing pass-through slots
    # 1. Rear power bank -> Pi 3 micro-USB cable notch at rear edge
    deck = deck.cut(slot_z(10.0, 14.0, DECK_THICK + 4.0, -90.0, 0.0, cz))
    # 2. 4xAA NiMH -> PCA9685 / DRV8833 central power slot (between Pi and PCA9685)
    deck = deck.cut(slot_z(8.0, 26.0, DECK_THICK + 4.0, -22.5, 0.0, cz))
    # 3. Left & right TT motor wire slots (beside DRV8833)
    for sy in (-1, 1):
        deck = deck.cut(slot_z(18.0, 8.0, DECK_THICK + 4.0, 26.0, sy * 36.0, cz))
    # 4. Front MG90S servo wire slot (just ahead of DRV8833, between mast legs)
    deck = deck.cut(slot_z(8.0, 20.0, DECK_THICK + 4.0, 46.0, 0.0, cz))

    # 4x M3 deck pillar mounting holes
    for px, py in PILLAR_POSITIONS:
        deck = deck.cut(cyl_z(M3_CLEAR, DECK_THICK + 4.0, px, py, cz))

    # 4x M3 sensor mast mounting holes (X = 48, 60; Y = ±24..±42 -> use X=48, 56; Y=±36? Wait: keep clear of front notch at |Y|=29..41, X>58!)
    # Place sensor mast feet at X = 48.0 & 56.0, Y = ±24.0 (wait: center DRV ends at X=40, notch starts at X=58!)
    # Even cleaner: mast feet at X = 50.0 & 60.0, Y = ±20.0 (40 mm wide span, clears front notch at |Y|=29..41 AND clears front pillars at |Y|=50!)
    for mx in (50.0, 62.0):
        for my in (-22.0, 22.0):
            deck = deck.cut(cyl_z(M3_CLEAR, DECK_THICK + 4.0, mx, my, cz))

    return deck


def build_deck_pillar() -> cq.Workplane:
    """Single 39.0 mm M3 deck standoff column (print x4). Uses M3x50 mm through-bolts."""
    # Printed vertically on XY plane: Z = 0..PILLAR_H
    p = (
        cq.Workplane("XY")
        .polygon(8, 8.6)
        .extrude(PILLAR_H)
    )
    # Flared load-spreading end pads (bottom & top 3 mm; Ø9.0 mm fits cleanly at X=-89.5 / +62.5)
    bot_pad = cq.Workplane("XY").circle(4.5).extrude(3.0)
    top_pad = cq.Workplane("XY").circle(4.5).extrude(3.0).translate((0, 0, PILLAR_H - 3.0))
    p = p.union(bot_pad).union(top_pad)
    p = p.cut(cyl_z(M3_CLEAR, PILLAR_H + 4.0, 0, 0, PILLAR_H / 2.0))
    return p


def build_skid_caster() -> cq.Workplane:
    """Low-friction printable rear dome skid caster calibrated to exact 18.0 mm ride height.
    Matches standard 16 mm ball caster 29.0 mm M3 hole spacing so builders can swap anytime.
    Built in assembly coords (top face at Z = BASE_Z_BOT = 18.0, dome tip at Z = 0.0).
    """
    flange_t = 4.0
    # Mounting flange (44 mm along Y x 18 mm along X x 4 mm thick) at Z = 14.0..18.0
    flange = (
        cq.Workplane("XY")
        .slot2D(44.0, 18.0)
        .extrude(flange_t)
        .rotate((0, 0, 0), (0, 0, 1), 90.0)
        .translate((X_CASTER, 0.0, BASE_Z_BOT - flange_t))
    )
    # Smooth low-friction rounded dome + pedestal (filleted cylinder avoids revolve pole seam
    # and prints cleanly without a fragile pointy tip on FDM). Contacts floor at Z = 0.0 mm.
    dome_r = 8.0
    dome_pedestal = (
        cq.Workplane("XY")
        .circle(dome_r)
        .extrude(BASE_Z_BOT - 1.0)
        .edges("<Z")
        .fillet(6.8)
        .translate((X_CASTER, 0.0, 0.0))
    )
    caster = flange.union(dome_pedestal)

    # 2x M3 mounting holes spaced 29.0 mm apart along Y
    for sy in (-1, 1):
        caster = caster.cut(
            cyl_z(M3_CLEAR, flange_t + 6.0, X_CASTER, sy * (CASTER_HOLE_SEP / 2.0), BASE_Z_BOT - flange_t / 2.0)
        )
    return caster


def build_scoop_mount() -> cq.Workplane:
    """Front scoop servo & 4-bar clevis mount bolting to chassis_base (X=50..76).
    Right wall (-Y) houses the Lift MG90S servo (spline outward at Pivot A);
    Left wall (+Y) provides coaxial passive M3 pivot at A;
    Both walls provide passive M3 upper pivots at B.
    """
    # Base mounting plate sitting on chassis_base top (Z = 21.0..24.5)
    foot_t = 3.5
    foot = box_at(22.0, 2.0 * MOUNT_Y_OUT, foot_t, 59.5, 0.0, BASE_Z_TOP + foot_t / 2.0)

    # Side clevis cheek profile in XZ plane: covers base (X=49..74, Z=21..35),
    # Lift MG90S housing (X=50..76, Z=21..36), and upper pivot B=(64, 51)
    cheek_pts = [
        (48.5, BASE_Z_TOP),
        (76.0, BASE_Z_TOP),
        (76.0, 35.5),
        (70.0, 56.5),
        (58.0, 56.5),
        (48.5, 36.0),
    ]
    wall_t = MOUNT_Y_OUT - MOUNT_Y_IN  # 3.5 mm
    left_cheek = (
        cq.Workplane("XZ")
        .polyline(cheek_pts)
        .close()
        .extrude(-wall_t)  # extrude along +Y? Wait: XZ plane normal is -Y in CadQuery!
    )
    # Let's place cheeks explicitly by measuring bounding box in Y to avoid any normal-sign ambiguity
    bb = left_cheek.val().BoundingBox()
    cheek_proto = left_cheek.translate((0, -bb.ymin, 0))  # now spans Y = 0..wall_t

    right_wall = cheek_proto.translate((0, -MOUNT_Y_OUT, 0))  # Y = -32.5..-29.0
    left_wall = cheek_proto.translate((0, MOUNT_Y_IN, 0))     # Y = +29.0..+32.5

    # Upper cross-brace stiffener connecting left & right cheeks behind pivot B (clears MG90S body!)
    # MG90S body occupies Z=21.7..34.3, X=55..78 on right side -> place brace at X=54..60, Z=46..54
    brace = box_at(6.0, 2.0 * MOUNT_Y_IN + 2.0, 8.0, 56.5, 0.0, 50.0)

    # Integral 1.0 mm standoff bosses at passive pivot bores
    boss_b_l = cyl_y(9.0, 1.0, PIVOT_B[0], MOUNT_Y_OUT + 0.5, PIVOT_B[1])
    boss_b_r = cyl_y(9.0, 1.0, PIVOT_B[0], -(MOUNT_Y_OUT + 0.5), PIVOT_B[1])
    # Left lower pivot A boss reaches out to Y = +39.0 mm (meets left lift arm at Y=39.5..45.0 with 0.5 mm washer/gap!)
    boss_a_l = cyl_y(10.0, LOWER_ARM_Y_IN - MOUNT_Y_OUT - 0.5, PIVOT_A[0],
                     (MOUNT_Y_OUT + LOWER_ARM_Y_IN - 0.5) / 2.0, PIVOT_A[1])

    mount = foot.union(right_wall).union(left_wall).union(brace).union(boss_b_l).union(boss_b_r).union(boss_a_l)

    # --- Right wall (-Y): Lift MG90S servo pocket centered on Pivot A = (72.0, 28.0) ---
    # Servo cable end points -X (into chassis); spline offset +5.5 mm from body center -> body center at X = 72.0 - 5.5 = 66.5
    servo_cx = PIVOT_A[0] - MG90S_SPLINE_OFF  # 66.5 mm
    servo_cz = PIVOT_A[1]                     # 28.0 mm
    wall_r_cy = -(MOUNT_Y_IN + wall_t / 2.0)  # -30.75 mm
    # Rectangular body cutout through right cheek
    mount = mount.cut(box_at(MG90S_CUT_L, 12.0, MG90S_CUT_W, servo_cx, wall_r_cy, servo_cz))
    # Clearance relief in base foot directly beneath Lift MG90S body (Y = -29..-6.5, X = 54.5..76)
    mount = mount.cut(box_at(24.0, 23.0, foot_t + 4.0, 66.5, -18.0, BASE_Z_TOP + foot_t / 2.0))
    # Rear cable exit relief notch
    mount = mount.cut(box_at(5.0, 12.0, 5.0, servo_cx - MG90S_CUT_L / 2.0 - 1.5, wall_r_cy, servo_cz))
    # 2x M2 flange mounting holes spaced 27.5 mm along X (centered on servo body center)
    for sx in (-1, 1):
        mount = mount.cut(cyl_y(M2_CLEAR, 12.0, servo_cx + sx * (MG90S_HOLE_SEP / 2.0), wall_r_cy, servo_cz))

    # --- Left lower pivot A: coaxial M3 passive bore ---
    mount = mount.cut(cyl_y(M3_PIVOT, 20.0, PIVOT_A[0], MOUNT_Y_OUT, PIVOT_A[1]))

    # --- Both upper pivots B: M3 passive bores ---
    for sy in (-1, 1):
        mount = mount.cut(cyl_y(M3_PIVOT, 14.0, PIVOT_B[0], sy * MOUNT_Y_OUT, PIVOT_B[1]))

    # --- 4x M3 base mounting holes (matching chassis_base, clear of Lift MG90S body) ---
    for mx, my in [(51.5, -20.0), (51.5, 20.0), (65.0, -2.0), (65.0, 18.0)]:
        mount = mount.cut(cyl_z(M3_CLEAR, foot_t + 4.0, mx, my, BASE_Z_TOP + foot_t / 2.0))

    # Weight-saving slot on left side of foot plate
    mount = mount.cut(slot_z(12.0, 10.0, foot_t + 4.0, 58.5, 8.0, BASE_Z_TOP + foot_t / 2.0))

    return mount


def build_lift_arm_right() -> cq.Workplane:
    """Right lower driven lift arm (AC, L1=36.0 mm) with recessed MG90S single-arm horn pocket.
    Built flat in XY plane (pivot A at (0,0), pivot C at (+L1, 0), Z = -t/2..+t/2).
    """
    t = LOWER_ARM_THICK  # 5.5 mm
    # Tapered dogbone arm: Ø14 mm hub at A, Ø10 mm boss at C
    hub_a = cq.Workplane("XY").circle(7.2).extrude(t / 2.0, both=True)
    hub_c = cq.Workplane("XY").circle(5.5).extrude(t / 2.0, both=True).translate((L1_LOWER, 0, 0))
    pts = [
        (0.0, -7.0),
        (L1_LOWER, -5.2),
        (L1_LOWER,  5.2),
        (0.0,  7.0),
    ]
    bar = cq.Workplane("XY").polyline(pts).close().extrude(t / 2.0, both=True)
    arm = hub_a.union(hub_c).union(bar)

    # Cut MG90S horn pocket on +Z face (faces INWARD toward servo spline when mounted on right side!)
    arm = arm.cut(horn_pocket_cutout_z(HORN_POCKET_DEPTH, t))

    # Pivot C bore (M3)
    arm = arm.cut(cyl_z(M3_PIVOT, t + 4.0, L1_LOWER, 0, 0))
    # Lightening slot in outer half of arm (between horn tip at 16 mm and pivot C at 36 mm)
    arm = arm.cut(slot_z(9.0, 4.0, t + 4.0, 24.5, 0, 0))
    return arm


def build_lift_arm_left() -> cq.Workplane:
    """Left lower passive lift arm (AC, L1=36.0 mm), coaxial twin to lift_arm_right."""
    t = LOWER_ARM_THICK
    hub_a = cq.Workplane("XY").circle(6.2).extrude(t / 2.0, both=True)
    hub_c = cq.Workplane("XY").circle(5.5).extrude(t / 2.0, both=True).translate((L1_LOWER, 0, 0))
    pts = [
        (0.0, -5.8),
        (L1_LOWER, -5.2),
        (L1_LOWER,  5.2),
        (0.0,  5.8),
    ]
    bar = cq.Workplane("XY").polyline(pts).close().extrude(t / 2.0, both=True)
    arm = hub_a.union(hub_c).union(bar)
    arm = arm.cut(cyl_z(M3_PIVOT, t + 4.0, 0, 0, 0))
    arm = arm.cut(cyl_z(M3_PIVOT, t + 4.0, L1_LOWER, 0, 0))
    arm = arm.cut(slot_z(18.0, 4.2, t + 4.0, L1_LOWER / 2.0, 0, 0))
    return arm


def build_upper_link() -> cq.Workplane:
    """Passive upper 4-bar link (BD, L2=45.3 mm, print x2). Built flat in XY plane."""
    t = UPPER_LINK_THICK  # 4.0 mm
    link = (
        cq.Workplane("XY")
        .slot2D(L2_UPPER + 9.6, 9.6)
        .extrude(t / 2.0, both=True)
        .translate((L2_UPPER / 2.0, 0, 0))
    )
    link = link.cut(cyl_z(M3_PIVOT, t + 4.0, 0, 0, 0))
    link = link.cut(cyl_z(M3_PIVOT, t + 4.0, L2_UPPER, 0, 0))
    link = link.cut(slot_z(24.0, 3.6, t + 4.0, L2_UPPER / 2.0, 0, 0))
    return link


def build_scoop_bucket() -> cq.Workplane:
    """Scoop bucket for 25-35 mm paper balls in scoop-local coordinates:
    Origin (0, 0, 0) = pivot C axis height at inner back wall;
    Floor bottom at z = SCOOP_FLOOR_Z_OFF (-2.5 mm), floor top at z = -0.3 mm.
    Includes beveled dustpan lip, flared front cheeks, stepped C & D clevis bosses,
    left Flap MG90S servo pod, and right coaxial passive M3 flap pivot ear.
    """
    y_in = SCOOP_IN_Y_HALF               # 28.0 mm
    w = SCOOP_WALL                       # 2.5 mm
    y_out = y_in + w                     # 30.5 mm
    z_bot = SCOOP_FLOOR_Z_OFF            # -2.5 mm
    ft = SCOOP_FLOOR_T                   # 2.2 mm
    z_top = z_bot + SCOOP_WALL_H         # +29.5 mm

    # Floor plate (x = -w .. SCOOP_DEPTH - 5.0) + beveled front dustpan lip (x = 37..42)
    floor_main = box_at(SCOOP_DEPTH - 5.0 + w, 2.0 * y_out, ft, (SCOOP_DEPTH - 5.0 - w) / 2.0, 0.0, z_bot + ft / 2.0)
    # Beveled dustpan nose: slopes down to 0.6 mm tip thickness at x = SCOOP_DEPTH (42 mm)
    lip_pts = [
        (SCOOP_DEPTH - 5.0, z_bot),
        (SCOOP_DEPTH,       z_bot),
        (SCOOP_DEPTH,       z_bot + 0.65),
        (SCOOP_DEPTH - 5.0, z_bot + ft),
    ]
    lip = cq.Workplane("XZ").polyline(lip_pts).close().extrude(y_out, both=True)

    # Back wall (x = -w .. 0, z = z_bot .. z_top)
    back_wall = box_at(w, 2.0 * y_out, SCOOP_WALL_H, -w / 2.0, 0.0, z_bot + SCOOP_WALL_H / 2.0)

    # Side walls (profiled with sloped front entry & raised ear around flap pivot at x=25.5, z=31.5)
    side_pts = [
        (-w, z_bot),
        (SCOOP_DEPTH - 4.0, z_bot),
        (SCOOP_DEPTH - 4.0, z_bot + 16.0),
        (33.0, z_top + 8.0),
        (17.0, z_top + 8.0),
        (7.0,  z_top),
        (-w,   z_top),
    ]
    side_proto = cq.Workplane("XZ").polyline(side_pts).close().extrude(w / 2.0, both=True)
    left_side = side_proto.translate((0, y_in + w / 2.0, 0))
    right_side = side_proto.translate((0, -(y_in + w / 2.0), 0))

    # Gentle flared front funnel cheeks (expand mouth from 56 mm to 66 mm over front 8 mm)
    funnel = cq.Workplane("XY")
    for sy in (-1, 1):
        cheek_pts = [
            (SCOOP_DEPTH - 7.0, sy * y_in),
            (SCOOP_DEPTH + 1.0, sy * (y_in + 4.5)),
            (SCOOP_DEPTH + 1.0, sy * (y_in + 4.5 + w)),
            (SCOOP_DEPTH - 7.0, sy * y_out),
        ]
        f_cheek = cq.Workplane("XY").polyline(cheek_pts).close().extrude(14.0).translate((0, 0, z_bot))
        funnel = f_cheek if sy == -1 else funnel.union(f_cheek)

    bucket = floor_main.union(lip).union(back_wall).union(left_side).union(right_side).union(funnel)

    # --- Stepped rear pivot clevis bosses for 4-bar pivots C (0, 0) and D (0, H_CD) ---
    # Boss C reaches out from |Y|=30.5 to |Y|=39.0 (meets lower arms at 39.5..45.0 with 0.5 mm clearance)
    # Boss D reaches out from |Y|=30.5 to |Y|=33.0 (meets upper links at 33.5..37.5 with 0.5 mm clearance)
    c_boss_len = (LOWER_ARM_Y_IN - 0.5) - y_out   # 8.5 mm
    d_boss_len = (UPPER_LINK_Y_IN - 0.5) - y_out  # 2.5 mm
    for sy in (-1, 1):
        # Support-free 45-deg trapezoidal gusset under boss C extending from floor up to boss
        c_cy = sy * (y_out + c_boss_len / 2.0)
        d_cy = sy * (y_out + d_boss_len / 2.0)
        # Rear extension tab around C & D
        tab = box_at(10.0, w, H_CD + 11.0, -w / 2.0, sy * (y_in + w / 2.0), H_CD / 2.0)
        # Boss C with 45-deg underside support ramp (prints flat floor-down with zero supports!)
        boss_c = cyl_y(9.6, c_boss_len + 1.0, 0.0, c_cy - sy * 0.5, 0.0)
        # Keep bottom of boss C flush with floor bottom z_bot = -2.5 mm so it sits flat on print bed!
        boss_c_base = box_at(9.6, c_boss_len + 1.0, 2.5, 0.0, c_cy - sy * 0.5, z_bot + 1.25)
        # Boss D
        boss_d = cyl_y(8.8, d_boss_len + 1.0, 0.0, d_cy - sy * 0.5, H_CD)
        bucket = bucket.union(tab).union(boss_c).union(boss_c_base).union(boss_d)

    # Trim anything below z_bot (keeps print bed face dead flat!)
    bucket = bucket.cut(box_at(120.0, 120.0, 20.0, 15.0, 0.0, z_bot - 10.0))

    # --- Left wall (+Y): Retaining Flap MG90S mounting pod ---
    # Centered on flap pivot (FLAP_PIVOT_XS=22, FLAP_PIVOT_ZS=30), cable end points -X toward rover!
    # Servo body center at x_s = 22.0 - 5.5 = 16.5 mm, z_s = 30.0 mm.
    # Pad offset outward by 5.5 mm (Y = 30.5..36.0) so spline pokes inward to Y = +26.5 mm,
    # keeping ball interior clear while giving room for retaining flap left arm at Y = +24.0..+27.5!
    flap_servo_cx = FLAP_PIVOT_XS - MG90S_SPLINE_OFF  # 20.0 mm
    flap_servo_cz = FLAP_PIVOT_ZS                     # 31.5 mm
    pod_y_out = y_out + 5.5                           # 36.0 mm
    pod_h = 16.5                                      # z = 23.25..39.75 mm
    pod_lx = 32.0                                     # x = 4.0..36.0 mm (clears upper link at D=(0,18))
    pod = box_at(pod_lx, 8.0, pod_h, flap_servo_cx, y_out + 1.5, flap_servo_cz)
    # 45-degree chamfer gusset underneath pod (starts at x=6.0 so upper link D has generous clearance)
    gusset_pts = [
        (y_out - 0.5, flap_servo_cz - pod_h / 2.0 - 5.5),
        (pod_y_out - 0.5, flap_servo_cz - pod_h / 2.0),
        (y_out - 0.5, flap_servo_cz - pod_h / 2.0),
    ]
    gusset = (
        cq.Workplane("YZ")
        .polyline(gusset_pts)
        .close()
        .extrude(pod_lx - 2.0)
        .translate((flap_servo_cx - pod_lx / 2.0 + 2.0, 0, 0))
    )
    bucket = bucket.union(pod).union(gusset)

    # Cut MG90S body cutout + rear cable relief + 2x M2 flange holes through left pod
    bucket = bucket.cut(box_at(MG90S_CUT_L, 16.0, MG90S_CUT_W, flap_servo_cx, y_out + 2.0, flap_servo_cz))
    bucket = bucket.cut(box_at(5.0, 16.0, 5.0, flap_servo_cx - MG90S_CUT_L / 2.0 - 1.5, y_out + 2.0, flap_servo_cz))
    for sx in (-1, 1):
        bucket = bucket.cut(
            cyl_y(M2_CLEAR, 16.0, flap_servo_cx + sx * (MG90S_HOLE_SEP / 2.0), y_out + 2.0, flap_servo_cz)
        )

    # --- Right wall (-Y): Coaxial passive M3 pivot hole for retaining flap ---
    bucket = bucket.cut(cyl_y(M3_PIVOT, 12.0, FLAP_PIVOT_XS, -y_out, FLAP_PIVOT_ZS))

    # --- Pivot C & D M3 through-holes ---
    for sy in (-1, 1):
        bucket = bucket.cut(cyl_y(M3_PIVOT, 18.0, 0.0, sy * (y_out + 4.0), 0.0))
        bucket = bucket.cut(cyl_y(M3_PIVOT, 14.0, 0.0, sy * (y_out + 2.0), H_CD))

    # Weight-saving slots in floor & back wall (keeps balls from sticking & saves PLA)
    for sy in (-14.0, 0.0, 14.0):
        bucket = bucket.cut(slot_z(20.0, 6.0, ft + 4.0, 18.0, sy, z_bot + ft / 2.0))
    for sy in (-14.0, 14.0):
        bucket = bucket.cut(
            cq.Workplane("YZ")
            .slot2D(12.0, 10.0)
            .extrude(8.0, both=True)
            .translate((-w / 2.0, sy, 13.0))
        )

    return bucket


def build_retaining_flap() -> cq.Workplane:
    """U-shaped MG90S retaining flap gate in flap-local coordinates:
    Pivot axis along Y at (0, Y, 0); arms extend along +X to R = FLAP_RADIUS (26.0 mm).
    Left arm (+Y, Y = +23.2..+27.2 mm) includes recessed MG90S horn pocket on +Y outer face;
    Right arm (-Y, Y = -27.2..-23.8 mm) has coaxial M3 passive pivot bore.
    Front crossbar spans Y = -27.2..+27.2 mm with 3 gentle retention fingers.
    """
    y_outer = SCOOP_IN_Y_HALF - 0.8  # 27.2 mm (0.8 mm clearance per side inside 56 mm scoop)
    arm_l_t = 4.2                    # Left arm thickness (hosts 2.0 mm horn pocket)
    arm_r_t = 3.4                    # Right arm thickness
    bar_w = 5.5                      # Crossbar height along Z
    bar_t = 3.6                      # Crossbar thickness along X

    # Left arm (driven by Flap MG90S; centered at Y = y_outer - arm_l_t/2)
    # Build in XZ plane then translate to Y
    left_hub = cyl_y(13.0, arm_l_t, 0.0, y_outer - arm_l_t / 2.0, 0.0)
    left_arm_pts = [
        (0.0, -6.2),
        (FLAP_RADIUS + bar_t / 2.0, -bar_w / 2.0),
        (FLAP_RADIUS + bar_t / 2.0,  bar_w / 2.0),
        (0.0,  6.2),
    ]
    left_arm_raw = cq.Workplane("XZ").polyline(left_arm_pts).close().extrude(arm_l_t / 2.0, both=True)
    left_arm = left_hub.union(left_arm_raw.translate((0, y_outer - arm_l_t / 2.0, 0)))

    # Right arm (passive M3 pivot)
    right_hub = cyl_y(10.0, arm_r_t, 0.0, -(y_outer - arm_r_t / 2.0), 0.0)
    right_arm_pts = [
        (0.0, -4.8),
        (FLAP_RADIUS + bar_t / 2.0, -bar_w / 2.0),
        (FLAP_RADIUS + bar_t / 2.0,  bar_w / 2.0),
        (0.0,  4.8),
    ]
    right_arm_raw = cq.Workplane("XZ").polyline(right_arm_pts).close().extrude(arm_r_t / 2.0, both=True)
    right_arm = right_hub.union(right_arm_raw.translate((0, -(y_outer - arm_r_t / 2.0), 0)))

    # Front crossbar joining left & right arms at X = FLAP_RADIUS
    crossbar = box_at(bar_t, 2.0 * y_outer, bar_w, FLAP_RADIUS, 0.0, 0.0)

    # 3 gentle retention fingers curving slightly inward (-Z) so even a 25 mm ball cannot slip under
    fingers = None
    for fy in (-14.0, 0.0, 14.0):
        f = box_at(bar_t, 5.0, 7.5, FLAP_RADIUS, fy, -bar_w / 2.0 - 2.5)
        fingers = f if fingers is None else fingers.union(f)

    flap = left_arm.union(right_arm).union(crossbar).union(fingers)

    # Cut MG90S horn pocket on OUTER (+Y) face of left arm!
    # Build horn pocket in XY (cut from +Z), then rotate -90 deg around X so +Z -> +Y!
    pocket = horn_pocket_cutout_z(HORN_POCKET_DEPTH, arm_l_t)
    pocket = pocket.rotate((0, 0, 0), (1, 0, 0), -90.0)
    pocket = pocket.translate((0, y_outer - arm_l_t / 2.0, 0))
    flap = flap.cut(pocket)

    # Cut passive M3 pivot hole in right arm
    flap = flap.cut(cyl_y(M3_PIVOT, 12.0, 0.0, -(y_outer - arm_r_t / 2.0), 0.0))

    return flap


def build_sensor_mast() -> cq.Workplane:
    """Front sensor bridge mounting VL53L0X ToF sensor (tilted -10 deg over scoop)
    and top USB webcam shelf (clip-on lip + 1/4"-20 tripod hole + M3 slots).
    Prints UPSIDE DOWN (top webcam shelf flat on bed) with zero supports!
    """
    z0 = DECK_Z_TOP                     # 63.0 mm
    z_shelf_bot = WEBCAM_Z_BOT          # 114.0 mm
    z_shelf_top = z_shelf_bot + WEBCAM_THICK  # 118.0 mm

    # Top webcam shelf: 52 mm wide (Y=-26..+26) x 26 mm deep (X=44..70) x 4 mm thick
    shelf_cx = 57.0
    shelf = box_at(26.0, 52.0, WEBCAM_THICK, shelf_cx, 0.0, z_shelf_bot + WEBCAM_THICK / 2.0)
    # Front 2.5 mm retention lip (on top? Wait: prints upside-down -> make lip on top edge at X=68..70?
    # Better: keep top face completely flat at Z=118.0 mm so upside-down print sits 100% flat on bed!
    # Add two subtle underside/side clamp stops instead, and 1/4"-20 + M3 slots on the flat shelf.)
    # Twin A-frame legs rising from feet (X=45..66, Y=±22, Z=63) up to shelf (X=46..66, Y=±22, Z=114)
    leg_t = 5.0
    leg_pts = [
        (45.0, z0),
        (66.0, z0),
        (66.0, z0 + 6.0),
        (63.0, z_shelf_bot + 1.0),
        (47.0, z_shelf_bot + 1.0),
        (45.0, z0 + 6.0),
    ]
    leg_proto = cq.Workplane("XZ").polyline(leg_pts).close().extrude(leg_t / 2.0, both=True)
    left_leg = leg_proto.translate((0,  22.0, 0))
    right_leg = leg_proto.translate((0, -22.0, 0))

    # Mounting feet pads at Z = 63.0..67.5 (bolted to electronics_deck at X=50, 62; Y=±22)
    foot_l = box_at(22.0, 12.0, 4.5, 56.0,  22.0, z0 + 2.25)
    foot_r = box_at(22.0, 12.0, 4.5, 56.0, -22.0, z0 + 2.25)

    # VL53L0X angled crossbar faceplate centered at (VL53_X=60, Y=0, VL53_Z=96), tilted -10 deg
    # Connects left & right legs rigidly AND provides universal VL53L0X mounting!
    # Keep faceplate spanning Y = -22..+22 (44 mm), height 16 mm, thickness 4.0 mm
    faceplate = (
        cq.Workplane("YZ")
        .rect(48.0, 16.0)
        .extrude(4.5, both=True)
        .rotate((0, 0, 0), (0, 1, 0), -VL53_TILT_DEG)  # +10 deg around Y tilts +X normal downward by 10 deg!
        .translate((VL53_X, 0.0, VL53_Z))
    )
    # Gusset connecting faceplate top cleanly into shelf underside (support-free when printed upside down!)
    top_gusset = box_at(10.0, 48.0, 11.0, 58.0, 0.0, z_shelf_bot - 5.0)

    mast = shelf.union(left_leg).union(right_leg).union(foot_l).union(foot_r).union(faceplate).union(top_gusset)

    # Trim anything above z_shelf_top (keeps upside-down print face dead flat!)
    mast = mast.cut(box_at(80.0, 80.0, 20.0, 56.0, 0.0, z_shelf_top + 10.0))
    # Trim anything below z0 (keeps foot bottoms dead flat!)
    mast = mast.cut(box_at(80.0, 80.0, 20.0, 56.0, 0.0, z0 - 10.0))

    # --- Cutouts on VL53L0X tilted faceplate ---
    # Local tilted cutout helper (normal along +X rotated by -VL53_TILT_DEG around Y)
    def cut_on_vl53(solid_yz: cq.Workplane) -> cq.Workplane:
        return solid_yz.rotate((0, 0, 0), (0, 1, 0), -VL53_TILT_DEG).translate((VL53_X, 0.0, VL53_Z))

    # Optical window cutout (8 x 5 mm) for boards mounted behind faceplate (or wire pass-through if mounted in front)
    opt_win = cq.Workplane("YZ").rect(8.0, 5.5).extrude(14.0, both=True)
    # Dual horizontal M2.5 mounting slots spanning Y = ±5.0 to ±11.0 mm (fits 10..22 mm hole spacings:
    # Pololu ~9.5 mm, Adafruit 15.24 mm, GY-530 19.5 mm!)
    slot_l = cq.Workplane("YZ").slot2D(7.0, M25_CLEAR).extrude(14.0, both=True).translate((0,  8.0, 0))
    slot_r = cq.Workplane("YZ").slot2D(7.0, M25_CLEAR).extrude(14.0, both=True).translate((0, -8.0, 0))
    mast = mast.cut(cut_on_vl53(opt_win)).cut(cut_on_vl53(slot_l)).cut(cut_on_vl53(slot_r))

    # --- Cutouts on top USB webcam shelf ---
    # Central 1/4"-20 tripod screw hole (Ø6.6 mm)
    mast = mast.cut(cyl_z(6.6, WEBCAM_THICK + 6.0, shelf_cx, 0.0, z_shelf_bot + WEBCAM_THICK / 2.0))
    # 2x M3 slots at Y = ±15 mm for bolt-on webcams / zip-tie strap
    for sy in (-1, 1):
        mast = mast.cut(slot_z(10.0, M3_CLEAR, WEBCAM_THICK + 6.0, shelf_cx, sy * 15.0, z_shelf_bot + WEBCAM_THICK / 2.0))
    # Rear USB cable tie-down slot at back of shelf
    mast = mast.cut(box_at(3.2, 12.0, WEBCAM_THICK + 6.0, 46.5, 0.0, z_shelf_bot + WEBCAM_THICK / 2.0))

    # --- Leg lightening cutouts (vertical slot 6 mm along X x 20 mm along Z, keeping thick front/rear rails) ---
    for sy in (-1, 1):
        mast = mast.cut(slot_y(6.0, 20.0, 12.0, 55.5, sy * 22.0, 86.0))

    # --- 4x M3 deck mounting holes in feet (match electronics_deck at X=50, 62; Y=±22) ---
    for mx in (50.0, 62.0):
        for my in (-22.0, 22.0):
            mast = mast.cut(cyl_z(M3_CLEAR, 14.0, mx, my, z0 + 2.25))

    return mast


# =============================================================================
# Assembly Placement & Reference Hardware Envelopes (for STEP & collision checks)
# =============================================================================

def place_mechanism(
    arm_r: cq.Workplane,
    arm_l: cq.Workplane,
    link_u: cq.Workplane,
    bucket: cq.Workplane,
    flap: cq.Workplane,
    theta1_deg: float,
    flap_deg: float,
) -> dict[str, cq.Workplane]:
    """Place all moving linkage & scoop parts in global coordinates for any pose."""
    kin = solve_4bar(theta1_deg)
    cx, cz = kin["C"]
    phi_deg = kin["phi_deg"]
    alpha2_deg = kin["alpha2_deg"]

    # Helper: transform a part built in XY (X=arm length, Z=thickness) to XZ plane at given Y
    # Rotating +90 deg around X sends (x, y, z) -> (x, -z, y); wait:
    # Let's check: R_x(+90): Y' = -Z, Z' = Y. So +Z (horn pocket face) points toward -Y!
    # Wait: on right side (-Y), the Lift MG90S spline points -Y, so horn pocket MUST face +Y (toward servo)!
    # R_x(-90): Y' = +Z, Z' = -Y. Wait: if Z' = -Y, rotating in XY by +theta sends (cos, sin) -> (cos, 0, -sin).
    # Easier: rotate in XY first (around Z), or rotate into XZ first then rotate around Y!
    # Note: Right-hand rule around +Y: rotating +deg around +Y rotates +X toward -Z!
    # So to rotate +X upward toward +Z by +theta, rotate by (-theta) around +Y!

    def orient_link_xz(part_xy: cq.Workplane, flip_z_to_plus_y: bool, x0: float, y0: float, z0: float, angle_xz_deg: float) -> cq.Workplane:
        # Rotate XY -> XZ:
        # If flip_z_to_plus_y=True: R_x(-90) maps +Z -> +Y and +Y -> -Z (so XY arm symmetric in Y stays clean)
        # If flip_z_to_plus_y=False: R_x(+90) maps +Z -> -Y and +Y -> +Z
        rx = -90.0 if flip_z_to_plus_y else 90.0
        p = part_xy.rotate((0, 0, 0), (1, 0, 0), rx)
        p = p.rotate((0, 0, 0), (0, 1, 0), -angle_xz_deg)
        return p.translate((x0, y0, z0))

    # Right lift arm: horn pocket (+Z) faces INWARD (+Y) toward Lift MG90S spline
    y_arm = LOWER_ARM_Y_IN + LOWER_ARM_THICK / 2.0  # 42.25 mm
    arm_r_placed = orient_link_xz(arm_r, True, PIVOT_A[0], -y_arm, PIVOT_A[1], theta1_deg)
    arm_l_placed = orient_link_xz(arm_l, False, PIVOT_A[0], y_arm, PIVOT_A[1], theta1_deg)

    # Upper passive links BD
    y_link = UPPER_LINK_Y_IN + UPPER_LINK_THICK / 2.0  # 35.5 mm
    link_r_placed = orient_link_xz(link_u, True, PIVOT_B[0], -y_link, PIVOT_B[1], alpha2_deg)
    link_l_placed = orient_link_xz(link_u, False, PIVOT_B[0], y_link, PIVOT_B[1], alpha2_deg)

    # Scoop bucket: origin is pivot C, pitched by phi_deg (positive phi = nose UP -> -phi around +Y)
    bucket_placed = bucket.rotate((0, 0, 0), (0, 1, 0), -phi_deg).translate((cx, 0.0, cz))

    # Retaining flap: first rotate by flap_deg in scoop-local frame, translate to flap pivot, then apply scoop transform!
    flap_local = flap.rotate((0, 0, 0), (0, 1, 0), -flap_deg).translate((FLAP_PIVOT_XS, 0.0, FLAP_PIVOT_ZS))
    flap_placed = flap_local.rotate((0, 0, 0), (0, 1, 0), -phi_deg).translate((cx, 0.0, cz))

    return {
        "lift_arm_right": arm_r_placed,
        "lift_arm_left": arm_l_placed,
        "upper_link_right": link_r_placed,
        "upper_link_left": link_l_placed,
        "scoop_bucket": bucket_placed,
        "retaining_flap": flap_placed,
    }


def build_reference_hardware(theta1_deg: float = POSE_CARRY_DEG) -> dict[str, tuple[cq.Workplane, cq.Color]]:
    """Simplified non-printed hardware envelopes for STEP visualization & clearance checks."""
    refs: dict[str, tuple[cq.Workplane, cq.Color]] = {}

    # 2x Yellow TT motors & 65 mm wheels
    for side, sy in [("left", 1), ("right", -1)]:
        tt_cx = X_AXLE + (TT_FRONT_FROM_AXLE - TT_REAR_FROM_AXLE) / 2.0
        tt_cy = sy * (BULKHEAD_Y_OUT + TT_W / 2.0)
        refs[f"REF_tt_motor_{side}"] = (
            box_at(70.0, TT_W - 0.2, TT_H, tt_cx, tt_cy, Z_AXLE),
            cq.Color(0.95, 0.80, 0.12, 0.85),
        )
        wheel_cy = sy * (WHEEL_Y_IN + WHEEL_W / 2.0)
        refs[f"REF_wheel_65mm_{side}"] = (
            cyl_y(WHEEL_D, WHEEL_W, X_AXLE, wheel_cy, Z_AXLE),
            cq.Color(0.15, 0.15, 0.16, 0.85),
        )

    # 4xAA NiMH flat battery pack (69 x 65 x 20 mm)
    refs["REF_4xAA_NiMH_pack"] = (
        box_at(69, 65, 20, (AA_X_MIN + AA_X_MAX) / 2.0, 0.0, BASE_Z_TOP + 10),
        cq.Color(0.20, 0.55, 0.25, 0.75),
    )

    # USB power bank (105 x 69 x 15.15 mm, Energizer UE5035C)
    refs["REF_USB_power_bank"] = (
        box_at(69, 105, 15.15, (PB_X_MIN + PB_X_MAX) / 2.0, 0.0, PB_FLOOR + 15.15/2),
        cq.Color(0.18, 0.20, 0.24, 0.75),
    )

    # Raspberry Pi 3 (85 x 56 x 17 mm on 5 mm standoffs)
    refs["REF_Raspberry_Pi_3"] = (
        box_at(56.0, 85.0, 17.0, (PI_X_MIN + PI_X_MAX) / 2.0, 0.0, DECK_Z_TOP + PI_STANDOFF_H + 8.5),
        cq.Color(0.12, 0.52, 0.22, 0.75),
    )

    # PCA9685 breakout (62.5 x 25.4 x 13 mm on 4 mm standoffs)
    refs["REF_PCA9685"] = (
        box_at(25.4, 62.5, 13.0, PCA_X_CENTER, PCA_Y_CENTER, DECK_Z_TOP + PCA_STANDOFF_H + 6.5),
        cq.Color(0.12, 0.30, 0.72, 0.8),
    )

    # DRV8833 breakout (20 x 18 x 8 mm)
    refs["REF_DRV8833"] = (
        box_at(20.0, 18.0, 8.0, DRV_X_CENTER, DRV_Y_CENTER, DECK_Z_TOP + 4.0),
        cq.Color(0.68, 0.16, 0.22, 0.8),
    )

    # Lift MG90S servo (mounted inside right wall of scoop_mount, spline out -Y)
    lift_servo_cx = PIVOT_A[0] - MG90S_SPLINE_OFF
    refs["REF_MG90S_lift"] = (
        box_at(22.8, 28.5, 12.2, lift_servo_cx, -MOUNT_Y_IN + 7.5, PIVOT_A[1]),
        cq.Color(0.18, 0.22, 0.30, 0.85),
    )

    # Flap MG90S servo (mounted on scoop left wall, spline in -Y)
    kin = solve_4bar(theta1_deg)
    cx, cz = kin["C"]
    phi_deg = kin["phi_deg"]
    flap_servo_local = box_at(
        22.8, 28.5, 12.2,
        FLAP_PIVOT_XS - MG90S_SPLINE_OFF,
        SCOOP_IN_Y_HALF + SCOOP_WALL + 5.5 + 7.5,
        FLAP_PIVOT_ZS,
    )
    refs["REF_MG90S_flap"] = (
        flap_servo_local.rotate((0, 0, 0), (0, 1, 0), -phi_deg).translate((cx, 0.0, cz)),
        cq.Color(0.18, 0.22, 0.30, 0.85),
    )

    # 30 mm target paper ball sitting inside scoop
    ball_local = cq.Workplane("XY").sphere(15.0).translate((17.0, 0.0, SCOOP_FLOOR_Z_OFF + SCOOP_FLOOR_T + 15.2))
    refs["REF_paper_ball_30mm"] = (
        ball_local.rotate((0, 0, 0), (0, 1, 0), -phi_deg).translate((cx, 0.0, cz)),
        cq.Color(0.95, 0.93, 0.86, 0.9),
    )

    # Front VL53L0X module (25 x 11 x 4 mm) mounted flush on front face of mast faceplate
    vl53_ref = (
        cq.Workplane("YZ")
        .rect(25.0, 11.0)
        .extrude(4.0)
        .rotate((0, 0, 0), (0, 1, 0), -VL53_TILT_DEG)
        .translate((VL53_X + 4.8, 0.0, VL53_Z - 0.8))
    )
    refs["REF_VL53L0X"] = (vl53_ref, cq.Color(0.45, 0.16, 0.62, 0.85))

    # USB Webcam envelope (e.g., Logitech C270 body: 32 x 70 x 30 mm resting on webcam shelf)
    refs["REF_USB_webcam"] = (
        box_at(32.0, 70.0, 30.0, 57.0, 0.0, WEBCAM_Z_BOT + WEBCAM_THICK + 15.0),
        cq.Color(0.12, 0.12, 0.14, 0.65),
    )

    return refs


# =============================================================================
# Print Orientation, Export, Mass/Time Estimation & Automated Verification
# =============================================================================

def orient_for_print(name: str, part: cq.Workplane) -> cq.Workplane:
    """Orient each part flat and support-free on the XY print bed (Z >= 0)."""
    p = part
    if name == "skid_caster":
        # Flip mounting flange onto print bed (dome rises cleanly upward)
        p = p.rotate((0, 0, 0), (1, 0, 0), 180.0)
    elif name == "retaining_flap":
        # Lay front crossbar flat on print bed, arms pointing straight up (+Z)!
        # Wait: crossbar is at X = +FLAP_RADIUS; rotate -90 deg around Y -> +X goes to +Z, -X goes to -Z.
        # Rotate +90 deg around Y -> +X goes to -Z (crossbar at bottom on bed, arms pointing +Z!).
        p = p.rotate((0, 0, 0), (0, 1, 0), 90.0)
    elif name == "sensor_mast":
        # Print upside down (flat webcam shelf Z=118 sits on print bed -> 100% support-free!)
        p = p.rotate((0, 0, 0), (1, 0, 0), 180.0)
    # Shift bounding box min to (0, 0, 0)
    bb = p.val().BoundingBox()
    return p.translate((-bb.xmin, -bb.ymin, -bb.zmin))


def estimate_print_metrics(solid_cm3: float, z_height_mm: float) -> dict:
    """Conservative PLA mass & print-time estimate for 0.4 mm nozzle, 0.20 mm layers,
    3 perimeters, 20% gyroid infill (thin-walled 3-4 mm functional parts are ~65% effective fill).
    """
    pla_density = 1.24  # g/cm^3
    effective_fill = 0.68  # conservative for thin 2.5-4 mm walls + 20% infill
    mass_100pct_g = solid_cm3 * pla_density
    mass_sliced_g = mass_100pct_g * effective_fill
    # Conservative classroom printer throughput (~15 g/hr average + layer-change overhead)
    est_hours = (mass_sliced_g / 15.0) + (z_height_mm * 0.0025)
    return {
        "volume_cm3": round(solid_cm3, 2),
        "mass_100pct_g": round(mass_100pct_g, 1),
        "mass_sliced_est_g": round(mass_sliced_g, 1),
        "print_time_est_hr": round(est_hours, 2),
    }


def check_pair_intersection(a: cq.Workplane, b: cq.Workplane) -> float:
    """Return boolean intersection volume (mm^3) between two CadQuery solids."""
    # Quick AABB reject first
    ba = a.val().BoundingBox()
    bb = b.val().BoundingBox()
    if (
        ba.xmax <= bb.xmin + 1e-4 or bb.xmax <= ba.xmin + 1e-4
        or ba.ymax <= bb.ymin + 1e-4 or bb.ymax <= ba.ymin + 1e-4
        or ba.zmax <= bb.zmin + 1e-4 or bb.zmax <= ba.zmin + 1e-4
    ):
        return 0.0
    inter = a.intersect(b)
    solids = inter.solids().vals()
    return sum(s.Volume() for s in solids)


def main() -> None:
    print("Building Gustavo parametric CAD...")

    chassis_base = build_chassis_base()
    electronics_deck = build_electronics_deck()
    deck_pillar = build_deck_pillar()
    skid_caster = build_skid_caster()
    scoop_mount = build_scoop_mount()
    lift_arm_right = build_lift_arm_right()
    lift_arm_left = build_lift_arm_left()
    upper_link = build_upper_link()
    scoop_bucket = build_scoop_bucket()
    retaining_flap = build_retaining_flap()
    sensor_mast = build_sensor_mast()

    printable_parts: list[tuple[str, cq.Workplane, int]] = [
        ("chassis_base",     chassis_base,     1),
        ("electronics_deck", electronics_deck, 1),
        ("deck_pillar",      deck_pillar,      4),
        ("skid_caster",      skid_caster,      1),
        ("scoop_mount",      scoop_mount,      1),
        ("lift_arm_right",   lift_arm_right,   1),
        ("lift_arm_left",    lift_arm_left,    1),
        ("upper_link",       upper_link,       2),
        ("scoop_bucket",     scoop_bucket,     1),
        ("retaining_flap",   retaining_flap,   1),
        ("sensor_mast",      sensor_mast,      1),
    ]

    # -------------------------------------------------------------------------
    # Export individual STLs and verify every single mesh
    # -------------------------------------------------------------------------
    parts_report = []
    total_mass_100pct = 0.0
    total_mass_sliced = 0.0
    max_part_time_hr = 0.0

    for name, part, qty in printable_parts:
        assert part.val().isValid(), f"{name}: invalid B-Rep geometry"
        n_solids = len(part.solids().vals())
        assert n_solids == 1, f"{name}: expected 1 solid, got {n_solids}"

        oriented = orient_for_print(name, part)
        stl_path = STL_DIR / f"{name}.stl"
        cq.exporters.export(oriented, str(stl_path), tolerance=0.05, angularTolerance=0.1)

        mesh = trimesh.load_mesh(stl_path)
        assert isinstance(mesh, trimesh.Trimesh), f"{name}: loaded mesh is not a single Trimesh"
        assert mesh.is_watertight, f"{name}: STL mesh is NOT watertight"
        assert mesh.is_winding_consistent, f"{name}: STL mesh winding inconsistent"
        assert mesh.volume > 0, f"{name}: STL mesh volume <= 0"

        ext = [round(float(v), 2) for v in mesh.extents]
        assert all(v <= 165.0 for v in ext), f"{name}: exceeds 165x165x165 mm limit: {ext}"

        vol_cm3 = float(mesh.volume) / 1000.0
        metrics = estimate_print_metrics(vol_cm3, ext[2])
        assert metrics["print_time_est_hr"] < 4.0, f"{name}: exceeds 4 h print time: {metrics}"

        total_mass_100pct += metrics["mass_100pct_g"] * qty
        total_mass_sliced += metrics["mass_sliced_est_g"] * qty
        max_part_time_hr = max(max_part_time_hr, metrics["print_time_est_hr"])

        entry = {
            "part": name,
            "qty": qty,
            "stl": f"stl/{name}.stl",
            "extents_mm": ext,
            "watertight": bool(mesh.is_watertight),
            "faces": int(len(mesh.faces)),
            **metrics,
        }
        parts_report.append(entry)
        print(
            f"  [OK] {name:18s} x{qty} | {ext[0]:6.1f} x {ext[1]:6.1f} x {ext[2]:5.1f} mm | "
            f"{metrics['mass_sliced_est_g']:5.1f} g est ({metrics['mass_100pct_g']:5.1f} g 100%) | "
            f"~{metrics['print_time_est_hr']:.2f} h"
        )

    assert total_mass_sliced < 250.0, f"Total sliced PLA mass exceeds 250 g: {total_mass_sliced:.1f} g"
    print(
        f"\nTotal printed PLA: {total_mass_sliced:.1f} g estimated sliced "
        f"({total_mass_100pct:.1f} g at 100% solid) | Max single-part time: {max_part_time_hr:.2f} h"
    )

    # -------------------------------------------------------------------------
    # Automated 3D Collision & Kinematic Verification across Pickup, Carry, Dump
    # -------------------------------------------------------------------------
    static_parts = {
        "chassis_base": chassis_base,
        "electronics_deck": electronics_deck,
        "skid_caster": skid_caster,
        "scoop_mount": scoop_mount,
        "sensor_mast": sensor_mast,
    }
    for i, (px, py) in enumerate(PILLAR_POSITIONS):
        static_parts[f"deck_pillar_{i+1}"] = deck_pillar.translate((px, py, BASE_Z_TOP))

    # Check static-vs-static collisions
    static_names = list(static_parts.keys())
    static_collisions = []
    for i in range(len(static_names)):
        for j in range(i + 1, len(static_names)):
            na, nb = static_names[i], static_names[j]
            vol = check_pair_intersection(static_parts[na], static_parts[nb])
            if vol > 0.05:
                static_collisions.append({"a": na, "b": nb, "overlap_mm3": round(vol, 3)})
    assert not static_collisions, f"Static part collisions detected: {static_collisions}"
    print("[OK] Static printed assembly: 0 collisions")

    # Check kinematic poses & moving-vs-static + moving-vs-moving + wheel collisions
    pose_specs = [
        ("pickup_open",  POSE_PICKUP_DEG, FLAP_OPEN_DEG),
        ("pickup_close", POSE_PICKUP_DEG, FLAP_CLOSED_DEG),
        ("carry_closed", POSE_CARRY_DEG,  FLAP_CLOSED_DEG),
        ("dump_closed",  POSE_DUMP_DEG,   FLAP_CLOSED_DEG),
        ("dump_open",    POSE_DUMP_DEG,   FLAP_OPEN_DEG),
    ]
    refs_static = build_reference_hardware(POSE_CARRY_DEG)
    wheel_solids = {
        k: v[0] for k, v in refs_static.items() if "wheel" in k or "tt_motor" in k or "4xAA" in k or "USB_power" in k
    }

    kinematics_report = {}
    max_total_length = 0.0

    for pose_name, th_deg, fl_deg in pose_specs:
        kin = solve_4bar(th_deg)
        max_total_length = max(max_total_length, kin["total_length_mm"])
        placed = place_mechanism(
            lift_arm_right, lift_arm_left, upper_link, scoop_bucket, retaining_flap, th_deg, fl_deg
        )

        # Check all moving vs static + wheels + moving vs moving
        pose_collisions = []
        moving_names = list(placed.keys())
        for mn in moving_names:
            for sn, sp in static_parts.items():
                vol = check_pair_intersection(placed[mn], sp)
                if vol > 0.05:
                    pose_collisions.append({"a": mn, "b": sn, "overlap_mm3": round(vol, 3)})
            for wn, wp in wheel_solids.items():
                vol = check_pair_intersection(placed[mn], wp)
                if vol > 0.05:
                    pose_collisions.append({"a": mn, "b": wn, "overlap_mm3": round(vol, 3)})
        for i in range(len(moving_names)):
            for j in range(i + 1, len(moving_names)):
                na, nb = moving_names[i], moving_names[j]
                vol = check_pair_intersection(placed[na], placed[nb])
                if vol > 0.05:
                    pose_collisions.append({"a": na, "b": nb, "overlap_mm3": round(vol, 3)})

        assert not pose_collisions, f"Collisions in pose '{pose_name}': {pose_collisions}"

        # Check VL53L0X optical cone (25 deg full FoV, half-angle 12.5 deg, tilted -10 deg)
        # Bottom ray angle = -22.5 deg from horizontal, originating at (VL53_X=60, VL53_Z=96)
        bucket_bb = placed["scoop_bucket"].val().BoundingBox()
        flap_bb = placed["retaining_flap"].val().BoundingBox()
        # Check clearance at front-top of flap & bucket
        z_ray_at_flap = VL53_Z - (flap_bb.xmax - VL53_X) * math.tan(math.radians(abs(VL53_TILT_DEG) + 12.5))
        vl53_clearance_mm = round(z_ray_at_flap - max(bucket_bb.zmax, flap_bb.zmax), 2)

        kinematics_report[pose_name] = {
            **kin,
            "flap_deg": fl_deg,
            "scoop_z_min": round(bucket_bb.zmin, 2),
            "scoop_z_max": round(bucket_bb.zmax, 2),
            "flap_z_max": round(flap_bb.zmax, 2),
            "vl53_cone_clearance_at_front_mm": vl53_clearance_mm,
            "collisions": 0,
        }
        print(
            f"[OK] Pose {pose_name:13s}: th={th_deg:+5.1f} deg, phi={kin['phi_deg']:+5.1f} deg, "
            f"tip=({kin['tip_x']:5.1f}, {kin['tip_z']:4.1f}), L={kin['total_length_mm']:5.1f} mm, "
            f"VL53 cone clr={vl53_clearance_mm:+.1f} mm, 0 collisions"
        )

    # Check static printed parts vs major hardware envelopes (wheels, TT motors, batteries)
    hw_collisions = []
    for sn, sp in static_parts.items():
        for wn, wp in wheel_solids.items():
            vol = check_pair_intersection(sp, wp)
            if vol > 0.05:
                hw_collisions.append({"a": sn, "b": wn, "overlap_mm3": round(vol, 3)})
    for i,(name,obj) in enumerate(wheel_solids.items()):
        for partner,part in list(wheel_solids.items())[:i]:
            assert check_pair_intersection(obj, part)<.05,(name,partner)
    assert not hw_collisions, f"Static-vs-hardware collisions: {hw_collisions}"
    print("[OK] Static printed assembly vs wheels/motors/batteries: 0 collisions")

    # Check overall assembled footprint (< 250 x 250 mm!)
    assembled_base_length = BASE_X_MAX - BASE_X_MIN         # 164.0 mm
    assembled_wheel_width = 2.0 * WHEEL_Y_OUT               # 180.0 mm
    assert assembled_base_length < 250.0 and assembled_wheel_width < 250.0
    assert max_total_length < 250.0, f"Max robot length with scoop >= 250 mm: {max_total_length}"
    print(
        f"[OK] Assembled base: {assembled_base_length:.1f} x {assembled_wheel_width:.1f} mm "
        f"(with scoop max reach: {max_total_length:.1f} x {assembled_wheel_width:.1f} mm < 250 x 250 mm)"
    )

    # -------------------------------------------------------------------------
    # Export Complete STEP Assembly (in Carry pose + Reference Hardware)
    # -------------------------------------------------------------------------
    assy = cq.Assembly(name="Gustavo_Rover")
    assy.add(chassis_base, name="chassis_base", color=cq.Color(0.16, 0.24, 0.34))
    assy.add(electronics_deck, name="electronics_deck", color=cq.Color(0.22, 0.34, 0.46))
    assy.add(skid_caster, name="skid_caster", color=cq.Color(0.25, 0.27, 0.30))
    assy.add(scoop_mount, name="scoop_mount", color=cq.Color(0.88, 0.42, 0.14))
    assy.add(sensor_mast, name="sensor_mast", color=cq.Color(0.20, 0.56, 0.52))
    for i, (px, py) in enumerate(PILLAR_POSITIONS):
        assy.add(deck_pillar.translate((px, py, BASE_Z_TOP)), name=f"deck_pillar_{i+1}", color=cq.Color(0.50, 0.54, 0.58))

    carry_mech = place_mechanism(
        lift_arm_right, lift_arm_left, upper_link, scoop_bucket, retaining_flap,
        POSE_CARRY_DEG, FLAP_CLOSED_DEG,
    )
    assy.add(carry_mech["lift_arm_right"], name="lift_arm_right", color=cq.Color(0.95, 0.55, 0.12))
    assy.add(carry_mech["lift_arm_left"], name="lift_arm_left", color=cq.Color(0.95, 0.55, 0.12))
    assy.add(carry_mech["upper_link_right"], name="upper_link_right", color=cq.Color(0.95, 0.72, 0.18))
    assy.add(carry_mech["upper_link_left"], name="upper_link_left", color=cq.Color(0.95, 0.72, 0.18))
    assy.add(carry_mech["scoop_bucket"], name="scoop_bucket", color=cq.Color(0.18, 0.62, 0.76))
    assy.add(carry_mech["retaining_flap"], name="retaining_flap", color=cq.Color(0.92, 0.28, 0.24))

    for rname, (rsolid, rcolor) in build_reference_hardware(POSE_CARRY_DEG).items():
        assy.add(rsolid, name=rname, color=rcolor)

    step_path = ROOT / "gustavo_assembly.step"
    assy.export(str(step_path))
    print(f"[OK] Saved STEP assembly: {step_path}")

    # Save validation JSON
    summary = {
        "robot": "Gustavo",
        "constraints": {
            "max_part_envelope_mm": 165.0,
            "max_assembled_base_mm": 250.0,
            "max_total_pla_g": 250.0,
            "max_part_print_hr": 4.0,
        },
        "assembled_dimensions_mm": {
            "chassis_base_length": assembled_base_length,
            "wheel_to_wheel_width": assembled_wheel_width,
            "max_length_with_scoop": max_total_length,
            "height_to_webcam_shelf": WEBCAM_Z_BOT + WEBCAM_THICK,
            "ground_clearance": BASE_Z_BOT,
            "wheelbase_axle_to_caster": X_AXLE - X_CASTER,
            "wheel_track_center_to_center": 2.0 * (WHEEL_Y_IN + WHEEL_W / 2.0),
        },
        "totals": {
            "unique_stls": len(printable_parts),
            "total_printed_pieces": sum(q for _, _, q in printable_parts),
            "total_mass_sliced_est_g": round(total_mass_sliced, 1),
            "total_mass_100pct_g": round(total_mass_100pct, 1),
            "max_part_print_time_hr": round(max_part_time_hr, 2),
        },
        "parts": parts_report,
        "kinematics": kinematics_report,
        "checks": {
            "all_stls_watertight": True,
            "all_parts_within_165mm": True,
            "assembled_under_250mm": True,
            "total_pla_under_250g": True,
            "all_parts_under_4h": True,
            "static_collisions": 0,
            "hardware_collisions": 0,
            "kinematic_pose_collisions": 0,
        },
    }
    val_path = ROOT / "validation.json"
    val_path.write_text(json.dumps(summary, indent=2) + "\n")
    print(f"[OK] Saved validation report: {val_path}")


if __name__ == "__main__":
    main()
