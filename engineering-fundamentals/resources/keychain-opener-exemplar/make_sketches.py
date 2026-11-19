"""Concept-sketch stand-ins for the EF exemplar deck.

Real student decks use PHOTOS of notebook sketches. These hand-drawn-style figures
(matplotlib xkcd mode on graph paper) only stand in for those photos in the exemplar.

Run:  python3 make_sketches.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon

HERE = Path(__file__).resolve().parent
IMG = HERE / "img"
FONT = "/System/Library/Fonts/Supplemental/Bradley Hand Bold.ttf"
font_manager.fontManager.addfont(FONT)
HAND = font_manager.FontProperties(fname=FONT).get_name()
PENCIL = "#2b2b33"
BLUE = "#1f5fa8"
RED = "#b3261e"


def paper(ax, w, h):
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.set_aspect("equal")
    ax.axis("off")
    for x in range(0, w + 1, 5):
        ax.axvline(x, color="#b9d3ea", lw=0.5 if x % 25 else 0.9, zorder=0)
    for y in range(0, h + 1, 5):
        ax.axhline(y, color="#b9d3ea", lw=0.5 if y % 25 else 0.9, zorder=0)


def rrect(ax, x, y, w, h, r, **kw):
    ax.add_patch(FancyBboxPatch((x + r, y + r), w - 2 * r, h - 2 * r, boxstyle=f"round,pad={r}",
                                fill=False, ec=kw.pop("ec", PENCIL), lw=kw.pop("lw", 2.0), **kw))


def arrow(ax, a, b, color=RED, lw=2.0):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=16, color=color, lw=lw))


def dim(ax, a, b, label, off=(0, 0), rot=0):
    ax.annotate("", xy=a, xytext=b, arrowprops=dict(arrowstyle="<->", color=BLUE, lw=1.3))
    mx, my = (a[0] + b[0]) / 2 + off[0], (a[1] + b[1]) / 2 + off[1]
    ax.text(mx, my, label, color=BLUE, fontsize=15, ha="center", va="center", rotation=rot, fontfamily=HAND)


def note(ax, x, y, t, size=15, color=PENCIL, **kw):
    ax.text(x, y, t, fontsize=size, color=color, fontfamily=HAND, **kw)


def fle(ax, f, l, e):
    """Mark fulcrum, load and effort points."""
    for (x, y), lab in ((f, "F"), (l, "L"), (e, "E")):
        ax.add_patch(Circle((x, y), 2.2, color=RED, zorder=5))
        note(ax, x - 2.5, y - 11, lab, size=15, color=RED)


def sketch(fname, draw):
    with plt.xkcd(scale=0.8, length=120, randomness=3):
        fig, ax = plt.subplots(figsize=(8, 6), dpi=150)
        fig.patch.set_facecolor("#fbfaf4")
        paper(ax, 200, 150)
        draw(ax)
        fig.savefig(IMG / fname, bbox_inches="tight", pad_inches=0.05, facecolor=fig.get_facecolor())
        plt.close(fig)


def concept_a(ax):
    note(ax, 6, 138, "Concept A: Slot paddle", size=21)
    rrect(ax, 22, 66, 148, 54, 10)                     # 82 x 30 mm at 1.8x
    rrect(ax, 29, 75, 47, 36, 3)                       # cap opening
    ax.add_patch(Circle((159, 93), 5.4, fill=False, ec=PENCIL, lw=1.8))
    note(ax, 92, 87, "ABUELA", size=15, color=BLUE)
    fle(ax, (27, 93), (76, 93), (142, 93))
    dim(ax, (22, 56), (170, 56), "82", off=(0, -6))
    dim(ax, (178, 66), (178, 120), "30", off=(7, 0), rot=90)
    note(ax, 22, 26, "+ one flat plate, prints easy\n+ room for her name\n- tooth edge is just the slot edge", size=13)
    note(ax, 128, 30, "IMA ≈ 64/27\n     ≈ 2.4", size=14, color=BLUE)


def concept_b(ax):
    note(ax, 6, 138, "Concept B: Hook tip", size=21)
    ax.add_patch(Polygon([(22, 72), (22, 112), (178, 112), (178, 72), (64, 72), (64, 84),
                          (52, 90), (40, 84), (40, 72)], closed=True, fill=False, ec=PENCIL, lw=2.0))
    ax.add_patch(Circle((166, 92), 5.4, fill=False, ec=PENCIL, lw=1.8))
    fle(ax, (26, 112), (52, 90), (150, 112))
    dim(ax, (22, 60), (178, 60), "87", off=(0, -6))
    note(ax, 70, 118, "hook grabs the cap edge", size=13, color=BLUE)
    note(ax, 22, 26, "+ longest handle: IMA ≈ 2.9\n- hook neck is 4 mm: snaps?\n- hook snags pockets (crit. 4)", size=13)


def concept_c(ax):
    note(ax, 6, 138, "Concept C: Medallion", size=21)
    ax.add_patch(Circle((80, 86), 38, fill=False, ec=PENCIL, lw=2.0))
    ax.add_patch(FancyBboxPatch((58, 92), 44, 10, boxstyle="round,pad=3", fill=False, ec=PENCIL, lw=1.8))
    ax.add_patch(Circle((80, 116), 4.5, fill=False, ec=PENCIL, lw=1.6))
    note(ax, 71, 62, "C", size=34, color=BLUE)
    note(ax, 50, 74, "sunflower?", size=12, color=BLUE)
    dim(ax, (42, 40), (118, 40), "40", off=(0, -6))
    note(ax, 128, 104, "+ looks most\n  like a gift\n+ big initial", size=13)
    note(ax, 128, 56, "- IMA ≈ 1.3\n  (no handle!)\n- hard to grip\n  with arthritis", size=13, color=RED)


sketch("sketch_concept_a.png", concept_a)
sketch("sketch_concept_b.png", concept_b)
sketch("sketch_concept_c.png", concept_c)
