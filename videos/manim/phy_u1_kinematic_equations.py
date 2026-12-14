"""
phy_u1_kinematic_equations.py — Manim CE scene: KinematicEquations
===================================================================

Video code: PHY-U1-kinematic-equations. Serves Unit 1 · Week 2 (Uniform
Acceleration), physics/slides/u1-w2-uniform-acceleration.html. Rendered with
./render.sh (see README.md); built on cushman.py's NarratedScene.

The one idea: the four kinematic equations are one picture. For constant
acceleration the v–t graph is a straight ramp. Its slope is a (eq. 1). The
area under it IS the displacement: rectangle + triangle (eq. 2), or trapezoid
read as average height × width (eq. 3). The fourth is the first two with t
eliminated. Then the selection rule from the deck (five variables, one is
neither known nor wanted, exactly one equation omits it — the E of KDEA), the
deck's Worked Example 1 run as KDEA (car from rest, 3.0 m/s², 8.0 s → 96 m)
tied back to the picture (v_i = 0, so the rectangle vanishes and the answer is
the area of one triangle), and the trap: constant acceleration only.

Every position on screen is computed from the constants below, so the graph
cannot disagree with the numbers.
"""

from cushman import *

# ---------------------------------------------------------------------------
# Physics constants
# ---------------------------------------------------------------------------
A = 3.0                        # m/s²  — the deck's Worked Example 1
T = 8.0                        # s
VI_GEN = 9.0                   # m/s   — nonzero start for the GENERAL picture so the
VF_GEN = VI_GEN + A * T        #         rectangle is visible (33 m/s)
V_AVG_GEN = 0.5 * (VI_GEN + VF_GEN)   # 21 m/s
VI_EX = 0.0                    # m/s   — the worked example starts from rest
VF_EX = VI_EX + A * T          # 24 m/s
DX_EX = VI_EX * T + 0.5 * A * T ** 2  # 96 m
T_MAX, V_MAX = 10.0, 36.0      # axis ranges shared by every graph in the video
N_STRIPS = 8                   # Riemann strips in the "area" beat (1 s each)

# ---------------------------------------------------------------------------
# Layout constants (Manim units; frame is 14.22 × 8, keep a 0.4 margin)
# ---------------------------------------------------------------------------
CAP_Y = 3.15                                   # top caption slot

# Section 2 — big general-picture graph (left) + equation column (right)
G_ORIGIN = np.array([-4.6, -2.4, 0.0])
G_XLEN, G_YLEN = 5.0, 4.4
COL_NUM_X, COL_X = 1.45, 1.9
COL_Y = [1.9, 0.95, 0.0, -0.95]

# Section 3 — selection rule
RULE_NUM_X, RULE_EQ_X, TAG_X = -5.95, -5.3, 0.3
RULE_Y = [1.45, 0.6, -0.25, -1.1]
CHIP_Y = 2.65

# Section 4 — worked example: KDEA table (left) + small graph (right)
LET_X, CONTENT_X = -6.45, -5.85
ROW_Y = [1.75, 1.1, 0.45, -0.3]                # K, D, E, A rows
A_STEP = 0.55                                  # vertical step between algebra lines
EX_ORIGIN = np.array([2.0, -2.0, 0.0])
EX_XLEN, EX_YLEN = 4.0, 3.6
CALC_Y = -2.85
TRACK_X0, TRACK_X1, TRACK_Y = 3.4, 6.5, 2.7

# Section 5 — the trap
TR_ORIGIN = np.array([-6.0, -1.8, 0.0])
TR_XLEN, TR_YLEN = 5.4, 3.6
TR_EQ_X = 3.9
TR_EQ_Y = [1.3, 0.5, -0.3, -1.1]

EQS = [
    "v_f = v_i + at",
    "Δx = v_i t + ½at^2",
    "Δx = ½(v_i + v_f)t",
    "v_f^2 = v_i^2 + 2aΔx",
]
OMITS = ["no Δx", "no v_f", "no a", "no t"]    # the deck's labels, same order
VARS = ["v_i", "v_f", "a", "t", "Δx"]
OMIT_CHIP = [4, 1, 2, 3]                       # index into VARS for each OMITS tag

DASH = dict(dash_length=0.12, color=INK_SOFT, stroke_width=2)


# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------
def axes_at(origin, x_len, y_len):
    """v–t axes with the origin at `origin`, no ticks, soft arrows, named ends."""
    ax = Axes(
        x_range=[0, T_MAX, T_MAX], y_range=[0, V_MAX, V_MAX],
        x_length=x_len, y_length=y_len, tips=True,
        axis_config={
            "include_ticks": False, "include_tip": True,
            "tip_width": 0.18, "tip_height": 0.18,
            "color": INK_SOFT, "stroke_width": 2,
        },
    )
    ax.shift(origin - ax.c2p(0, 0))
    v_lab = mono("velocity", 20, C_VEL).next_to(ax.y_axis.get_end(), UP, buff=0.12)
    t_lab = mono("time", 20, INK_SOFT).next_to(ax.x_axis.get_end(), UP, buff=0.12)
    return ax, VGroup(v_lab, t_lab)


def poly(ax, pts, color, opacity, stroke=0, stroke_color=None):
    """Filled polygon from (t, v) data points; drawn behind axes and lines."""
    return Polygon(
        *[ax.c2p(*p) for p in pts],
        fill_color=color, fill_opacity=opacity,
        stroke_width=stroke, stroke_color=stroke_color or color,
    ).set_z_index(-1)


def example_picture(ax, vi):
    """The general picture (rect + triangle under a ramp) drawn on the small
    example axes for a given v_i. Rebuilt per frame while v_i slides to 0.
    Order: rect, tri, sep, vf_guide, t_guide, ramp, vi_lab, vf_lab, t_lab."""
    vf = vi + A * T
    Q = ax.c2p
    rect = poly(ax, [(0, 0), (T, 0), (T, vi), (0, vi)], PALE_BLUE, 1)
    tri = poly(ax, [(0, vi), (T, vi), (T, vf)], PALE_BLUE, 1)
    sep = DashedLine(Q(0, vi), Q(T, vi), **DASH)
    vf_guide = DashedLine(Q(0, vf), Q(T, vf), **DASH)
    t_guide = Line(Q(T, 0), Q(T, vf), color=INK_SOFT, stroke_width=1.5)
    ramp = Line(Q(0, vi), Q(T, vf), color=C_VEL, stroke_width=5)
    vi_lab = eq("v_i", 22, C_VEL).next_to(Q(0, vi), LEFT, buff=0.12)
    vf_lab = eq("v_f", 22, C_VEL).next_to(Q(0, vf), LEFT, buff=0.12)
    t_lab = mono("t", 22).next_to(Q(T, 0), DOWN, buff=0.15)
    return VGroup(rect, tri, sep, vf_guide, t_guide, ramp, vi_lab, vf_lab, t_lab)


def make_car():
    body_ = RoundedRectangle(
        corner_radius=0.06, width=0.6, height=0.26,
        fill_color=C_POS, fill_opacity=1, stroke_width=0,
    ).move_to([0, 0.24, 0])
    wheels = VGroup(*[Dot([x, 0.07, 0], radius=0.07, color=INK) for x in (-0.18, 0.18)])
    return VGroup(body_, wheels)


def chip(label):
    lab = eq(label, 28, INK)
    box = RoundedRectangle(
        corner_radius=0.12, width=lab.width + 0.5, height=0.62,
        stroke_color=LINE, stroke_width=2, fill_color=PAPER_DEEP, fill_opacity=1,
    )
    return VGroup(box, lab)


class KinematicEquations(NarratedScene):
    VIDEO_CODE = "PHY-U1-kinematic-equations"
    TITLE = "The Kinematic Equations"
    SUBTITLE = "Physics · Unit 1 · Kinematics"
    SCRIPT = {
        "hook": (
            "Four equations. Most people meet them as four things to memorize and forget "
            "by Friday. Here is something better. They are not four ideas. They are one "
            "picture. Once you see it, you can rebuild all four in ten seconds."
        ),
        "ramp": (
            "Here is the picture. Velocity up, time across. Constant acceleration means "
            "velocity changes by the same amount every second. So the graph is a straight "
            "line. A ramp. It starts at v initial and climbs to v final."
        ),
        "slope": (
            "The slope of that ramp is the acceleration. Run across for a time t, and "
            "velocity rises by a times t. So v final equals v initial plus a times t. "
            "Equation one, read straight off the picture."
        ),
        "area": (
            "Now the big move. Displacement is velocity times time. Slice the time into "
            "thin strips. Each strip is velocity times a tiny time: a tiny displacement. "
            "Stack them up: the total displacement is the area under the ramp. Not like "
            "the area. It is the area."
        ),
        "split": (
            "That area is two shapes you already know. A rectangle, v initial tall and t "
            "wide: v initial times t. Plus a triangle on top, base t, height a times t: "
            "one half t times a t. Add them: delta x equals v initial t plus one half a t "
            "squared. Equation two."
        ),
        "trapezoid": (
            "Same area, seen another way. The whole shape is a trapezoid. Its area is "
            "average height times width, and the average height is halfway between v "
            "initial and v final. So delta x equals one half of v initial plus v final, "
            "times t. Equation three."
        ),
        "fourth": (
            "Equation four is the odd one. Take one and two and eliminate t with algebra. "
            "Out comes v final squared equals v initial squared plus two a delta x. No "
            "new picture, just time squeezed out."
        ),
        "rule": (
            "So why four? Every kinematics problem has five variables: v initial, v final, "
            "a, t, and delta x. You know three and want a fourth. That leaves one you "
            "neither know nor want, and each equation omits exactly one. One has no delta "
            "x. Two, no v final. Three, no a. Four, no t. Pick the equation without your "
            "missing variable. That is the E in K D E A."
        ),
        "setup": (
            "Let's run one. A car starts from rest and accelerates at three point oh meters "
            "per second squared for eight point oh seconds. How far does it go?"
        ),
        "kd": (
            "K, what do you know. v initial is zero. a is three point oh meters per second "
            "squared. t is eight point oh seconds. D, what don't you know. Delta x, in "
            "meters. So what's missing? v final. Not known, not asked for."
        ),
        "e": (
            "E. The equation with no v final. Delta x equals v initial t plus one half a t "
            "squared."
        ),
        "a": (
            "A. Symbols first, then numbers with units. Zero times eight: gone. One half, "
            "times three point oh, times eight squared, which is sixty four. One point five "
            "times sixty four: ninety six. Delta x equals ninety six meters. And the "
            "units: meters per second squared times seconds squared leaves meters. It "
            "checks itself."
        ),
        "picture": (
            "Now look at the picture. v initial is zero, so the rectangle is gone. One "
            "triangle is left: base eight point oh seconds, height twenty four meters per "
            "second. One half times eight times twenty four. Ninety six meters. It was the "
            "area all along."
        ),
        "trap": (
            "One warning. All of this came from a straight ramp. If acceleration changes, "
            "the ramp bends, the triangle is gone, and all four equations fail. "
            "Constant acceleration only. Check that first, every time."
        ),
        "recap": "Straight ramp. Slope is a. Area is delta x. Four equations, one picture.",
    }

    # -- helpers --------------------------------------------------------------
    def caption(self, text, color=INK, size=28):
        """Animation that swaps the top caption line for `text`."""
        new = mono(text, size, color).move_to(UP * CAP_Y)
        anims = [FadeIn(new, shift=UP * 0.1)]
        if self._cap is not None:
            # Old line out, then new line in (lag_ratio=1 makes it sequential and
            # the group rescales to whatever run_time the play() gets), so two
            # captions never sit in the slot at once.
            anims.insert(0, FadeOut(self._cap, shift=UP * 0.1))
        self._cap = new
        return AnimationGroup(*anims, lag_ratio=1)

    def light(self, i, b, frac):
        """Equation i in the right-hand column goes from gray to ink and gets
        its number — the picture just produced it."""
        num = mono(str(i + 1), 22, BLUE).move_to([COL_NUM_X, COL_Y[i], 0])
        self.nums[i] = num
        self.play(
            self.col[i].animate.set_color(INK), FadeIn(num, shift=RIGHT * 0.1),
            run_time=b.span(frac),
        )
        self.play(Indicate(self.col[i], color=BLUE, scale_factor=1.05), run_time=0.9)

    # -- construct ------------------------------------------------------------
    def construct(self):
        self._cap = None
        self.nums = {}
        self.hook()
        self.picture()
        self.selection_rule()
        self.worked_example()
        self.trap()
        self.recap()
        self.end_card()

    # -- 1. Hook ----------------------------------------------------------------
    def hook(self):
        with self.narrate("hook") as b:
            self.play(self.caption("Four equations to memorize?", INK_SOFT), run_time=b.span(0.08))
            big = [eq(s, 36).move_to(UP * (1.4 - 0.9 * i)) for i, s in enumerate(EQS)]
            for i, m in enumerate(big):
                self.play(FadeIn(m, shift=UP * 0.2), run_time=b.span(0.18 + 0.1 * i))
            b.until(0.62)
            self.col = [
                eq(s, 30, INK_SOFT).move_to([COL_X, COL_Y[i], 0], aligned_edge=LEFT)
                for i, s in enumerate(EQS)
            ]
            self.play(
                *[ReplacementTransform(big[i], self.col[i]) for i in range(4)],
                self.caption("One picture.", BLUE),
                run_time=b.span(0.8),
            )

    # -- 2. The picture: ramp, slope, area, rectangle + triangle, trapezoid ----
    def picture(self):
        ax, ax_labels = axes_at(G_ORIGIN, G_XLEN, G_YLEN)
        P = ax.c2p

        with self.narrate("ramp") as b:
            self.play(Create(ax), FadeIn(ax_labels), run_time=b.span(0.15))
            dots = VGroup(*[
                Dot(P(i, VI_GEN + A * i), radius=0.07, color=C_VEL) for i in range(int(T) + 1)
            ])
            b.until(0.3)
            self.play(
                LaggedStart(*[FadeIn(d, scale=0.5) for d in dots], lag_ratio=0.15),
                run_time=b.span(0.58),
            )
            ramp = Line(P(0, VI_GEN), P(T, VF_GEN), color=C_VEL, stroke_width=6)
            self.play(
                Create(ramp), self.caption("constant a  →  straight v–t ramp", C_VEL),
                run_time=b.span(0.74),
            )
            vi_lab = eq("v_i", 24, C_VEL).next_to(P(0, VI_GEN), LEFT, buff=0.15)
            vf_lab = eq("v_f", 24, C_VEL).next_to(P(0, VF_GEN), LEFT, buff=0.15)
            vf_guide = DashedLine(P(0, VF_GEN), P(T, VF_GEN), **DASH)
            self.play(FadeIn(vi_lab), run_time=b.span(0.84))
            self.play(Create(vf_guide), FadeIn(vf_lab), run_time=b.span(0.96))

        with self.narrate("slope") as b:
            slope_lab = mono("slope = a", 26, C_ACC).move_to(P(T / 2, V_AVG_GEN) + LEFT * 0.9 + UP * 0.8)
            self.play(
                FadeOut(dots), FadeIn(slope_lab), self.caption("slope of the ramp = a", C_ACC),
                run_time=b.span(0.18),
            )
            run = DashedLine(P(0, VI_GEN), P(T, VI_GEN), **DASH)
            t_guide = DashedLine(P(T, 0), P(T, VF_GEN), **DASH)
            t_tick = mono("t", 24).next_to(P(T, 0), DOWN, buff=0.15)
            b.until(0.28)
            self.play(Create(run), Create(t_guide), FadeIn(t_tick), run_time=b.span(0.45))
            rise = Line(P(T, VI_GEN), P(T, VF_GEN), color=C_ACC, stroke_width=5)
            rise_lab = eq("at", 24, C_ACC).next_to(rise, RIGHT, buff=0.15)
            self.play(Create(rise), FadeIn(rise_lab), run_time=b.span(0.6))
            self.light(0, b, 0.85)

        with self.narrate("area") as b:
            self.play(FadeOut(run), self.caption("Δx = v · t", C_POS), run_time=b.span(0.12))
            strips = VGroup(*[
                poly(ax, [(i, 0), (i + 1, 0), (i + 1, VI_GEN + A * (i + 0.5)), (i, VI_GEN + A * (i + 0.5))],
                     PALE_BLUE, 1, stroke=1.5, stroke_color=C_POS)
                for i in range(N_STRIPS)
            ])
            b.until(0.2)
            self.play(
                LaggedStart(*[FadeIn(s) for s in strips], lag_ratio=0.12),
                run_time=b.span(0.55),
            )
            trap = poly(ax, [(0, 0), (T, 0), (T, VF_GEN), (0, VI_GEN)], PALE_BLUE, 1)
            self.play(FadeOut(strips), FadeIn(trap), run_time=b.span(0.72))
            area_lab = eq("area = Δx", 28, C_POS).move_to(P(4.5, 10))
            self.play(
                FadeIn(area_lab), self.caption("area under the ramp = Δx", C_POS),
                run_time=b.span(0.85),
            )

        with self.narrate("split") as b:
            rect = poly(ax, [(0, 0), (T, 0), (T, VI_GEN), (0, VI_GEN)], PALE_BLUE, 1,
                        stroke=2, stroke_color=C_POS)
            tri = poly(ax, [(0, VI_GEN), (T, VI_GEN), (T, VF_GEN)], C_ACC, 0.22,
                       stroke=2, stroke_color=C_ACC)
            self.play(FadeOut(area_lab), FadeOut(trap), FadeIn(rect), run_time=b.span(0.12))
            rect_lab = eq("v_i t", 26, C_POS).move_to(P(T / 2, VI_GEN / 2))
            self.play(FadeIn(rect_lab), run_time=b.span(0.3))
            b.until(0.4)
            self.play(FadeIn(tri), run_time=b.span(0.5))
            tri_lab = eq("½·t·at", 26, C_ACC).move_to(P(2 * T / 3, VI_GEN + (VF_GEN - VI_GEN) / 3))
            self.play(FadeIn(tri_lab), run_time=b.span(0.62))
            self.play(self.caption("rectangle + triangle", INK), run_time=b.span(0.74))
            self.light(1, b, 0.88)

        with self.narrate("trapezoid") as b:
            trap_pts = [(0, 0), (T, 0), (T, VF_GEN), (0, VI_GEN)]
            trap2 = poly(ax, trap_pts, PALE_BLUE, 1, stroke=2, stroke_color=C_POS)
            trap_home = trap2.copy()
            self.play(
                FadeOut(rect, tri, rect_lab, tri_lab, rise, rise_lab, slope_lab),
                FadeIn(trap2), self.caption("one trapezoid", C_POS),
                run_time=b.span(0.15),
            )
            avg_guide = DashedLine(P(0, V_AVG_GEN), P(T, V_AVG_GEN), dash_length=0.12,
                                   color=C_VEL, stroke_width=2)
            avg_lab = eq("½(v_i+v_f)", 22, C_VEL).next_to(P(0, V_AVG_GEN), LEFT, buff=0.12)
            keep_in_frame(avg_lab)
            b.until(0.3)
            self.play(Create(avg_guide), FadeIn(avg_lab), run_time=b.span(0.45))
            avg_rect = poly(ax, [(0, 0), (T, 0), (T, V_AVG_GEN), (0, V_AVG_GEN)], PALE_BLUE, 1,
                            stroke=2, stroke_color=C_POS)
            self.play(
                Transform(trap2, avg_rect), self.caption("average height × width", C_POS),
                run_time=b.span(0.6),
            )
            b.until(0.7)
            self.play(Transform(trap2, trap_home), run_time=b.span(0.8))
            self.light(2, b, 0.9)

        with self.narrate("fourth") as b:
            self.play(self.caption("no new picture — just algebra", INK_SOFT), run_time=b.span(0.12))
            b.until(0.2)
            self.play(
                Indicate(self.col[0], color=C_HILITE), Indicate(self.col[1], color=C_HILITE),
                run_time=b.span(0.4),
            )
            note = mono("from 1 and 2, with t eliminated", 18, INK_SOFT)
            note.move_to([COL_X, COL_Y[3] - 0.5, 0], aligned_edge=LEFT)
            b.until(0.45)
            self.play(FadeIn(note), run_time=b.span(0.55))
            self.light(3, b, 0.75)

    # -- 3. The selection rule (the E of KDEA) ----------------------------------
    def selection_rule(self):
        with self.narrate("rule") as b:
            keep = set(self.col) | set(self.nums.values())
            others = [m for m in self.mobjects if m not in keep]
            cen = [
                eq(s, 34, INK).move_to([RULE_EQ_X, RULE_Y[i], 0], aligned_edge=LEFT)
                for i, s in enumerate(EQS)
            ]
            nums_new = [
                mono(str(i + 1), 24, BLUE).move_to([RULE_NUM_X, RULE_Y[i], 0]) for i in range(4)
            ]
            self.play(
                FadeOut(*others),
                *[ReplacementTransform(self.col[i], cen[i]) for i in range(4)],
                *[Transform(self.nums[i], nums_new[i]) for i in range(4)],
                run_time=b.span(0.12),
            )
            self._cap = None
            self.col = cen

            chips = VGroup(*[chip(v) for v in VARS]).arrange(RIGHT, buff=0.35).move_to(UP * CHIP_Y)
            header = mono("five variables", 22, INK_SOFT).move_to(UP * 3.3)
            self.play(
                FadeIn(header),
                LaggedStart(*[FadeIn(c, shift=DOWN * 0.15) for c in chips], lag_ratio=0.2),
                run_time=b.span(0.3),
            )
            tags = [
                eq(OMITS[i], 26, C_HILITE).move_to([TAG_X, RULE_Y[i], 0], aligned_edge=LEFT)
                for i in range(4)
            ]
            for i, f in enumerate([0.47, 0.54, 0.61, 0.68]):
                b.until(f - 0.05)
                self.play(
                    FadeIn(tags[i], shift=LEFT * 0.15),
                    Indicate(chips[OMIT_CHIP[i]], color=C_HILITE, scale_factor=1.15),
                    run_time=b.span(f),
                )
            rule_line = body(
                "Find the one you neither know nor want — use the equation without it.", 26,
            ).move_to(DOWN * 2.15)
            b.until(0.74)
            self.play(FadeIn(rule_line), run_time=b.span(0.86))
            e_line = mono("the E of KDEA", 30, BLUE, t2c={"E": C_HILITE}).move_to(DOWN * 2.95)
            self.play(FadeIn(e_line, shift=UP * 0.1), run_time=b.span(0.97))

    # -- 4. Worked example (deck's Worked Example 1) as KDEA --------------------
    def worked_example(self):
        ex_ax, ex_labels = axes_at(EX_ORIGIN, EX_XLEN, EX_YLEN)
        Q = ex_ax.c2p

        with self.narrate("setup") as b:
            self.clear(0.6)
            self._cap = None
            line1 = body("A car starts from rest and accelerates at 3.0 m/s² for 8.0 s.", 26)
            line1.move_to([-6.7, 3.15, 0], aligned_edge=LEFT)
            line2 = body("How far does it travel?", 26, BLUE).move_to([-6.7, 2.7, 0], aligned_edge=LEFT)
            self.play(FadeIn(line1), run_time=b.span(0.2))
            self.play(FadeIn(line2), run_time=b.span(0.35))
            track = Line([TRACK_X0, TRACK_Y, 0], [TRACK_X1, TRACK_Y, 0], color=INK_SOFT, stroke_width=2)
            zero_lab = mono("0", 18, INK_SOFT).next_to(track.get_start(), DOWN, buff=0.1)
            car = make_car().move_to([TRACK_X0, TRACK_Y, 0], aligned_edge=DL)
            self.play(FadeIn(track, zero_lab, car), run_time=b.span(0.45))
            travel = (TRACK_X1 - TRACK_X0) - car.width
            # x ∝ t²: the car starts from rest and pulls away.
            self.play(car.animate.shift(RIGHT * travel), rate_func=lambda u: u * u,
                      run_time=b.span(0.95))

        with self.narrate("kd") as b:
            letters = VGroup(*[
                display(ch, 30, BLUE).move_to([LET_X, y, 0]) for ch, y in zip("KDEA", ROW_Y)
            ])
            pic = example_picture(ex_ax, VI_GEN)
            self.play(FadeIn(letters), Create(ex_ax), FadeIn(ex_labels), FadeIn(pic),
                      run_time=b.span(0.1))
            k1 = eq("v_i = 0 m/s", 22).move_to([CONTENT_X, ROW_Y[0], 0], aligned_edge=LEFT)
            k2 = eq("a = 3.0 m/s^2", 22).next_to(k1, RIGHT, buff=0.5)
            k3 = eq("t = 8.0 s", 22).next_to(k2, RIGHT, buff=0.5)
            b.until(0.12)
            self.play(FadeIn(k1), run_time=b.span(0.2))
            b.until(0.28)
            self.play(FadeIn(k2), run_time=b.span(0.36))
            b.until(0.44)
            self.play(FadeIn(k3), run_time=b.span(0.52))
            d1 = eq("Δx = ?", 24).move_to([CONTENT_X, ROW_Y[1], 0], aligned_edge=LEFT)
            d2 = mono("target unit: m", 20, INK_SOFT).next_to(d1, RIGHT, buff=0.35)
            b.until(0.56)
            self.play(FadeIn(d1, d2), run_time=b.span(0.66))
            miss = eq("missing: v_f", 22, C_HILITE).next_to(d2, RIGHT, buff=0.6)
            b.until(0.74)
            self.play(
                FadeIn(miss, shift=LEFT * 0.15), Indicate(pic[7], color=C_HILITE),
                run_time=b.span(0.86),
            )

        with self.narrate("e") as b:
            e1 = eq("Δx = v_i t + ½at^2", 26).move_to([CONTENT_X, ROW_Y[2], 0], aligned_edge=LEFT)
            e_tag = eq("no v_f", 22, C_HILITE).next_to(e1, RIGHT, buff=0.6)
            b.until(0.2)
            self.play(FadeIn(e1), run_time=b.span(0.5))
            self.play(FadeIn(e_tag, shift=LEFT * 0.15), run_time=b.span(0.8))

        with self.narrate("a") as b:
            p1, p2, p3 = eq("Δx =", 22), eq("(0)(8.0 s)", 22), eq("+ ½(3.0 m/s^2)(8.0 s)^2", 22)
            a1 = VGroup(p1, p2, p3).arrange(RIGHT, buff=0.15)
            a1.move_to([CONTENT_X, ROW_Y[3], 0], aligned_edge=LEFT)
            b.until(0.06)
            self.play(FadeIn(a1), run_time=b.span(0.2))
            strike = Line(p2.get_left() + LEFT * 0.05, p2.get_right() + RIGHT * 0.05,
                          color=C_ACC, stroke_width=3)
            b.until(0.27)
            self.play(Create(strike), p2.animate.set_color(INK_SOFT), run_time=b.span(0.35))
            a2 = eq("= ½(3.0 m/s^2)(64 s^2)", 22)
            a2.move_to([CONTENT_X + 0.5, ROW_Y[3] - A_STEP, 0], aligned_edge=LEFT)
            b.until(0.42)
            self.play(FadeIn(a2), run_time=b.span(0.52))
            a3 = eq("= (1.5 m/s^2)(64 s^2)", 22)
            a3.move_to([CONTENT_X + 0.5, ROW_Y[3] - 2 * A_STEP, 0], aligned_edge=LEFT)
            b.until(0.58)
            self.play(FadeIn(a3), run_time=b.span(0.66))
            a4 = eq(f"Δx = {DX_EX:.0f} m", 30, C_POS)
            a4.move_to([CONTENT_X, ROW_Y[3] - 3.2 * A_STEP, 0], aligned_edge=LEFT)
            end_lab = mono(f"{DX_EX:.0f} m", 18, C_POS).next_to(track.get_end(), DOWN, buff=0.1)
            b.until(0.7)
            self.play(FadeIn(a4, shift=UP * 0.1), FadeIn(end_lab), run_time=b.span(0.8))
            units = mono("units: (m/s²)(s²) = m", 20, INK_SOFT)
            units.move_to([CONTENT_X, ROW_Y[3] - 4.4 * A_STEP, 0], aligned_edge=LEFT)
            b.until(0.84)
            self.play(FadeIn(units), run_time=b.span(0.94))

        with self.narrate("picture") as b:
            tr = ValueTracker(VI_GEN)
            dyn = always_redraw(lambda: example_picture(ex_ax, tr.get_value()))
            self.remove(pic)
            self.add(dyn)
            self.play(tr.animate.set_value(VI_EX), run_time=b.span(0.3))
            dyn.clear_updaters()
            rect_, tri_, sep_, vf_guide_, t_guide_, ramp_, vi_lab_, vf_lab_, t_lab_ = dyn
            vf_num = eq(f"{VF_EX:.0f} m/s", 22, C_VEL).next_to(Q(0, VF_EX), LEFT, buff=0.12)
            t_num = mono(f"{T:.1f} s", 22).next_to(Q(T, 0), DOWN, buff=0.15)
            b.until(0.42)
            self.play(FadeOut(vi_lab_, sep_, rect_, t_lab_), FadeIn(t_num), run_time=b.span(0.52))
            self.play(FadeOut(vf_lab_), FadeIn(vf_num), run_time=b.span(0.62))
            calc1 = eq(f"½ · {T:.1f} s · {VF_EX:.0f} m/s", 24, C_POS)
            calc2 = eq(f"= {DX_EX:.0f} m", 24, C_POS)
            calc = VGroup(calc1, calc2).arrange(RIGHT, buff=0.2)
            calc.move_to([EX_ORIGIN[0] + EX_XLEN / 2, CALC_Y, 0])
            keep_in_frame(calc)
            b.until(0.66)
            self.play(FadeIn(calc1), run_time=b.span(0.78))
            b.until(0.82)
            self.play(FadeIn(calc2, shift=UP * 0.1), Indicate(a4, color=C_POS), run_time=b.span(0.92))

    # -- 5. The trap: constant acceleration only --------------------------------
    def trap(self):
        with self.narrate("trap") as b:
            self.clear(0.6)
            self._cap = None
            tax, t_labels = axes_at(TR_ORIGIN, TR_XLEN, TR_YLEN)
            R = tax.c2p
            # Straight and bent versions are sampled at the same t values so the
            # ramp and its fill morph vertex-for-vertex (no intermediate blob).
            straight = lambda t: VI_GEN + A * t
            bent = lambda t: VI_GEN + (VF_GEN - VI_GEN) * (t / T) ** 2
            ts = np.linspace(0, T, 33)
            ramp = tax.plot(straight, x_range=[0, T], color=C_VEL, stroke_width=6)
            fill = Polygon(
                R(0, 0), *[R(t, straight(t)) for t in ts], R(T, 0),
                fill_color=PALE_BLUE, fill_opacity=1, stroke_width=0,
            ).set_z_index(-1)
            small = VGroup(*[
                eq(s, 26, INK_SOFT).move_to([TR_EQ_X, TR_EQ_Y[i], 0]) for i, s in enumerate(EQS)
            ])
            self.play(
                Create(tax), FadeIn(t_labels, fill, ramp, small),
                self.caption("constant a  →  straight ramp", C_VEL),
                run_time=b.span(0.15),
            )
            curve = tax.plot(bent, x_range=[0, T], color=C_VEL, stroke_width=6)
            cfill = Polygon(
                R(0, 0), *[R(t, bent(t)) for t in ts], R(T, 0),
                fill_color=C_ACC, fill_opacity=0.25, stroke_width=0,
            ).set_z_index(-1)
            b.until(0.22)
            self.play(
                Transform(ramp, curve), Transform(fill, cfill),
                self.caption("a changes  →  the ramp bends", C_ACC),
                run_time=b.span(0.42),
            )
            cross = Cross(small, stroke_color=C_ACC, stroke_width=6)
            not_tri = mono("not a triangle", 22, C_ACC).move_to(R(5.6, 6))
            b.until(0.48)
            self.play(FadeIn(not_tri), Create(cross), run_time=b.span(0.6))
            warn = display("Constant acceleration only.", 40, C_ACC).move_to(DOWN * 2.95)
            b.until(0.66)
            self.play(FadeIn(warn, shift=UP * 0.1), run_time=b.span(0.78))
            b.until(0.84)
            self.play(self.caption("Check that first, every time.", INK), run_time=b.span(0.95))

    # -- 6. Recap ----------------------------------------------------------------
    def recap(self):
        with self.narrate("recap") as b:
            self.clear(0.6)
            self._cap = None
            l1 = body(
                "Straight ramp.   Slope = a.   Area = Δx.", 34,
                t2c={"Straight ramp.": C_VEL, "Slope = a.": C_ACC, "Area = Δx.": C_POS},
            ).move_to(UP * 0.4)
            l2 = mono("four equations · one picture", 26, INK_SOFT).move_to(DOWN * 0.5)
            self.play(FadeIn(l1, shift=UP * 0.1), run_time=b.span(0.55))
            self.play(FadeIn(l2), run_time=b.span(0.9))
