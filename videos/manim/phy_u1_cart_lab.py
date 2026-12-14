"""
phy_u1_cart_lab.py — Manim CE scene: CartLabPreview
====================================================

Video code: PHY-U1-cart-lab-preview. A pre-lab preview for the Unit 1 Cart Lab
(slides: physics/slides/u1-w3-cart-lab-and-report.html; handouts:
physics/assignments/u1-w3-cart-lab-day1.html and -day2.html).

The one idea: you cannot read an acceleration off a curve by eye, but if
x = ½at², then x plotted against t² is a straight line whose slope is ½a.

Every number on screen is computed from the data constants below (the deck's
sample table): averages, t², the least-squares fit, the slope, a = 2 × slope,
and the ± from the handouts' "steepest and shallowest line" method.
"""

import math
import re

from cushman import *

# ---------------------------------------------------------------------------
# Data (the deck's sample table — three trials per tape mark)
# ---------------------------------------------------------------------------
X_MARKS = [0.20, 0.40, 0.60, 0.80, 1.00]                      # m, down the ramp is +
TRIALS = [[0.68, 0.71, 0.65],
          [0.92, 0.95, 0.89],
          [1.15, 1.12, 1.19],
          [1.33, 1.37, 1.29],
          [1.49, 1.52, 1.46]]                                 # s
T_AVG = [round(sum(r) / len(r), 2) for r in TRIALS]           # s, two decimals
HALF_RANGE = [(max(r) - min(r)) / 2 for r in TRIALS]          # s, the handout's ±
T2 = [round(t * t, 2) for t in T_AVG]                         # s²


def least_squares(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    slope = sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / sum((a - mx) ** 2 for a in xs)
    return slope, my - slope * mx


SLOPE, INTERCEPT = least_squares(T2, X_MARKS)                 # x against t²
ACCEL = 2 * SLOPE                                             # slope = ½a

# ± on t² for each point (t² = t·t, so δ(t²) = 2·t·δt), then the steepest and
# shallowest lines that still pass through the first and last error bars.
T2_ERR = [2 * t * d for t, d in zip(T_AVG, HALF_RANGE)]
_dx = X_MARKS[-1] - X_MARKS[0]
SLOPE_STEEP = _dx / ((T2[-1] - T2_ERR[-1]) - (T2[0] + T2_ERR[0]))
SLOPE_SHALLOW = _dx / ((T2[-1] + T2_ERR[-1]) - (T2[0] - T2_ERR[0]))
ACCEL_ERR = (SLOPE_STEEP - SLOPE_SHALLOW)                     # = ½ × (2·slope range)

# Reading the slope off the drawn line with two far-apart points ON the line.
RUN_T2 = (0.50, 2.00)
RISE_X = tuple(round(SLOPE * t + INTERCEPT, 2) for t in RUN_T2)
RISE = round(RISE_X[1] - RISE_X[0], 2)
RUN = round(RUN_T2[1] - RUN_T2[0], 2)
SLOPE_READ = RISE / RUN

# Constant-acceleration roll (the cart in the animation obeys x = ½at²).
T_CROSS = [math.sqrt(2 * x / ACCEL) for x in X_MARKS]
DT_STEP = [T_CROSS[0]] + [b - a for a, b in zip(T_CROSS, T_CROSS[1:])]

# Numbers the script speaks — fail loudly if the data ever stops agreeing.
assert T_AVG == [0.68, 0.92, 1.15, 1.33, 1.49], T_AVG
assert T2 == [0.46, 0.85, 1.32, 1.77, 2.22], T2
assert f"{SLOPE:.2f}" == f"{SLOPE_READ:.2f}" == "0.45", (SLOPE, SLOPE_READ)
assert f"{ACCEL:.2f}" == "0.90", ACCEL
assert f"{ACCEL_ERR:.2f}" == "0.07", ACCEL_ERR
assert (RISE, RUN) == (0.67, 1.5), (RISE, RUN)
assert f"{DT_STEP[0]:.2f}" == "0.67" and 0.15 < DT_STEP[-1] < 0.18, DT_STEP
assert f"{HALF_RANGE[0]:.2f}" == "0.03"

# ---------------------------------------------------------------------------
# Script (spoken text — one entry per beat, in order)
# ---------------------------------------------------------------------------
SCRIPT_TEXT = {
    "hook": "Last week, the equations lived on paper. "
            "This week, you make a cart obey them. "
            "The cart has no opinion about your equations. It just rolls. "
            "You will need a ramp, a stopwatch, and one clever trick "
            "that turns a curve into a straight line. "
            "Let's walk through it before you ever touch the track.",
    "setup": "Here is the setup. "
             "A track, tilted at a shallow angle. "
             "The cart starts from rest, front on the release line, and that line is the origin. "
             "Down the ramp is positive. "
             "Tape marks sit at zero point two, point four, point six, point eight, and one meter.",
    "roll": "Now watch the clock. "
            "The marks are evenly spaced, but the cart keeps speeding up, "
            "so every step takes less time than the one before. "
            "The first stretch takes about two thirds of a second. "
            "The last takes about a sixth.",
    "table": "You time it three times at every mark, and average. "
             "That gives you a table. "
             "Units go in the header, not in every cell. "
             "And keep the decimals consistent. If you measure to the hundredth, "
             "a one is written one point zero zero. "
             "These averages are the data we will plot.",
    "curve": "Plot position against time, and the points curve upward. "
             "That curve is honest. It says the cart is accelerating. "
             "But try reading an acceleration off a bend. "
             "Good luck doing that by eye.",
    "move": "So here is the move. "
            "For a cart released from rest, the prediction is x equals one half a t squared. "
            "Position is proportional to time squared. "
            "So do not plot against t. Plot against t squared.",
    "slide": "Same five points. New horizontal axis. "
             "Watch them slide. "
             "The bend straightens out. "
             "Now the points line up.",
    "fit": "Draw the best-fit line. "
           "It does not have to touch every dot. "
           "It just has to pass close.",
    "slope": "Now read the slope. "
             "Pick two points on the line, far apart. "
             "Rise: zero point six seven meters. "
             "Run: one point five seconds squared. "
             "Rise over run is about zero point four five meters per second squared.",
    "trap": "Here is the trap. "
            "That slope is not the acceleration. "
            "Our equation says x equals one half a, times t squared. "
            "So the slope is one half a. "
            "Double it. "
            "Two times zero point four five is zero point nine zero meters per second squared. "
            "Forget the doubling, and you are off by a factor of two.",
    "spread": "One more honest thing. "
              "Your three trials never agree exactly. "
              "Half the range of those trials is your plus or minus. "
              "And the steepest and shallowest lines that still fit give a plus or minus on the acceleration. "
              "About zero point zero seven. "
              "That is not a flaw in your lab. It is part of the answer.",
    "recap": "So bring three things to the track. "
             "A prediction, made before you touch anything. "
             "A careful table, with units in the header. "
             "And two graphs: position against time, and position against t squared. "
             "Then go find out whether the cart obeys.",
}


def ends(key):
    """Cumulative fraction of the line spoken at the end of each sentence
    (by word count) — lets the picture follow the sentences without
    hardcoding any audio length."""
    sentences = [s for s in re.split(r"(?<=[.?!])\s+", SCRIPT_TEXT[key].strip()) if s]
    counts = [len(s.split()) for s in sentences]
    total, run, out = sum(counts), 0, []
    for c in counts:
        run += c
        out.append(run / total)
    return out


# ---------------------------------------------------------------------------
# Geometry, drawn to scale
# ---------------------------------------------------------------------------
ANG = math.radians(9)                      # a shallow tilt
SC = 8.4                                   # screen units per meter of track
P0 = np.array([-4.7, 1.55, 0.0])           # release line, on the track surface
DIR = np.array([math.cos(ANG), -math.sin(ANG), 0.0])   # down the ramp (+x)
NRM = np.array([math.sin(ANG), math.cos(ANG), 0.0])    # up out of the track
TRACK_LEN = 1.2                            # m
TRACK_T = 0.16                             # drawn thickness of the track, units


def surf(s):
    """Point on the track surface, s meters down the ramp from the release line."""
    return P0 + SC * s * DIR


def make_cart(angle=0.0):
    """Cart whose local origin (front, bottom) is submobject 0, so it can be
    placed exactly on a tape mark."""
    anchor = Dot(ORIGIN, radius=0.001).set_opacity(0)
    body = RoundedRectangle(corner_radius=0.06, width=1.2, height=0.4,
                            fill_color=LIGHT_BLUE, fill_opacity=1,
                            stroke_color=C_POS, stroke_width=3).move_to([-0.6, 0.42, 0])
    wheels = [Circle(radius=0.12, fill_color=INK, fill_opacity=1, stroke_width=0)
              .move_to([x, 0.12, 0]) for x in (-0.25, -0.95)]
    cart = VGroup(anchor, body, *wheels)
    cart.rotate(-angle, about_point=ORIGIN)
    return cart


def place_cart(cart, point):
    cart.shift(point - cart[0].get_center())
    return cart


# ---------------------------------------------------------------------------
# Plot geometry
# ---------------------------------------------------------------------------
PLOT_CENTER = np.array([-2.3, -0.1, 0.0])
PANEL_X = 4.35                             # right-hand readout column
PANEL_W = 4.0


def make_axes(xmax, xstep):
    ax = Axes(
        x_range=[0, xmax, xstep], y_range=[0, 1.2, 0.2],
        x_length=6.8, y_length=4.4, tips=False,
        axis_config={"color": INK, "stroke_width": 3, "include_numbers": False,
                     "tick_size": 0.07},
    )
    return ax.shift(PLOT_CENTER - ax.get_center())


def x_labels(ax, values, title):
    labs = VGroup(*[mono(f"{v:g}", 20, INK_SOFT).next_to(ax.c2p(v, 0), DOWN, buff=0.18)
                    for v in values])
    title.next_to(ax.x_axis.get_center(), DOWN, buff=0.78)
    return VGroup(ax.x_axis, labs, title)


def put(mob, y, x=PANEL_X):
    mob.move_to([x, y, 0])
    if mob.width > PANEL_W:
        mob.scale_to_fit_width(PANEL_W)
    return keep_in_frame(mob)


def dot_at(point, color=C_POS, radius=0.1):
    d = Dot(point, radius=radius, color=color)
    d.set_stroke(PAPER, width=2)
    d.set_z_index(5)
    return d


class CartLabPreview(NarratedScene):
    VIDEO_CODE = "PHY-U1-cart-lab-preview"
    TITLE = "The Cart Lab"
    SUBTITLE = "Physics · Unit 1 · Kinematics"
    SCRIPT = SCRIPT_TEXT

    def construct(self):
        self.beat_hook()
        self.beat_setup()
        self.beat_roll()
        self.beat_table()
        self.beat_curve()
        self.beat_move()
        self.beat_slide()
        self.beat_fit()
        self.beat_slope()
        self.beat_trap()
        self.beat_spread()
        self.beat_recap()
        self.end_card()

    # -- 1. hook ---------------------------------------------------------------
    def beat_hook(self):
        F = ends("hook")
        with self.narrate("hook") as b:
            formula = eq('x = ½<span foreground="%s">a</span>t^2' % C_ACC, size=84)
            formula.move_to([0, 0.9, 0])
            cap1 = mono("last week · on paper", 28, INK_SOFT).next_to(formula, DOWN, buff=0.6)
            self.play(FadeIn(formula, shift=UP * 0.2), FadeIn(cap1), run_time=b.span(F[0] * 0.8))

            b.until(F[0])
            track = Line([-6.0, -0.9, 0], [0.8, -0.9, 0], color=INK_SOFT, stroke_width=4)
            cart = place_cart(make_cart(0), np.array([-4.6, -0.9, 0.0]))
            cap2 = mono("this week · on a track", 28, INK_SOFT).move_to([-2.6, -2.0, 0])
            self.play(formula.animate.scale(0.5).move_to([0, 2.7, 0]),
                      FadeOut(cap1), FadeIn(track), FadeIn(cart), FadeIn(cap2),
                      run_time=b.span(F[1]))

            b.until(F[1])
            # real constant acceleration: distance grows as t²
            self.play(cart.animate.shift(RIGHT * 4.2), rate_func=lambda t: t * t,
                      run_time=b.span(F[2]))

            b.until(F[2])
            o = np.array([2.7, -2.0, 0.0])
            axes_hint = VGroup(Line(o, o + RIGHT * 3.5, color=INK_SOFT, stroke_width=3),
                               Line(o, o + UP * 3.1, color=INK_SOFT, stroke_width=3))
            curve = ParametricFunction(lambda u: o + np.array([3.4 * u, 2.9 * u * u, 0]),
                                       t_range=[0, 1], color=C_POS, stroke_width=5)
            straight = ParametricFunction(lambda u: o + np.array([3.4 * u, 2.9 * u, 0]),
                                          t_range=[0, 1], color=C_POS, stroke_width=5)
            lab1 = eq("x vs t", 24, INK_SOFT).move_to(o + np.array([1.7, -0.5, 0]))
            lab2 = eq("x vs t^2", 24, INK_SOFT).move_to(o + np.array([1.7, -0.5, 0]))
            self.play(FadeIn(axes_hint), Create(curve), FadeIn(lab1),
                      run_time=b.span(F[2] + (F[3] - F[2]) * 0.45))
            self.play(Transform(curve, straight), Transform(lab1, lab2),
                      run_time=b.span(F[3] * 0.98))
            b.until(F[3])
            self.play(Indicate(curve, color=C_HILITE), run_time=0.8)
            b.until(0.93)
            self.clear()

    # -- 2. the setup, to scale ---------------------------------------------------
    def beat_setup(self):
        F = ends("setup")
        self.track_items = VGroup()
        with self.narrate("setup") as b:
            low = surf(TRACK_LEN)
            high = surf(-0.12)
            under = lambda s: surf(s) - NRM * TRACK_T
            track = Polygon(high, low, under(TRACK_LEN), under(-0.12),
                            fill_color=PAPER_DEEP, fill_opacity=1,
                            stroke_color=INK_SOFT, stroke_width=3)
            floor_y = under(TRACK_LEN)[1]
            floor = Line([-5.9, floor_y, 0], [6.0, floor_y, 0], color=INK_SOFT, stroke_width=3)
            # a stack of books under the high end
            xa, xb = under(-0.05)[0], under(-0.05)[0] + 1.1
            ytop = lambda x: under(-0.12)[1] + (x - under(-0.12)[0]) * (-math.tan(ANG))
            books = Polygon([xa, floor_y, 0], [xb, floor_y, 0], [xb, ytop(xb), 0], [xa, ytop(xa), 0],
                            fill_color=PALE_BLUE, fill_opacity=1, stroke_color=INK_SOFT,
                            stroke_width=2)
            rules = VGroup(*[Line([xa, floor_y + k * (ytop(xa) - floor_y) / 3, 0],
                                  [xb, floor_y + k * (ytop(xa) - floor_y) / 3, 0],
                                  color=INK_SOFT, stroke_width=2) for k in (1, 2)])
            self.play(FadeIn(floor), FadeIn(books), FadeIn(rules), FadeIn(track),
                      run_time=b.span(F[1]))

            b.until(F[1])
            self.cart = place_cart(make_cart(ANG), surf(0))
            release = DashedLine(surf(0) - NRM * 0.12, surf(0) + NRM * 1.75,
                                 color=INK, stroke_width=3, dash_length=0.12)
            rel_label = mono("release line", 22, INK).next_to(release.get_end(), UP, buff=0.12)
            self.play(FadeIn(self.cart, shift=UP * 0.3), Create(release), FadeIn(rel_label),
                      run_time=b.span(F[2]))

            b.until(F[2])
            a0, a1 = surf(0.32) + NRM * 1.55, surf(0.88) + NRM * 1.55
            arrow = Arrow(a0, a1, buff=0, color=C_POS, stroke_width=4, max_tip_length_to_length_ratio=0.12)
            plus = mono("down the ramp is positive", 22, C_POS).move_to((a0 + a1) / 2 + UP * 0.85)
            self.play(GrowArrow(arrow), FadeIn(plus), run_time=b.span(F[3]))

            b.until(F[3])
            ticks, labels = VGroup(), VGroup()
            for x in X_MARKS:
                ticks.add(Line(surf(x), surf(x) + NRM * 0.34, color=C_POS, stroke_width=6))
                text = f"{x:.2f} m" if x == X_MARKS[-1] else f"{x:.2f}"
                labels.add(mono(text, 22, C_POS).move_to(surf(x) + NRM * 0.98))
            zero = mono("0", 22, C_POS).move_to(surf(0) + NRM * 0.98)
            self.add(zero)
            self.play(LaggedStart(*[AnimationGroup(FadeIn(t), FadeIn(l, shift=DOWN * 0.15))
                                    for t, l in zip(ticks, labels)], lag_ratio=0.5),
                      run_time=b.span(0.98))
            self.marks = VGroup(ticks, labels, zero)
            self.track_items = VGroup(track, floor, books, rules, release,
                                      rel_label, arrow, plus, ticks, labels, zero)
            self.cart.set_z_index(3)

    # -- 3. the roll: equal distances, shrinking times ------------------------------
    def beat_roll(self):
        F = ends("roll")
        with self.narrate("roll") as b:
            tau = ValueTracker(0.0)
            clock = mono("t = 0.00 s", 30, INK).move_to([5.0, 3.05, 0])
            tag = mono("slow motion", 20, INK_SOFT).move_to([5.0, 2.65, 0])

            # time-per-step row: brackets under the floor, dotted from each mark
            row_y = -1.15
            drops, brackets, step_labels = VGroup(), VGroup(), VGroup()
            for i, x in enumerate(X_MARKS):
                x0 = surf(X_MARKS[i - 1] if i else 0)[0]
                x1 = surf(x)[0]
                drops.add(DashedLine(surf(x) - NRM * TRACK_T, [x1, row_y + 0.15, 0],
                                     color=INK_SOFT, stroke_width=1.5, dash_length=0.08).set_opacity(0.7))
                br = VGroup(Line([x0 + 0.04, row_y, 0], [x1 - 0.04, row_y, 0], color=INK, stroke_width=3),
                            Line([x0 + 0.04, row_y - 0.1, 0], [x0 + 0.04, row_y + 0.1, 0], color=INK, stroke_width=3),
                            Line([x1 - 0.04, row_y - 0.1, 0], [x1 - 0.04, row_y + 0.1, 0], color=INK, stroke_width=3))
                brackets.add(br)
                step_labels.add(mono(f"{DT_STEP[i]:.2f} s", 22, INK).move_to([(x0 + x1) / 2, row_y - 0.45, 0]))
            drops.add(DashedLine(surf(0) - NRM * TRACK_T, [surf(0)[0], row_y + 0.15, 0],
                                 color=INK_SOFT, stroke_width=1.5, dash_length=0.08).set_opacity(0.7))
            row_cap = mono("time to cross each 0.20 m", 22, INK_SOFT).move_to([0.0, row_y - 1.15, 0])

            self.play(FadeIn(clock), FadeIn(tag), FadeIn(drops), FadeIn(row_cap),
                      run_time=b.span(F[0]))

            # live objects: cart, clock, step brackets that appear as each mark is crossed
            cart = self.cart
            cart.add_updater(lambda m: m.shift(
                surf(0.5 * ACCEL * tau.get_value() ** 2) - m[0].get_center()))
            clock.add_updater(lambda m: m.become(
                mono(f"t = {tau.get_value():.2f} s", 30, INK).move_to([5.0, 3.05, 0])))
            reveal = VGroup(brackets, step_labels)
            for i in range(len(X_MARKS)):
                for mob in (brackets[i], step_labels[i]):
                    mob.set_opacity(0)
                    mob.add_updater(lambda m, ti=T_CROSS[i]: m.set_opacity(1.0 if tau.get_value() >= ti else 0.0))
            self.add(brackets, step_labels)

            b.until(F[0])
            self.play(tau.animate.set_value(T_CROSS[-1]), rate_func=linear,
                      run_time=b.span(F[1] * 0.97))
            for mob in (cart, clock, *brackets, *step_labels):
                mob.clear_updaters()
            clock.become(mono(f"t = {T_CROSS[-1]:.2f} s", 30, INK).move_to([5.0, 3.05, 0]))
            for i in range(len(X_MARKS)):
                brackets[i].set_opacity(1)
                step_labels[i].set_opacity(1)

            b.until(F[1])
            self.play(Indicate(step_labels[0], color=C_HILITE, scale_factor=1.3), run_time=1.0)
            b.until(F[2])
            self.play(Indicate(step_labels[-1], color=C_HILITE, scale_factor=1.3), run_time=1.0)
            b.until(0.93)
            self.clear()

    # -- 4. the data table -------------------------------------------------------------
    def beat_table(self):
        F = ends("table")
        COLX = [-4.4, -2.2, 0.0, 2.2, 4.4]
        ROW_Y = [1.15 - 0.68 * i for i in range(5)]
        with self.narrate("table") as b:
            heads = [("Position", "x (m)"), ("Trial 1", "t (s)"), ("Trial 2", "t (s)"),
                     ("Trial 3", "t (s)"), ("Average", "t (s)")]
            header, units = VGroup(), VGroup()
            for cx, (name, unit) in zip(COLX, heads):
                header.add(mono(name, 22, INK).move_to([cx, 2.5, 0]))
                units.add(mono(unit, 22, INK_SOFT).move_to([cx, 2.02, 0]))
            rule_top = Line([-5.5, 1.68, 0], [5.5, 1.68, 0], color=INK, stroke_width=2)
            rule_bot = Line([-5.5, -2.0, 0], [5.5, -2.0, 0], color=INK_SOFT, stroke_width=2)
            band = Rectangle(width=2.1, height=3.5, fill_color=PALE_BLUE, fill_opacity=0.55,
                             stroke_width=0).move_to([COLX[4], (1.68 - 2.0) / 2, 0]).set_z_index(-1)

            rows = []
            self.avg_cells = []
            for i in range(5):
                cells = VGroup(mono(f"{X_MARKS[i]:.2f}", 28, C_POS).move_to([COLX[0], ROW_Y[i], 0]))
                for j in range(3):
                    cells.add(mono(f"{TRIALS[i][j]:.2f}", 28, INK).move_to([COLX[1 + j], ROW_Y[i], 0]))
                avg = mono(f"{T_AVG[i]:.2f}", 28, C_POS).move_to([COLX[4], ROW_Y[i], 0])
                cells.add(avg)
                self.avg_cells.append(avg)
                rows.append(cells)

            self.play(FadeIn(header), FadeIn(units), Create(rule_top), Create(rule_bot),
                      run_time=b.span(F[0] * 0.4))
            self.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.15) for r in rows], lag_ratio=0.4),
                      run_time=b.span(F[0]))

            b.until(F[1])
            self.play(Indicate(VGroup(*[r[1:4] for r in rows]), color=C_HILITE, scale_factor=1.05),
                      run_time=1.0)

            b.until(F[1] + 0.02)
            unit_box = Rectangle(width=11.1, height=0.5, color=C_HILITE, stroke_width=3).move_to([0, 2.02, 0])
            note1 = mono("units in the header", 22, C_HILITE).move_to([0, -2.65, 0])
            self.play(Create(unit_box), FadeIn(note1), run_time=b.span(F[2]))

            b.until(F[2])
            col_box = SurroundingRectangle(VGroup(*[r[0] for r in rows]), color=C_HILITE,
                                           buff=0.16, stroke_width=3)
            note2 = mono("two decimals, always: 1.00, not 1", 22, C_HILITE).move_to([0, -2.65, 0])
            self.play(FadeOut(unit_box), FadeOut(note1), Create(col_box), FadeIn(note2),
                      run_time=b.span(F[3] * 0.9))

            b.until(F[3])
            self.play(FadeOut(col_box), FadeOut(note2), FadeIn(band), run_time=b.span(F[4] * 0.97))
            self.table_junk = VGroup(header, units, rule_top, rule_bot, band,
                                     *[VGroup(*r[:4]) for r in rows], *[])
            self.table_avg_group = VGroup(*self.avg_cells)

    # -- 5. x vs t: a curve --------------------------------------------------------------
    def beat_curve(self):
        F = ends("curve")
        with self.narrate("curve") as b:
            self.ax1 = ax1 = make_axes(1.8, 0.5)
            self.xg1 = x_labels(ax1, [0.5, 1.0, 1.5], mono("Time t (s)", 24, INK))
            ylabs = VGroup(*[mono(f"{v:.1f}", 20, INK_SOFT).next_to(ax1.c2p(0, v), LEFT, buff=0.15)
                             for v in (0.2, 0.4, 0.6, 0.8, 1.0)])
            ytitle = mono("Position x (m)", 24, INK).next_to(ax1.y_axis.get_top(), UP, buff=0.25,
                                                             aligned_edge=LEFT).shift(LEFT * 0.3)
            zero = mono("0", 20, INK_SOFT).next_to(ax1.c2p(0, 0), DL, buff=0.12)
            origin_ring = Circle(radius=0.07, color=INK_SOFT, stroke_width=2).move_to(ax1.c2p(0, 0))
            self.yg = VGroup(ax1.y_axis, ylabs, ytitle, zero, origin_ring)

            dots = VGroup(*[dot_at(c.get_center()) for c in self.avg_cells])
            self.add(dots)
            self.dots = dots
            targets = [ax1.c2p(t, x) for t, x in zip(T_AVG, X_MARKS)]
            self.play(FadeOut(self.table_junk), FadeOut(self.table_avg_group), run_time=0.6)
            self.play(FadeIn(self.xg1), FadeIn(self.yg),
                      *[d.animate.move_to(p) for d, p in zip(dots, targets)],
                      run_time=b.span(F[0]))

            f = lambda t: SLOPE * t * t + INTERCEPT
            curve = ax1.plot(f, x_range=[0, 1.62], color=BRIGHT, stroke_width=5)
            self.curve = curve
            self.play(Create(curve), run_time=b.span(F[1] * 0.85))
            panel_a = VGroup(display("Curved:", 40, INK), body("the cart is accelerating.", 28, INK))
            panel_a.arrange(DOWN, buff=0.18, aligned_edge=LEFT)
            put(panel_a, 1.4)
            self.play(FadeIn(panel_a, shift=LEFT * 0.2), run_time=0.8)

            b.until(F[1])
            tp = ValueTracker(0.25)

            def tangent():
                t = tp.get_value()
                y, s, dt = f(t), 2 * SLOPE * t, 0.3
                return Line(ax1.c2p(t - dt, y - s * dt), ax1.c2p(t + dt, y + s * dt),
                            color=C_HILITE, stroke_width=6)

            tan = always_redraw(tangent)
            panel_b = VGroup(display("But how much?", 40, C_ACC),
                             body("The slope changes", 28, INK), body("at every point.", 28, INK))
            panel_b.arrange(DOWN, buff=0.18, aligned_edge=LEFT)
            put(panel_b, -1.1)
            self.add(tan)
            self.play(FadeIn(panel_b, shift=LEFT * 0.2), tp.animate.set_value(1.35),
                      run_time=b.span(F[2]), rate_func=linear)

            b.until(F[2])
            self.play(tp.animate.set_value(0.6), run_time=b.span(0.97), rate_func=smooth)
            tan.clear_updaters()
            self.play(FadeOut(tan), run_time=0.4)
            self.panel = VGroup(panel_a, panel_b)

    # -- 6. the move: x = ½at², so plot against t² ----------------------------------------
    def beat_move(self):
        F = ends("move")
        with self.narrate("move") as b:
            self.play(FadeOut(self.panel), run_time=b.span(F[0]))
            formula = eq('x = ½<span foreground="%s">a</span>t^2' % C_ACC, size=58)
            put(formula, 1.8)
            b.until(F[0])
            self.play(FadeIn(formula, shift=UP * 0.2), run_time=b.span(F[1]))
            prop = eq("x ∝ t^2", size=58, color=C_POS)
            put(prop, 0.4)
            b.until(F[1])
            self.play(FadeIn(prop, shift=UP * 0.2), run_time=b.span(F[2]))
            note = VGroup(eq("plot  x  vs  t^2", size=40, color=INK))
            put(note, -1.1)
            box = SurroundingRectangle(note, color=C_HILITE, buff=0.22, stroke_width=3)
            b.until(F[2])
            self.play(FadeIn(note), Create(box), run_time=b.span(F[3] * 0.9))
            self.play(Indicate(self.xg1[2], color=C_HILITE), run_time=0.8)
            self.panel = VGroup(formula, prop, note, box)

    # -- 7. the slide: same points, t² axis ----------------------------------------------
    def beat_slide(self):
        F = ends("slide")
        with self.narrate("slide") as b:
            ax1 = self.ax1
            self.ax2 = ax2 = make_axes(2.5, 0.5)
            ax2.shift(ax1.c2p(0, 0) - ax2.c2p(0, 0))
            self.xg2 = x_labels(ax2, [0.5, 1.0, 1.5, 2.0, 2.5],
                                eq("t^2 (s^2)", size=26, color=INK))
            old = [ax1.c2p(t, x) for t, x in zip(T_AVG, X_MARKS)]
            new = [ax2.c2p(t2, x) for t2, x in zip(T2, X_MARKS)]
            ghosts = VGroup(*[DashedLine(o, n, color=INK_SOFT, stroke_width=2, dash_length=0.1).set_opacity(0.8)
                              for o, n in zip(old, new)])

            self.play(FadeIn(ghosts), FadeOut(self.xg1), FadeIn(self.xg2), run_time=b.span(F[0]))
            b.until(F[0])
            self.play(*[d.animate.move_to(p) for d, p in zip(self.dots, new)],
                      FadeOut(self.curve), FadeOut(self.panel),
                      run_time=b.span(F[2]), rate_func=smooth)
            b.until(F[2])
            self.play(FadeOut(ghosts), run_time=0.5)
            straight = body("A straight line.", 34, C_POS)
            put(straight, 0.3)
            self.play(FadeIn(straight, shift=LEFT * 0.2), run_time=0.8)
            self.panel = VGroup(straight)

    # -- 8. the best-fit line -------------------------------------------------------------
    def beat_fit(self):
        F = ends("fit")
        with self.narrate("fit") as b:
            ax2 = self.ax2
            self.fit_line = line = ax2.plot(lambda T: SLOPE * T + INTERCEPT, x_range=[0, 2.4],
                                            color=BRIGHT, stroke_width=5)
            line.set_z_index(1)
            self.play(Create(line), run_time=b.span(F[0]))
            b.until(F[0])
            self.play(FadeOut(self.panel), run_time=0.4)
            title = display("Best-fit line", 38, INK)
            sub1 = body("Passes near the points.", 28, INK)
            sub2 = body("Not connect-the-dots.", 28, INK_SOFT)
            panel = VGroup(title, sub1, sub2).arrange(DOWN, buff=0.2, aligned_edge=LEFT)
            put(panel, 0.5)
            self.play(FadeIn(panel, shift=LEFT * 0.2), run_time=b.span(F[1]))
            b.until(F[1])
            self.play(Indicate(self.dots, color=C_HILITE, scale_factor=1.35), run_time=b.span(F[2]))
            self.panel = panel

    # -- 9. read the slope ---------------------------------------------------------------
    def beat_slope(self):
        F = ends("slope")
        with self.narrate("slope") as b:
            ax2 = self.ax2
            self.play(FadeOut(self.panel), run_time=0.4)
            head = mono("slope = rise / run", 28, INK)
            put(head, 2.55)
            self.play(FadeIn(head), run_time=b.span(F[0]))

            b.until(F[0])
            pa = ax2.c2p(RUN_T2[0], RISE_X[0])
            pb = ax2.c2p(RUN_T2[1], RISE_X[1])
            corner = np.array([pb[0], pa[1], 0.0])
            ring_a = Dot(pa, radius=0.09, color=C_HILITE).set_z_index(6)
            ring_b = Dot(pb, radius=0.09, color=C_HILITE).set_z_index(6)
            self.play(FadeIn(ring_a, scale=2), FadeIn(ring_b, scale=2), run_time=b.span(F[1]))

            b.until(F[1])
            leg_rise = DashedLine(corner, pb, color=C_HILITE, stroke_width=4, dash_length=0.1)
            rise_lab = mono(f"rise = {RISE:.2f} m", 22, INK).next_to(leg_rise, RIGHT, buff=0.15)
            self.play(Create(leg_rise), FadeIn(rise_lab), run_time=b.span(F[2]))

            b.until(F[2])
            leg_run = DashedLine(pa, corner, color=C_HILITE, stroke_width=4, dash_length=0.1)
            run_lab = eq(f"run = {RUN:.2f} s^2", 22, INK).next_to(leg_run, DOWN, buff=0.15)
            line2 = eq(f"= {RISE:.2f} m / {RUN:.2f} s^2", size=30, color=INK)
            put(line2, 1.85)
            self.play(Create(leg_run), FadeIn(run_lab), FadeIn(line2), run_time=b.span(F[3]))

            b.until(F[3])
            line3 = eq(f"= {SLOPE_READ:.2f} m/s^2", size=44, color=C_POS)
            put(line3, 1.0)
            self.play(FadeIn(line3, shift=UP * 0.2), run_time=b.span(0.97))
            self.slope_head, self.slope_l2, self.slope_l3 = head, line2, line3
            self.slope_marks = VGroup(ring_a, ring_b, leg_rise, rise_lab, leg_run, run_lab)

    # -- 10. the trap: the slope is half of a ---------------------------------------------
    def beat_trap(self):
        F = ends("trap")
        with self.narrate("trap") as b:
            readout = eq(f"slope = {SLOPE_READ:.2f} m/s^2", size=30, color=C_POS)
            put(readout, 2.55)
            # The triangle stays; its two labels would crowd the working that follows.
            rise_lab, run_lab = self.slope_marks[3], self.slope_marks[5]
            self.slope_marks.remove(rise_lab, run_lab)
            self.play(FadeOut(self.slope_head), FadeOut(self.slope_l2),
                      FadeOut(rise_lab), FadeOut(run_lab),
                      ReplacementTransform(self.slope_l3, readout),
                      run_time=b.span(F[0]))
            self.slope_l3 = readout

            b.until(F[0])
            not_a = eq("≠ a", size=44, color=C_ACC)
            put(not_a, 1.75)
            self.play(FadeIn(not_a, scale=1.4), run_time=0.5)
            self.play(Indicate(self.slope_l3, color=C_ACC), run_time=b.span(F[1]))

            b.until(F[1])
            # One line of text so the spacing is the font's own; glyphs 2-3 are "½a".
            parts = eq(f'x = <span foreground="{C_ACC}">½a</span> · t^2', size=36)
            put(parts, 1.15)
            under = Underline(parts[2:4], color=C_ACC, stroke_width=4, buff=0.1)
            under_lab = mono("the slope", 22, C_ACC).next_to(under, DOWN, buff=0.12)
            self.play(FadeOut(not_a), FadeIn(parts), run_time=b.span(F[1] + (F[2] - F[1]) * 0.6))
            self.play(Create(under), FadeIn(under_lab), run_time=b.span(F[2]))

            b.until(F[2])
            half = eq("slope = ½a", size=36, color=INK)
            put(half, -0.1)
            self.play(FadeIn(half, shift=UP * 0.15), run_time=b.span(F[3]))

            b.until(F[3])
            double = eq("a = 2 × slope", size=36, color=C_ACC)
            put(double, -0.85)
            self.play(FadeIn(double, shift=UP * 0.15), run_time=b.span(F[4]))

            b.until(F[4])
            calc = eq(f"a = 2 × {SLOPE_READ:.2f}", size=36, color=INK)
            put(calc, -1.55)
            self.play(FadeIn(calc, shift=UP * 0.15), run_time=0.8)
            result = eq(f"a = {ACCEL:.2f} m/s^2", size=38, color=C_ACC)
            put(result, -2.4)
            frame = SurroundingRectangle(result, color=C_ACC, buff=0.26, stroke_width=4)
            self.play(FadeIn(result, shift=UP * 0.15), Create(frame), run_time=b.span(F[5]))

            b.until(F[5])
            self.play(Indicate(result, color=C_ACC, scale_factor=1.12), run_time=b.span(0.97))
            self.trap_junk = VGroup(self.slope_l3, parts, under, under_lab, half, double, calc,
                                    result, frame, self.slope_marks)

    # -- 11. honest scatter: ± ---------------------------------------------------------------
    def beat_spread(self):
        F = ends("spread")
        with self.narrate("spread") as b:
            ax2 = self.ax2
            self.play(FadeOut(self.trap_junk), run_time=b.span(F[0]))
            b.until(F[0])

            # error bars: ± on t² for each point, from the half-range of its three trials
            bars = VGroup()
            for t2, x, e in zip(T2, X_MARKS, T2_ERR):
                a, c = ax2.c2p(t2 - e, x), ax2.c2p(t2 + e, x)
                bars.add(VGroup(Line(a, c, color=INK, stroke_width=3.5),
                                Line(a + DOWN * 0.14, a + UP * 0.14, color=INK, stroke_width=3.5),
                                Line(c + DOWN * 0.14, c + UP * 0.14, color=INK, stroke_width=3.5)))
            trials = mono("trials  " + "  ".join(f"{t:.2f}" for t in TRIALS[0]), 20, INK_SOFT)
            put(trials, 2.55)
            avg = mono(f"{T_AVG[0]:.2f} ± {HALF_RANGE[0]:.2f} s", 36, INK)
            put(avg, 1.85)
            rule = mono("± = half the range", 22, INK_SOFT)
            put(rule, 1.25)
            self.play(FadeIn(trials), FadeIn(avg, shift=UP * 0.1),
                      LaggedStart(*[Create(bar) for bar in bars], lag_ratio=0.15),
                      run_time=b.span(F[1]))
            self.play(FadeIn(rule), run_time=0.6)

            b.until(F[2])
            lo_t, hi_t = 0.3, 2.4
            steep_pt = (T2[0] + T2_ERR[0], X_MARKS[0])
            shal_pt = (T2[0] - T2_ERR[0], X_MARKS[0])
            steep = DashedLine(ax2.c2p(lo_t, steep_pt[1] + SLOPE_STEEP * (lo_t - steep_pt[0])),
                               ax2.c2p(hi_t, steep_pt[1] + SLOPE_STEEP * (hi_t - steep_pt[0])),
                               color=C_HILITE, stroke_width=4.5, dash_length=0.14)
            shallow = DashedLine(ax2.c2p(lo_t, shal_pt[1] + SLOPE_SHALLOW * (lo_t - shal_pt[0])),
                                 ax2.c2p(hi_t, shal_pt[1] + SLOPE_SHALLOW * (hi_t - shal_pt[0])),
                                 color=C_HILITE, stroke_width=4.5, dash_length=0.14)
            lines_note = body("steepest and shallowest", 24, C_HILITE)
            lines_note2 = body("lines that still fit", 24, C_HILITE)
            note = VGroup(lines_note, lines_note2).arrange(DOWN, buff=0.1, aligned_edge=LEFT)
            put(note, 0.2)
            self.play(Create(steep), Create(shallow), FadeIn(note), run_time=b.span(F[3]))

            b.until(F[3])
            result = eq(f"a = {ACCEL:.2f} ± {ACCEL_ERR:.2f}", size=34, color=C_ACC)
            unit = eq("m/s^2", size=30, color=C_ACC)
            res = VGroup(result, unit).arrange(DOWN, buff=0.15)
            put(res, -1.6)
            frame = SurroundingRectangle(res, color=C_ACC, buff=0.26, stroke_width=4)
            self.play(FadeIn(res, shift=UP * 0.15), Create(frame), run_time=b.span(F[4]))

            b.until(F[4])
            self.play(Indicate(res, color=C_ACC, scale_factor=1.1), run_time=b.span(0.95))
            self.play(Indicate(bars, color=C_HILITE, scale_factor=1.05), run_time=b.span(0.99))

    # -- 12. recap ---------------------------------------------------------------------------
    def beat_recap(self):
        F = ends("recap")
        with self.narrate("recap") as b:
            self.clear(run_time=0.8)
            items = [
                ("1", "A prediction", eq("x = ½at^2 — made before the first run", size=24, color=INK_SOFT)),
                ("2", "A careful table", mono("units in headers · two decimals · three trials", 22, INK_SOFT)),
                ("3", "Two graphs", mono("x vs t   and   x vs t²", 22, INK_SOFT)),
            ]
            ys = [1.7, 0.0, -1.7]
            rows = []
            for (num, title, detail), y in zip(items, ys):
                disc = Circle(radius=0.38, fill_color=BLUE, fill_opacity=1, stroke_width=0)
                n = mono(num, 30, PAPER).move_to(disc)
                head = display(title, 42, INK)
                detail.set_color(INK_SOFT)
                text = VGroup(head, detail).arrange(DOWN, buff=0.16, aligned_edge=LEFT)
                row = VGroup(VGroup(disc, n), text).arrange(RIGHT, buff=0.45)
                row.move_to([-1.0, y, 0])
                row.shift(RIGHT * (-5.4 - row.get_left()[0]))
                rows.append(row)

            # tiny icons for the two graphs
            o1 = np.array([2.6, -2.1, 0.0])
            o2 = np.array([4.6, -2.1, 0.0])
            icon_curve = VGroup(
                Line(o1, o1 + RIGHT * 1.4, color=INK_SOFT, stroke_width=3),
                Line(o1, o1 + UP * 1.2, color=INK_SOFT, stroke_width=3),
                ParametricFunction(lambda u: o1 + np.array([1.3 * u, 1.1 * u * u, 0]),
                                   t_range=[0, 1], color=C_POS, stroke_width=5))
            icon_line = VGroup(
                Line(o2, o2 + RIGHT * 1.4, color=INK_SOFT, stroke_width=3),
                Line(o2, o2 + UP * 1.2, color=INK_SOFT, stroke_width=3),
                ParametricFunction(lambda u: o2 + np.array([1.3 * u, 1.1 * u, 0]),
                                   t_range=[0, 1], color=C_POS, stroke_width=5))

            b.until(F[0])
            self.play(FadeIn(rows[0], shift=RIGHT * 0.3), run_time=b.span(F[1]))
            b.until(F[1])
            self.play(FadeIn(rows[1], shift=RIGHT * 0.3), run_time=b.span(F[2]))
            b.until(F[2])
            self.play(FadeIn(rows[2], shift=RIGHT * 0.3), Create(icon_curve),
                      run_time=b.span(F[2] + (F[3] - F[2]) * 0.45))
            self.play(Create(icon_line), run_time=b.span(F[3] * 0.98))
            b.until(F[3])
            self.play(*[Indicate(r[0][0], color=C_HILITE, scale_factor=1.25) for r in rows],
                      run_time=b.span(0.97))
