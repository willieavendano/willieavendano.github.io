"""
phy_u1_motion_graphs.py — Manim CE scene: MotionGraphs
======================================================

Video code: PHY-U1-motion-graphs.  Serves the Unit 1 Week 1 "Slope Chain" slides
and the Week 2 "Uniform Acceleration" slides.

One idea: each motion graph is the slope of the one above it.

A cart on a track (top) and three stacked graphs (x-t, v-t, a-t) that share one
time axis.  One ValueTracker holds the clock; the cart, the three tracing dots, the
cursor and the live readouts are all computed from the same kinematics functions,
so the picture cannot disagree with the numbers.

Three runs (numbers below): constant velocity, speeding up from rest, and slowing
down while still moving forward.  In run 2 a tangent line on x-t is read off and
carried down to v-t, then the slope of the v-t ramp is carried down to a-t.
"""

from types import SimpleNamespace

import numpy as np

from cushman import *

# ---------------------------------------------------------------------------
# Physics: three runs, all x(t) = v0 t + 1/2 a t^2, v(t) = v0 + a t, x(0) = 0.
# ---------------------------------------------------------------------------


def _c(sym, color):
    return f'<span foreground="{color}">{sym}</span>'


class Run:
    def __init__(self, n, title, v0, a, T, x_hi, x_ticks, v_hi, v_ticks, given):
        self.n, self.title, self.v0, self.a, self.T = n, title, v0, a, T
        self.x_hi, self.x_ticks, self.v_hi, self.v_ticks = x_hi, x_ticks, v_hi, v_ticks
        self.given = given

    def x(self, t):
        return self.v0 * t + 0.5 * self.a * t * t

    def v(self, t):
        return self.v0 + self.a * t

    def acc(self, t):
        return self.a

    @property
    def x_final(self):
        return self.x(self.T)


RUN1 = Run(1, "Constant velocity", v0=2.0, a=0.0, T=5.0,
           x_hi=11, x_ticks=[0, 5, 10], v_hi=4, v_ticks=[0, 2, 4],
           given=[_c("v", C_VEL) + " = 2 m/s", _c("a", C_ACC) + " = 0"])
RUN2 = Run(2, "Speeding up", v0=0.0, a=2.0, T=5.0,
           x_hi=26, x_ticks=[0, 10, 20], v_hi=11, v_ticks=[0, 5, 10],
           given=[_c("v_i", C_VEL) + " = 0", _c("a", C_ACC) + " = +2.0 m/s^2"])
RUN3 = Run(3, "Slowing down", v0=8.0, a=-2.0, T=4.0,
           x_hi=18, x_ticks=[0, 8, 16], v_hi=9, v_ticks=[0, 4, 8],
           given=[_c("v_i", C_VEL) + " = 8 m/s", _c("a", C_ACC) + " = −2.0 m/s^2"])

A_LO, A_HI, A_TICKS = -3.0, 3.0, [-2, 0, 2]

# ---------------------------------------------------------------------------
# Layout (frame is 14.22 x 8; keep a 0.4 margin, so x in +-6.7, y in +-3.6).
# ---------------------------------------------------------------------------
PX0, PW = -5.4, 6.4                       # graph panels: left edge, width
PANEL_GEOM = {                            # name: (top, height)
    "x": (2.0, 2.0),
    "v": (-0.25, 1.3),
    "a": (-1.8, 1.1),
}
RC_X = 1.75                               # left edge of the readout column
TAG_X, TAG_TOP = 3.45, 3.5                # run tag, top right

TRACK_X0, TRACK_LEN, TRACK_Y = -5.4, 8.0, 2.5
CART_X0, CART_SPAN = -5.0, 6.8            # cart centre at 0 m and at the final x
ARROW_V, ARROW_A = 0.12, 0.30             # arrow length per m/s and per m/s^2

HILITE_TIME = {"x": 1.0, "x2": 4.0}       # run-2 tangent instants (s)


def fmt(val, signed=False):
    if abs(val) < 0.05:
        val = 0.0
    s = f"{val:+.1f}" if signed and val != 0 else f"{val:.1f}"
    return s.replace("-", "−")


class Panel:
    """One graph panel: maps (t, y) in data units to screen coordinates."""

    def __init__(self, key, tmax, lo, hi, ticks, color):
        self.key, self.tmax, self.lo, self.hi = key, tmax, lo, hi
        self.ticks, self.color = ticks, color
        self.top, self.h = PANEL_GEOM[key]
        self.bottom = self.top - self.h
        self.centre_y = self.top - self.h / 2

    def c2p(self, t, y):
        return np.array([PX0 + t / self.tmax * PW,
                         self.bottom + (y - self.lo) / (self.hi - self.lo) * self.h, 0.0])

    def frame(self, time_labels=False):
        g = VGroup()
        bg = Rectangle(width=PW, height=self.h, fill_color=PAPER_DEEP, fill_opacity=1,
                       stroke_color=LINE, stroke_width=1.5)
        bg.move_to([PX0 + PW / 2, self.centre_y, 0])
        g.add(bg)
        for s in range(1, int(self.tmax) + 1):                       # shared time grid
            g.add(Line(self.c2p(s, self.lo), self.c2p(s, self.hi), color=LINE, stroke_width=1.5))
        for y in self.ticks:                                         # value grid + labels
            g.add(Line(self.c2p(0, y), self.c2p(self.tmax, y), color=LINE, stroke_width=1.5))
            lab = mono(fmt(y).replace(".0", "") if y else "0", 15, INK_SOFT)
            lab.move_to(self.c2p(0, y) + LEFT * 0.22)
            g.add(lab)
        g.add(Line(self.c2p(0, self.lo), self.c2p(0, self.hi), color=INK_SOFT, stroke_width=2))
        g.add(Line(self.c2p(0, 0), self.c2p(self.tmax, 0), color=INK_SOFT, stroke_width=2))
        if time_labels:
            for s in range(0, int(self.tmax) + 1):
                lab = mono(str(s), 15, INK_SOFT)
                lab.move_to(self.c2p(s, self.lo) + DOWN * 0.22)
                g.add(lab)
        return g


class MotionGraphs(NarratedScene):
    VIDEO_CODE = "PHY-U1-motion-graphs"
    TITLE = "Motion Graphs"
    SUBTITLE = "Physics · Unit 1 · Kinematics"

    SCRIPT = {
        "hook": (
            "Every moving thing, from a roller coaster to a car merging onto I ninety five, "
            "leaves behind the same three fingerprints. Three graphs. And here's the secret. "
            "They aren't three separate stories. Each one is the slope of the one above it. "
            "Let's watch it happen."
        ),
        "meet": (
            "Meet the cart. Underneath it, three graphs sharing one clock. Position versus time. "
            "Velocity versus time. And acceleration versus time. A dot on each graph will trace "
            "out exactly what the cart is doing."
        ),
        "run1": (
            "Run one. The cart rolls at a steady two meters per second. Position climbs in a "
            "straight ramp, the same distance every second. Velocity is a flat line at two. "
            "And acceleration? Sitting on zero. Nothing is changing, so nothing is accelerating."
        ),
        "run1_slope": (
            "Now look at that ramp. Go over two seconds, up four meters. Four meters in two "
            "seconds is two meters per second. The slope of the position graph is the velocity. "
            "That's the whole idea. Everything else is just this, again."
        ),
        "run2": (
            "Run two. Same cart, but now it starts from rest and speeds up, two meters per "
            "second squared. Every second, its velocity grows by two. Watch the top graph bend. "
            "It curves upward, because every second the cart covers more ground than the last. "
            "Velocity is a straight ramp. Acceleration is a flat line above zero."
        ),
        "tan1": (
            "Freeze it at one second. Lay a tangent line on the position curve. Its slope is two "
            "meters per second. Now carry that number down. There it is, on the velocity graph. "
            "Same number, one floor lower."
        ),
        "tan2": (
            "Again, at four seconds. The tangent is much steeper. Its slope is eight meters per "
            "second. And the velocity point sits way higher. Steeper slope up top, taller point "
            "below."
        ),
        "acc": (
            "One floor down, same trick. Take the slope of the velocity ramp. Up six meters per "
            "second, over three seconds. That's two meters per second squared. And that is exactly "
            "the height of the acceleration line. So uniform acceleration has a signature. "
            "A flat a t line. A straight v t ramp. A curved x t graph."
        ),
        "run3": (
            "Run three. This is the one that trips people up. The cart starts at eight meters per "
            "second, with an acceleration of negative two. Position keeps rising, but flatter and "
            "flatter. Velocity ramps down. And the acceleration line sits below zero."
        ),
        "trap": (
            "So does negative acceleration mean moving backward? No. Look at the cart. It never "
            "turns around. Velocity stays positive until the cart stops at four seconds. "
            "Acceleration doesn't tell you which way you're going. It tells you how your velocity "
            "is changing. When v and a have opposite signs, you're slowing down."
        ),
        "recap": (
            "So here's the chain. Position, velocity, acceleration. Each graph is the slope of "
            "the one above it. Next time you see a curve, don't just look at it. Take its slope."
        ),
    }

    # ------------------------------------------------------------------ build
    def build_run(self, run):
        """Everything for one run. `base` = static scenery, `live` = objects driven
        by the clock tracker `t`.  `tr` is how much of each trace is drawn."""
        v = SimpleNamespace(run=run)
        v.t, v.tr = ValueTracker(0.0), ValueTracker(0.0)
        T = run.T
        v.px = Panel("x", T, 0, run.x_hi, run.x_ticks, C_POS)
        v.pv = Panel("v", T, 0, run.v_hi, run.v_ticks, C_VEL)
        v.pa = Panel("a", T, A_LO, A_HI, A_TICKS, C_ACC)
        panels = [v.px, v.pv, v.pa]
        cart_x = lambda m: CART_X0 + m * CART_SPAN / run.x_final  # noqa: E731
        v.cart_x = cart_x

        # --- track with metre ticks --------------------------------------------
        track = VGroup(Line([TRACK_X0, TRACK_Y, 0], [TRACK_X0 + TRACK_LEN, TRACK_Y, 0],
                            color=INK, stroke_width=4))
        for m in run.x_ticks:
            px = cart_x(m)
            track.add(Line([px, TRACK_Y, 0], [px, TRACK_Y - 0.1, 0], color=INK, stroke_width=3))
            track.add(mono(f"{m} m" if m == run.x_ticks[-1] else str(m), 15, INK_SOFT)
                      .move_to([px, TRACK_Y - 0.27, 0]))
        chassis = RoundedRectangle(width=0.72, height=0.28, corner_radius=0.06, fill_color=BLUE,
                                fill_opacity=1, stroke_width=0)
        wheels = VGroup(*[Circle(radius=0.075, fill_color=INK, fill_opacity=1, stroke_width=0)
                          for _ in range(2)])
        chassis.move_to([0, TRACK_Y + 0.075 + 0.14, 0])
        wheels[0].move_to(chassis.get_bottom() + LEFT * 0.2)
        wheels[1].move_to(chassis.get_bottom() + RIGHT * 0.2)
        cart = VGroup(chassis, wheels)
        cart.set_x(cart_x(0))
        cart.add_updater(lambda m: m.set_x(cart_x(run.x(v.t.get_value()))))
        v.cart = cart
        v.track = track

        frames = VGroup(v.px.frame(), v.pv.frame(), v.pa.frame(time_labels=True))
        v.frames = frames

        # --- graph names (right column) ---------------------------------------
        def name_at(panel, text, color, dy):
            return mono(text, 19, color).move_to([RC_X, panel.centre_y + dy, 0], aligned_edge=LEFT)

        v.names = VGroup(
            name_at(v.px, "x–t  position", C_POS, 0.75),
            name_at(v.pv, "v–t  velocity", C_VEL, 0.42),
            name_at(v.pa, "a–t  acceleration", C_ACC, 0.36),
        )
        v.rows = {  # y of the live readout and the highlight rows, per panel
            "x": (v.px.centre_y + 0.3, [v.px.centre_y - 0.22, v.px.centre_y - 0.62]),
            "v": (v.pv.centre_y + 0.0, [v.pv.centre_y - 0.42]),
            "a": (v.pa.centre_y + 0.0, [v.pa.centre_y - 0.36]),
        }

        # --- run tag (top right) ------------------------------------------------
        tag = VGroup(mono(f"RUN {run.n}", 17, INK_SOFT), body(run.title, 25, INK),
                     *[eq(g, 20) for g in run.given])
        tag.arrange(DOWN, aligned_edge=LEFT, buff=0.1)
        tag.move_to([TAG_X, TAG_TOP, 0], aligned_edge=UL)
        v.tag = tag

        # --- live objects ---------------------------------------------------------
        def trace(panel, fn):
            def make():
                tt = max(v.tr.get_value(), 1e-3)
                pts = [panel.c2p(s, fn(s)) for s in np.linspace(0, tt, max(2, int(tt / T * 90) + 2))]
                m = VMobject()
                m.set_points_as_corners(pts)
                m.set_stroke(panel.color, 5)
                m.set_fill(opacity=0)
                return m
            return always_redraw(make)

        def dot(panel, fn):
            return always_redraw(lambda: Dot(panel.c2p(v.t.get_value(), fn(v.t.get_value())),
                                             radius=0.09, color=panel.color,
                                             stroke_color=PAPER, stroke_width=2))

        v.traces = VGroup(trace(v.px, run.x), trace(v.pv, run.v), trace(v.pa, run.acc))
        v.dots = VGroup(dot(v.px, run.x), dot(v.pv, run.v), dot(v.pa, run.acc))
        v.cursor = always_redraw(lambda: Line(
            v.px.c2p(v.t.get_value(), v.px.hi), v.pa.c2p(v.t.get_value(), v.pa.lo),
            color=INK_SOFT, stroke_width=1.5, stroke_opacity=0.7))

        def readout(key, make_text, color):
            y = v.rows[key][0]
            return always_redraw(lambda: mono(make_text(v.t.get_value()), 24, color)
                                 .move_to([RC_X, y, 0], aligned_edge=LEFT))

        v.readouts = VGroup(
            readout("x", lambda t: f"x = {fmt(run.x(t))} m", C_POS),
            readout("v", lambda t: f"v = {fmt(run.v(t))} m/s", C_VEL),
            readout("a", lambda t: f"a = {fmt(run.a, signed=True)} m/s²", C_ACC),
        )
        v.clock = always_redraw(lambda: mono(f"t = {v.t.get_value():.1f} s", 20, INK_SOFT)
                                .move_to([RC_X, v.pa.bottom - 0.3, 0], aligned_edge=LEFT))

        def arrows():
            t = v.t.get_value()
            g = VGroup()
            cx = cart_x(run.x(t))
            for val, scale, y, color, lab in ((run.v(t), ARROW_V, TRACK_Y + 0.55, C_VEL, "v"),
                                              (run.a, ARROW_A, TRACK_Y + 0.85, C_ACC, "a")):
                length = val * scale
                if abs(length) > 0.08:
                    start = np.array([cx, y, 0.0])
                    end = start + RIGHT * length
                    g.add(Arrow(start, end, buff=0, color=color, stroke_width=5, tip_length=0.16,
                                max_tip_length_to_length_ratio=0.6,
                                max_stroke_width_to_length_ratio=20))
                    g.add(mono(lab, 18, color).next_to(end, RIGHT if length > 0 else LEFT, buff=0.08))
            return g
        v.arrows = always_redraw(arrows)

        v.base = VGroup(frames, track, cart)
        v.live = VGroup(v.traces, v.dots, v.cursor, v.readouts, v.clock, v.arrows)
        v.extras = VGroup()  # tangents, triangles, highlight text added during beats
        return v

    # ------------------------------------------------------------------ helpers
    def play_clock(self, v, to, run_time):
        """Advance the clock; the traces follow it (they draw up to `tr`)."""
        self.play(v.t.animate.set_value(to), v.tr.animate.set_value(to),
                  run_time=run_time, rate_func=linear)

    def scrub(self, v, to, run_time=1.0):
        """Move only the cursor/cart/dots; the traces stay fully drawn."""
        self.play(v.t.animate.set_value(to), run_time=run_time, rate_func=smooth)

    def freeze_traces(self, v):
        for m in v.traces.get_family():
            m.clear_updaters()

    def swap_run(self, old, new, run_time=0.9):
        """Fade the old run out, the new run's scenery in; then start its live objects."""
        for m in old.live.get_family() + old.base.get_family():
            m.clear_updaters()
        self.remove(*old.live)
        self.play(FadeOut(Group(old.base, old.names, old.tag, old.extras)), run_time=run_time / 2)
        self.play(FadeIn(Group(new.base, new.names, new.tag)), run_time=run_time / 2)
        self.add(new.live, new.cart)

    def hl_text(self, v, key, idx, text, size=22):
        y = v.rows[key][1][idx]
        t = mono(text, size, C_HILITE).move_to([RC_X, y, 0], aligned_edge=LEFT)
        return t

    def legs(self, panel, t1, y1, t2, y2):
        """Right-triangle legs under a slope: horizontal at the high y, vertical at t1."""
        a, b, c = panel.c2p(t1, y1), panel.c2p(t1, y2), panel.c2p(t2, y2)
        kw = dict(color=C_HILITE, stroke_width=4, dash_length=0.1)
        return VGroup(DashedLine(a, b, **kw), DashedLine(b, c, **kw))

    def carry(self, v, src, dst, t0, y_from, y_to, src_text, dst_text):
        """Carry a number from one graph down onto the next as a point."""
        drop = DashedLine(src.c2p(t0, y_from), dst.c2p(t0, y_to), color=C_HILITE,
                          stroke_width=3, dash_length=0.1)
        pt = Dot(dst.c2p(t0, y_to), radius=0.12, color=C_HILITE, stroke_color=PAPER, stroke_width=2)
        self.play(Create(drop), run_time=0.9)
        self.play(FadeIn(pt, scale=2.5), TransformFromCopy(src_text, dst_text), run_time=0.9)
        v.extras.add(drop, pt, dst_text)
        return drop, pt

    def tangent(self, v, t0):
        """Tangent line to x(t) at t0, ~1.6 screen units long, drawn in hilite."""
        run, px = v.run, v.px
        p0 = px.c2p(t0, run.x(t0))
        p1 = px.c2p(t0 + 1.0, run.x(t0) + run.v(t0))
        d = (p1 - p0) / np.linalg.norm(p1 - p0)
        line = Line(p0 - d * 0.6, p0 + d * 1.6, color=C_HILITE, stroke_width=5)
        marker = Dot(p0, radius=0.12, color=C_HILITE, stroke_color=PAPER, stroke_width=2)
        return VGroup(line, marker)

    # ------------------------------------------------------------------ scene
    def construct(self):
        v1 = self.build_run(RUN1)

        phrase = VGroup(*[body(s, 24, INK) for s in ("Each graph is", "the slope of", "the one above it")])
        phrase.arrange(DOWN, aligned_edge=LEFT, buff=0.12).move_to([TAG_X, TAG_TOP, 0], aligned_edge=UL)

        # slope arrows between the graph names (hook), removed again in "meet"
        chain = VGroup()
        for (ya, yb) in ((1.4, -0.15), (-0.8, -1.65)):
            arr = Arrow([RC_X + 0.25, ya, 0], [RC_X + 0.25, yb, 0], buff=0, color=C_HILITE,
                        stroke_width=5, tip_length=0.2)
            chain.add(VGroup(arr, mono("slope", 20, C_HILITE).next_to(arr, RIGHT, buff=0.2)))

        # 1 · hook ---------------------------------------------------------------
        with self.narrate("hook") as b:
            self.play(FadeIn(Group(v1.track, v1.cart)), run_time=b.span(0.2))
            self.play(FadeIn(v1.frames), run_time=b.span(0.42))
            for i, frac in enumerate((0.5, 0.58, 0.66)):
                self.play(FadeIn(v1.names[i], shift=LEFT * 0.15), run_time=b.span(frac))
            b.until(0.72)
            self.play(FadeIn(phrase, shift=UP * 0.15), FadeIn(chain[0]), run_time=b.span(0.84))
            self.play(FadeIn(chain[1]), run_time=b.span(0.95))

        # 2 · meet the graphs -----------------------------------------------------
        with self.narrate("meet") as b:
            self.play(FadeOut(phrase), FadeOut(chain), run_time=0.5)
            for panel, frac in zip(v1.frames, (0.3, 0.52, 0.76)):
                outline = SurroundingRectangle(panel[0], buff=0, color=C_HILITE, stroke_width=7)
                self.play(ShowPassingFlash(outline, time_width=0.7), run_time=b.span(frac))
            self.add(v1.cursor, v1.traces, v1.dots, v1.readouts, v1.clock, v1.arrows)
            self.play(FadeIn(v1.tag), run_time=b.span(0.95))

        # 3 · run 1: constant velocity ----------------------------------------------
        with self.narrate("run1") as b:
            self.play_clock(v1, RUN1.T, b.span(0.9))
            self.freeze_traces(v1)

        with self.narrate("run1_slope") as b:
            self.scrub(v1, 2.0, b.span(0.12))
            tri = self.legs(v1.px, 1, RUN1.x(1), 3, RUN1.x(3))
            d_t = mono("Δt = 2", 16, C_HILITE).next_to(v1.px.c2p(2, RUN1.x(3)), UP, buff=0.07)
            d_x = mono("Δx = 4", 16, C_HILITE).next_to(v1.px.c2p(1, 4.0), LEFT, buff=0.1)
            v1.extras.add(tri, d_t, d_x)
            self.play(Create(tri), FadeIn(d_t), FadeIn(d_x), run_time=b.span(0.42))
            slope_txt = self.hl_text(v1, "x", 0, "4 m ÷ 2 s = 2.0 m/s")
            self.play(FadeIn(slope_txt), run_time=0.6)
            v1.extras.add(slope_txt)
            b.until(0.58)
            v_txt = self.hl_text(v1, "v", 0, "point: 2.0 m/s")
            self.carry(v1, v1.px, v1.pv, 2.0, RUN1.x(2), RUN1.v(2), slope_txt, v_txt)
            b.until(0.88)
            self.play(Indicate(v1.traces[1], color=C_HILITE, scale_factor=1.08), run_time=1.0)

        # 4 · run 2: speeding up -----------------------------------------------------
        v2 = self.build_run(RUN2)
        with self.narrate("run2") as b:
            self.swap_run(v1, v2, run_time=b.span(0.1, floor=0.8))
            self.play_clock(v2, RUN2.T, b.span(0.9))
            self.freeze_traces(v2)

        # tangent at 1 s -----------------------------------------------------------------
        t1, t2 = HILITE_TIME["x"], HILITE_TIME["x2"]
        with self.narrate("tan1") as b:
            self.scrub(v2, t1, b.span(0.12))
            tan1 = self.tangent(v2, t1)
            v2.extras.add(tan1)
            self.play(Create(tan1[0]), FadeIn(tan1[1], scale=2), run_time=b.span(0.3))
            s1 = self.hl_text(v2, "x", 0, f"slope = {fmt(RUN2.v(t1))} m/s")
            self.play(FadeIn(s1), run_time=0.6)
            b.until(0.55)
            v_txt1 = self.hl_text(v2, "v", 0, f"point: {fmt(RUN2.v(t1))} m/s")
            drop1, pt1 = self.carry(v2, v2.px, v2.pv, t1, RUN2.x(t1), RUN2.v(t1), s1, v_txt1)
            b.until(0.95)

        with self.narrate("tan2") as b:
            self.play(FadeOut(Group(tan1, s1, drop1, v_txt1)), run_time=0.5)
            v2.extras.remove(tan1, drop1, v_txt1)
            self.scrub(v2, t2, b.span(0.2))
            tan2 = self.tangent(v2, t2)
            v2.extras.add(tan2)
            self.play(Create(tan2[0]), FadeIn(tan2[1], scale=2), run_time=b.span(0.4))
            s2 = self.hl_text(v2, "x", 0, f"slope = {fmt(RUN2.v(t2))} m/s")
            self.play(FadeIn(s2), run_time=0.6)
            b.until(0.62)
            v_txt2 = self.hl_text(v2, "v", 0, f"point: {fmt(RUN2.v(t2))} m/s")
            drop2, pt2 = self.carry(v2, v2.px, v2.pv, t2, RUN2.x(t2), RUN2.v(t2), s2, v_txt2)
            b.until(0.95)

        # slope of the ramp -> a-t, then the signature -------------------------------------
        sig = VGroup(mono("uniform a:", 17, INK_SOFT),
                     mono("a–t  flat", 22, C_ACC),
                     mono("v–t  straight ramp", 22, C_VEL),
                     mono("x–t  curved", 22, C_POS))
        sig.arrange(DOWN, aligned_edge=LEFT, buff=0.12).move_to([TAG_X, TAG_TOP, 0], aligned_edge=UL)
        with self.narrate("acc") as b:
            self.play(FadeOut(Group(tan2, s2, drop2, v_txt2)), run_time=0.5)
            v2.extras.remove(tan2, drop2, v_txt2)
            tri2 = self.legs(v2.pv, t1, RUN2.v(t1), t2, RUN2.v(t2))
            d_t2 = mono("Δt = 3", 16, C_HILITE).next_to(v2.pv.c2p(2.5, RUN2.v(t2)), UP, buff=0.07)
            d_v2 = mono("Δv = 6", 16, C_HILITE).next_to(v2.pv.c2p(t1, 5.0), LEFT, buff=0.1)
            v2.extras.add(tri2, d_t2, d_v2)
            self.play(Create(tri2), FadeIn(d_t2), FadeIn(d_v2), run_time=b.span(0.2))
            s3 = self.hl_text(v2, "v", 0, "6 ÷ 3 = 2.0 m/s²")
            self.play(FadeIn(s3), run_time=0.5)
            v2.extras.add(s3)
            b.until(0.36)
            a_txt = self.hl_text(v2, "a", 0, "point: +2.0 m/s²")
            self.carry(v2, v2.pv, v2.pa, 2.5, RUN2.v(2.5), RUN2.a, s3, a_txt)
            b.until(0.62)
            self.play(FadeOut(v2.tag), run_time=0.4)
            self.play(FadeIn(sig[0]), FadeIn(sig[1]), run_time=0.4)
            self.play(Indicate(v2.traces[2], color=C_HILITE, scale_factor=1.08), run_time=0.7)
            b.until(0.78)
            self.play(FadeIn(sig[2]), Indicate(v2.traces[1], color=C_HILITE, scale_factor=1.05),
                      run_time=0.7)
            b.until(0.9)
            self.play(FadeIn(sig[3]), Indicate(v2.traces[0], color=C_HILITE, scale_factor=1.05),
                      run_time=0.7)

        # 5 · run 3: slowing down ------------------------------------------------------------
        v3 = self.build_run(RUN3)
        with self.narrate("run3") as b:
            for m in v2.live.get_family() + v2.base.get_family():
                m.clear_updaters()
            self.remove(*v2.live)
            self.play(FadeOut(Group(v2.base, v2.names, sig, v2.extras)), run_time=0.45)
            self.play(FadeIn(Group(v3.base, v3.names, v3.tag)), run_time=0.45)
            self.add(v3.live, v3.cart)
            self.play_clock(v3, RUN3.T, b.span(0.9))
            self.freeze_traces(v3)

        # 6 · the trap -----------------------------------------------------------------------
        trap = VGroup(mono("negative a", 20, C_ACC), mono("≠ moving backward", 20, INK))
        trap.arrange(DOWN, aligned_edge=LEFT, buff=0.1)
        signs = VGroup(eq(f'<span foreground="{C_VEL}">v  +</span>', 22),
                       eq(f'<span foreground="{C_ACC}">a  −</span>', 22))
        signs.arrange(RIGHT, buff=0.5)
        opp_g = mono("opposite = slowing", 20, INK)
        trap_all = VGroup(trap, signs, opp_g).arrange(DOWN, aligned_edge=LEFT, buff=0.1)
        trap_all.move_to([TAG_X, TAG_TOP, 0], aligned_edge=UL)
        with self.narrate("trap") as b:
            self.play(FadeOut(v3.tag), v3.t.animate.set_value(0), run_time=b.span(0.14, floor=0.8))
            self.play(FadeIn(trap, shift=UP * 0.1), run_time=0.5)
            self.play(v3.t.animate.set_value(RUN3.T), run_time=b.span(0.62), rate_func=linear)
            self.play(FadeIn(signs), run_time=0.5)
            b.until(0.8)
            self.play(FadeIn(opp_g), run_time=0.5)

        # 7 · recap: the slope chain -----------------------------------------------------------
        def glyph(kind, color):
            w, h = 1.1, 0.6
            if kind == "curve":
                pts = [[-w / 2 + w * s, -h / 2 + h * s * s, 0] for s in np.linspace(0, 1, 20)]
            elif kind == "ramp":
                pts = [[-w / 2, -h / 2, 0], [w / 2, h / 2, 0]]
            else:
                pts = [[-w / 2, 0, 0], [w / 2, 0, 0]]
            m = VMobject().set_points_as_corners(pts).set_stroke(color, 6).set_fill(opacity=0)
            return m

        rows = []
        for y, (sym, word, color, kind, shape) in zip(
                (1.9, 0.0, -1.9),
                (("x", "position", C_POS, "curve", "curved"),
                 ("v", "velocity", C_VEL, "ramp", "straight ramp"),
                 ("a", "acceleration", C_ACC, "flat", "flat line"))):
            box = RoundedRectangle(width=6.0, height=1.15, corner_radius=0.12, stroke_color=color,
                                   stroke_width=4, fill_color=PAPER_DEEP, fill_opacity=1)
            box.move_to([-1.0, y, 0])
            g = glyph(kind, color).move_to(box.get_left() + RIGHT * 0.85)
            label = mono(f"{sym} · {word}", 28, color).move_to(box.get_left() + RIGHT * 1.7, aligned_edge=LEFT)
            side = mono(shape, 22, INK_SOFT).move_to([2.5, y, 0], aligned_edge=LEFT)
            rows.append(VGroup(box, g, label, side))
        arrows_chain = VGroup()
        for i in range(2):
            top, bot = rows[i][0].get_bottom(), rows[i + 1][0].get_top()
            arr = Arrow(top + DOWN * 0.04, bot + UP * 0.04, buff=0, color=INK, stroke_width=5,
                        tip_length=0.2)
            lab = mono("slope", 22, C_HILITE).next_to(arr, RIGHT, buff=0.2)
            arrows_chain.add(VGroup(arr, lab))
        header = mono("when a is constant", 20, INK_SOFT).move_to([2.5, 3.0, 0], aligned_edge=LEFT)

        with self.narrate("recap") as b:
            self.play(FadeOut(Group(v3.base, v3.names, trap_all)), run_time=0.7)
            self.remove(*v3.live)
            self.play(FadeIn(rows[0], shift=UP * 0.1), run_time=b.span(0.25))
            self.play(FadeIn(arrows_chain[0]), FadeIn(rows[1], shift=UP * 0.1), run_time=b.span(0.5))
            self.play(FadeIn(arrows_chain[1]), FadeIn(rows[2], shift=UP * 0.1), run_time=b.span(0.75))
            self.play(FadeIn(header), run_time=0.5)

        self.end_card()
