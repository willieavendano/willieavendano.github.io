"""Render the exemplar opener with Blender (Workbench engine, transparent background).

Run:  blender -b -P render_views.py
Reads the STLs written by build_opener.py, writes PNGs to ./img/.
The renders stand in for Tinkercad screenshots and print photos in the exemplar deck.
"""
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
IMG = HERE / "img"
IMG.mkdir(exist_ok=True)

TEAL = (0.05, 0.60, 0.62, 1)      # v2: the client's favorite color
WHITE = (0.88, 0.88, 0.85, 1)     # v1: the white PLA that happened to be loaded
# Text is the same filament; a lighter tint only keeps it legible in a flat render.
TEAL_T = (0.55, 0.85, 0.85, 1)
WHITE_T = (0.98, 0.98, 0.96, 1)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.film_transparent = True
    sh = sc.display.shading
    sh.light = "STUDIO"
    sh.color_type = "OBJECT"
    sh.show_cavity = True
    sh.cavity_type = "BOTH"
    sh.show_object_outline = True
    sh.object_outline_color = (0.08, 0.08, 0.08)
    sh.show_specular_highlight = True
    sc.display.render_aa = "16"
    return sc


def load(name, color, offset=(0, 0, 0)):
    bpy.ops.wm.stl_import(filepath=str(HERE / f"{name}.stl"))
    ob = bpy.context.selected_objects[0]
    ob.name = name
    ob.location = Vector(offset)
    ob.color = color
    return ob


def camera(sc, direction, up, res, margin=1.08):
    """Orthographic look-at camera along -direction, auto-framed to every mesh in the scene."""
    sc.render.resolution_x, sc.render.resolution_y = res
    d = Vector(direction).normalized()
    f = -d
    r = f.cross(Vector(up)).normalized()
    u = r.cross(f).normalized()
    rot = Matrix((r, u, d)).transposed()
    pts = [ob.matrix_world @ v.co for ob in sc.objects if ob.type == "MESH" for v in ob.data.vertices]
    xs = [p.dot(r) for p in pts]; ys = [p.dot(u) for p in pts]; zs = [p.dot(d) for p in pts]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    aspect = res[0] / res[1]
    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = max(w, h * aspect) * margin
    cam_data.clip_end = 5000
    cam = bpy.data.objects.new("cam", cam_data)
    sc.collection.objects.link(cam)
    cam.matrix_world = Matrix.Translation(r * cx + u * cy + d * (max(zs) + 500)) @ rot.to_4x4()
    sc.camera = cam


def shot(fname, parts, direction, up=(1, 0, 0), res=(1600, 900)):
    sc = reset()
    for name, color, off in parts:
        load(name, color, off)
    bpy.context.view_layer.update()
    camera(sc, direction, up, res)
    sc.render.filepath = str(IMG / fname)
    bpy.ops.render.render(write_still=True)


V1 = [("opener_v1_body", WHITE, (0, 0, 0)), ("opener_v1_text", WHITE_T, (0, 0, 0))]
V2 = [("opener_v2_body", TEAL, (0, 0, 0)), ("opener_v2_text", TEAL_T, (0, 0, 0))]
THREE_Q = (-0.35, -0.55, 1.0)     # from the front-left, above
TOP = (0, 0, 1)

shot("opener_v2_34.png", V2, THREE_Q)
shot("opener_v2_top.png", V2, TOP, up=(0, 1, 0), res=(1600, 640))
shot("opener_v1_top.png", V1, TOP, up=(0, 1, 0), res=(1600, 640))
shot("compare_34.png", [(n, c, (o[0], o[1] + 44, o[2])) for n, c, o in V1] + V2, THREE_Q, res=(1600, 1000))
shot("compare_edge.png", [(n, c, (o[0], o[1], o[2] + 9)) for n, c, o in V1] + V2, (0, -1, 0.12),
     up=(0, 0, 1), res=(1600, 420))
