"""EF Midterm exemplar: Design a Gift Keychain That Works (Bottle-Opener Edition).

Parametric model of the exemplar student's chosen concept, "Slot Paddle":
a flat keychain plate with a cap opening near the tip, a key-ring hole at the
handle end and raised text from the client interview. Version 1 and version 2
are both built so the deck can show the v1 -> v2 iteration.

How it works as a lever (second class): tilt the opener over the cap so the
tip bar rests on top of the cap's far side (FULCRUM), the handle-side edge of
the opening hooks under the cap's near edge (the TOOTH, where the LOAD is),
and the thumb lifts the handle (EFFORT).

Coordinates: tip at x = 0, handle toward +x, centered on y = 0, plate from
z = 0 to z = T, raised text on top. All units mm.

Outputs (written next to this file):
  opener_v1.stl, opener_v2.stl          printable, flat, no supports
  opener_v{1,2}_body.stl / _text.stl    split by color, for the renders
  model.json                            every dimension, volume and IMA

Run:  python3 build_opener.py      (needs manifold3d, trimesh, matplotlib)
"""
import json
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import CrossSection, FillRule, JoinType
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath

HERE = Path(__file__).resolve().parent
FONT = FontProperties(fname="/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf")

VERSIONS = {
    # v1: first print. Thin, sharp inside corners, short handle, shallow text.
    "v1": dict(L=82.0, W=30.0, r_out=6.0, T=3.5,
               hole_x0=4.0, hole_x1=30.0, hole_w=22.0, r_in=1.0, lip=0.0,
               ring_x=76.0, ring_d=6.0, text="ABUELA", text_h=5.0, text_z=0.6, text_cx=47.5,
               fulcrum_x=3.0, effort_x=67.0),
    # v2: after the v1 tests. Thicker, rounded inside corners, a 1.2 mm tooth lip,
    # longer and wider handle (the client's grip), deeper and taller text.
    "v2": dict(L=88.0, W=32.0, r_out=8.0, T=5.0,
               hole_x0=4.0, hole_x1=30.0, hole_w=22.0, r_in=3.0, lip=1.2,
               ring_x=81.5, ring_d=6.4, text="ABUELA", text_h=6.0, text_z=1.0, text_cx=51.0,
               fulcrum_x=3.0, effort_x=74.0),
}


def rrect(x0, x1, w, r):
    """Rounded rectangle from x0 to x1, width w centered on y = 0."""
    core = CrossSection.square([x1 - x0 - 2 * r, w - 2 * r]).translate([x0 + r, -w / 2 + r])
    return core.offset(r, JoinType.Round, circular_segments=48) if r > 0 else core


def text_section(s, height, cx):
    tp = TextPath((0, 0), s, size=10, prop=FONT)
    polys = [p for p in tp.to_polygons() if len(p) >= 3]
    cs = CrossSection(polys, FillRule.EvenOdd)
    (xmin, ymin), (xmax, ymax) = np.array(cs.bounds()[:2]), np.array(cs.bounds()[2:])
    k = height / (ymax - ymin)                       # scale so capital letters are `height` tall
    cs = cs.translate([-xmin, -ymin]).scale([k, k])
    tw = (xmax - xmin) * k
    return cs.translate([cx - tw / 2, -height / 2]), tw


def build(p):
    plate = rrect(0, p["L"], p["W"], p["r_out"])
    hole = rrect(p["hole_x0"], p["hole_x1"], p["hole_w"], p["r_in"])
    if p["lip"] > 0:                                  # tooth lip: a tab on the handle-side edge
        tab = rrect(p["hole_x1"] - p["lip"], p["hole_x1"] + 1.0, 12.0, 1.0)
        hole = hole - tab
    ring = CrossSection.circle(p["ring_d"] / 2, 64).translate([p["ring_x"], 0])
    body2d = plate - hole - ring
    body = body2d.extrude(p["T"])
    txt2d, tw = text_section(p["text"], p["text_h"], p["text_cx"])
    text = txt2d.extrude(p["text_z"]).translate([0, 0, p["T"]])
    return body, text, tw


def to_trimesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(vertices=np.array(mesh.vert_properties)[:, :3], faces=np.array(mesh.tri_verts))


def main():
    report = {}
    for name, p in VERSIONS.items():
        body, text, tw = build(p)
        whole = body + text
        for suffix, m in (("", whole), ("_body", body), ("_text", text)):
            to_trimesh(m).export(HERE / f"opener_{name}{suffix}.stl")
        load_arm = p["hole_x1"] - p["lip"] - p["fulcrum_x"]
        effort_arm = p["effort_x"] - p["fulcrum_x"]
        ring_wall = p["L"] - (p["ring_x"] + p["ring_d"] / 2)
        report[name] = {
            **p,
            "text_length_mm": round(tw, 1),
            "text_span_x": [round(p["text_cx"] - tw / 2, 1), round(p["text_cx"] + tw / 2, 1)],
            "load_arm_mm": round(load_arm, 1),
            "effort_arm_mm": round(effort_arm, 1),
            "IMA": round(effort_arm / load_arm, 2),
            "ring_wall_mm": round(ring_wall, 1),
            "solid_volume_cm3": round(whole.volume() / 1000, 2),
            "solid_mass_g_PLA_1.24": round(whole.volume() / 1000 * 1.24, 1),
        }
    (HERE / "model.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({k: {kk: v[kk] for kk in ("load_arm_mm", "effort_arm_mm", "IMA", "ring_wall_mm",
                                                 "text_span_x", "solid_volume_cm3", "solid_mass_g_PLA_1.24")}
                      for k, v in report.items()}, indent=1))


if __name__ == "__main__":
    main()
