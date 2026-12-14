"""
phy_u1_free_fall.py — Manim CE scene: FreeFall
===============================================

Video code: PHY-U1-free-fall. Supports Part 1 (Free Fall) of
physics/slides/u1-w4-free-fall-and-projectiles.html; numbers and vocabulary
match that deck (g ≈ 9.8 m/s², up = positive, Worked Example 1: the egg).

The one idea: free fall is uniform acceleration with the acceleration already
filled in. Mass does not matter.

Beats
  1. Hook — Apollo 15: hammer + feather land together on the Moon; same on
     Earth once the air is gone.
  2. The one idea card.
  3. The centerpiece: a strobe drop (snapshot every 1 s, gaps grow 4.9 /
     19.6 / 44.1 m) with the velocity arrow growing 9.8 m/s each second and a
     v–t ramp tracing in lockstep.
  4. The four kinematic equations, a→g and Δx→Δy.
  5. Sign convention: up = +, g = −9.8 m/s² for the ENTIRE flight.
  6. Worked example (KDEA, twice) while the egg actually flies.
  7. The trap at the peak: v = 0 but a ≠ 0.
  8. Recap + end card.

Every position on screen is computed from the constants below through the
kinematic equations themselves (driven by a ValueTracker for time), so the
picture cannot disagree with the numbers.
"""

import math

from cushman import *

# ---------------------------------------------------------------------------
# Physics constants (SI). Everything on screen is derived from these.
# ---------------------------------------------------------------------------
G = 9.8                 # m/s², magnitude of g near Earth's surface
G_MOON = 1.6            # m/s², the Moon (Apollo 15)
HOOK_DROP_M = 1.5       # m, how high Scott held the hammer and feather

STROBE_T = 3.0                        # s, length of the strobe drop
STROBE_H = 0.5 * G * STROBE_T ** 2    # 44.1 m fallen in 3 s

EGG_V0 = 14.0                         # m/s, the egg's launch speed
EGG_T_PEAK = EGG_V0 / G               # 1.4286 s
EGG_H = EGG_V0 ** 2 / (2 * G)         # 10.0 m
EGG_T_LAND = 2 * EGG_V0 / G           # 2.857 s

# ---------------------------------------------------------------------------
# Layout constants (Manim units). The frame is 14.22 × 8; margin 0.4.
# ---------------------------------------------------------------------------
HOOK_GROUND_Y = -2.5
HOOK_SCALE = 3.6 / HOOK_DROP_M        # units per metre for the hook drop
HOOK_SLOWMO = 2.0                     # the hook drops play at half speed

STROBE_X = -4.5
STROBE_TOP_Y = 2.75                   # below the section chip
STROBE_BOT_Y = -2.2
STROBE_SCALE = (STROBE_TOP_Y - STROBE_BOT_Y) / STROBE_H   # units per metre
STROBE_VSCALE = 0.04                  # units per (m/s) for the velocity arrow

EGG_X = -4.2
EGG_GROUND_Y = -2.8
EGG_SCALE = 0.46                      # units per metre of height
EGG_VSCALE = 0.07                     # units per (m/s); ±14 m/s stays in frame at the ground
EGG_G_ARROW = 0.7                     # fixed length of the gravity arrow
EGG_G_LIFT = 0.35                     # gravity arrow starts this far above the egg's centre


def fall_y(t, g=G):
    """Distance fallen from rest after t seconds (positive, metres)."""
    return 0.5 * g * t * t


def egg_y(t):
    """Egg height above the ground (up = +): Δy = v_i t + ½ g t²."""
    return EGG_V0 * t - 0.5 * G * t * t


def egg_v(t):
    """Egg velocity (up = +): v_f = v_i + g t."""
    return EGG_V0 - G * t


def signed(v, nd=1):
    """Format a signed number with a real minus sign for on-screen labels."""
    if abs(v) < 0.05:
        return "0"
    s = "+" if v > 0 else "−"
    return f"{s}{abs(v):.{nd}f}"


def vert_arrow(tail, length, color, width=5):
    """A vertical arrow from `tail` with signed `length` (+ up, − down).
    Returns an empty group when too short to draw a tip."""
    if abs(length) < 0.12:
        return VGroup()
    return Arrow(
        tail, tail + UP * length, buff=0, color=color, stroke_width=width,
        max_tip_length_to_length_ratio=0.3, max_stroke_width_to_length_ratio=12,
    )


class FreeFall(NarratedScene):
    VIDEO_CODE = "PHY-U1-free-fall"
    TITLE = "Free Fall"
    SUBTITLE = "Physics · Unit 1 · Kinematics"

    SCRIPT = {
        "hook_moon": (
            "Nineteen seventy one. Apollo fifteen. Astronaut David Scott stands on the "
            "Moon, a hammer in one hand, a falcon feather in the other. He lets go. No "
            "air up there. They land together."
        ),
        "hook_earth": (
            "On Earth the feather lags, but only because of the air. Remove the air, and "
            "the hammer, the feather, a bowling ball, you, all fall exactly the same way. "
            "Mass does not matter."
        ),
        "one_idea": (
            "One sentence. Free fall is not a new topic. It is uniform acceleration with "
            "the acceleration already filled in. Near Earth's surface, g is about nine "
            "point eight meters per second squared, pointing down. Same for everything."
        ),
        "strobe_setup": (
            "Let me make that number visible. Drop a ball, and take a snapshot every second."
        ),
        "strobe_run": (
            "After one second, it has fallen four point nine meters. After two, nineteen "
            "point six. After three, forty four point one. Look at the gaps. They keep "
            "growing."
        ),
        "strobe_v": (
            "Now the velocity arrow. Every second it grows by the same nine point eight "
            "meters per second. Nine point eight, nineteen point six, twenty nine point "
            "four. Velocity against time is a straight ramp, and its slope is g. That is "
            "what meters per second squared means."
        ),
        "equations": (
            "So the four kinematic equations from week two still work, exactly as "
            "written. a becomes g, delta x becomes delta y. Same selection rule: find "
            "the variable you do not have, pick the equation that leaves it out."
        ),
        "sign": (
            "Pick a direction before you start. I recommend up is positive. Then g is "
            "negative nine point eight meters per second squared for the entire flight. "
            "Going up, negative. At the top, negative. Coming down, still negative. "
            "Velocity changes sign at the peak. Acceleration never does."
        ),
        "egg_setup": (
            "Let's run it. An egg, thrown straight up at fourteen point oh meters per "
            "second from the ground. How high does it go? How long is it in the air? "
            "Two questions, two K D E A passes."
        ),
        "a_K": (
            "Part a. K, what do you know? v initial, fourteen point oh meters per second. "
            "g, negative nine point eight. And the piece students miss: at the top, "
            "v final is zero. Write it down."
        ),
        "a_DE": (
            "D, what don't you know? Delta y, in meters. E, which equation? Nobody gave "
            "you a time, so pick the one with no t. v final squared equals v initial "
            "squared plus two g delta y."
        ),
        "a_A": (
            "A, the algebra. Symbols first: delta y equals negative v initial squared "
            "over two g. Now numbers. Negative fourteen squared, negative one ninety "
            "six. Two times negative nine point eight, negative nineteen point six. "
            "Negative over negative is positive: ten point oh meters, straight up."
        ),
        "trap": (
            "Now freeze. The egg is at the top. Velocity, zero. So what is the "
            "acceleration? Most missed question in the unit. It is not zero. It is "
            "still negative nine point eight. If acceleration were zero, velocity would "
            "stay zero, and the egg would hang there forever. It doesn't. Gravity never "
            "took a break. Down it comes."
        ),
        "b_KDE": (
            "Part b. Start K fresh. v initial, fourteen point oh. g, negative nine point "
            "eight. New known: delta y is zero, the egg lands where it started. D, time "
            "in seconds. E, no v final this time: delta y equals v initial t plus one "
            "half g t squared."
        ),
        "b_A": (
            "A. Zero equals fourteen t minus four point nine t squared. Factor out a t. "
            "Two answers. t equals zero, the launch. And t equals fourteen over four "
            "point nine, about two point eight six seconds. The landing."
        ),
        "recap": (
            "Recap. Free fall is uniform acceleration with the number already filled in. "
            "Up is positive, g is negative nine point eight the whole flight. Mass does "
            "not matter. Same four equations, same K D E A. One new number, and now you "
            "know it."
        ),
    }

    # -- small helpers ---------------------------------------------------------
    def chip(self, text):
        """Section label, top-left corner."""
        return mono(text, size=22, color=INK_SOFT).to_corner(UL, buff=0.45)

    def sweep(self):
        """Fade the section off. Updaters are cleared first (an always_redraw
        object would otherwise redraw itself at full opacity mid-fade) and
        ValueTrackers are removed (they have no opacity to fade)."""
        for m in list(self.mobjects):
            m.clear_updaters()
            if isinstance(m, ValueTracker):
                self.remove(m)
        self.clear()

    @staticmethod
    def hammer():
        head = RoundedRectangle(
            width=0.62, height=0.24, corner_radius=0.05,
            fill_color=INK, fill_opacity=1, stroke_width=0,
        )
        handle = Line(ORIGIN, DOWN * 0.7, color=INK_SOFT, stroke_width=7)
        handle.next_to(head, DOWN, buff=0)
        return VGroup(head, handle)

    @staticmethod
    def feather():
        vane = Ellipse(
            width=0.26, height=0.95, fill_color=PALE_BLUE, fill_opacity=1,
            stroke_color=INK_SOFT, stroke_width=1.5,
        )
        spine = Line(vane.get_top(), vane.get_bottom(), color=INK_SOFT, stroke_width=1.5)
        barbs = VGroup(*[
            Line(
                spine.point_from_proportion(p), spine.point_from_proportion(p) + RIGHT * 0.1 + UP * 0.06,
                color=INK_SOFT, stroke_width=1,
            )
            for p in (0.3, 0.45, 0.6, 0.75)
        ])
        return VGroup(vane, spine, barbs)

    @staticmethod
    def egg():
        return Ellipse(
            width=0.4, height=0.54, fill_color="#FFFFFF", fill_opacity=1,
            stroke_color=INK, stroke_width=2.5,
        )

    def hook_drop(self, b, g_value, place_label, g_label_text, until_frac):
        """Hammer and feather dropped side by side from HOOK_DROP_M under g_value.
        The clock `tt` is real seconds; the play runs at 1/HOOK_SLOWMO speed."""
        ground = Line(LEFT * 6.6, RIGHT * 6.6, color=INK, stroke_width=3).shift(UP * HOOK_GROUND_Y)
        soil = Rectangle(
            width=13.2, height=4 + HOOK_GROUND_Y - 0.02, fill_color=PAPER_DEEP, fill_opacity=1,
            stroke_width=0,
        ).next_to(ground, DOWN, buff=0)
        place = mono(place_label, size=22, color=INK_SOFT).to_corner(UL, buff=0.45)
        g_label = eq(g_label_text, size=30, color=C_ACC).to_corner(UR, buff=0.45)
        slow = mono("½ speed", size=18, color=INK_SOFT).next_to(ground, DOWN, buff=0.25).align_to(place, LEFT)

        tt = ValueTracker(0.0)
        h = HOOK_DROP_M
        hammer, feather = self.hammer(), self.feather()
        names = VGroup(
            mono("hammer", size=20, color=INK_SOFT),
            mono("feather", size=20, color=INK_SOFT),
        )

        def place_obj(obj, x):
            def upd(m):
                height = max(0.0, h - fall_y(tt.get_value(), g_value))
                m.move_to(np.array([x, HOOK_GROUND_Y + height * HOOK_SCALE + m.height / 2, 0]))
            obj.add_updater(upd)
            upd(obj)

        place_obj(hammer, -1.3)
        place_obj(feather, 1.3)
        names[0].next_to(hammer, UP, buff=0.3)
        names[1].next_to(feather, UP, buff=0.3)
        names.shift(UP * 0.5)
        tick = DashedLine(LEFT * 2.4, RIGHT * 2.4, color=INK_SOFT, stroke_width=1.5, dash_length=0.1)
        tick.move_to(UP * (HOOK_GROUND_Y + h * HOOK_SCALE))
        tick_label = mono(f"{h:.1f} m", size=18, color=INK_SOFT).next_to(tick, LEFT, buff=0.2)

        self.play(
            FadeIn(soil), Create(ground), FadeIn(place), FadeIn(g_label),
            FadeIn(hammer), FadeIn(feather), FadeIn(names), FadeIn(tick), FadeIn(tick_label),
            run_time=b.span(0.3),
        )
        b.until(until_frac)
        t_land = math.sqrt(2 * h / g_value)
        self.add(slow)
        self.play(tt.animate.set_value(t_land), run_time=t_land * HOOK_SLOWMO, rate_func=linear)
        self.remove(slow)
        together = display("together.", size=40, color=BLUE).move_to(DOWN * 0.3)
        self.play(FadeIn(together, shift=UP * 0.15), run_time=0.5)
        return together

    # -- construct -------------------------------------------------------------
    def construct(self):
        self.section_hook()
        self.section_one_idea()
        self.section_strobe()
        self.section_equations()
        self.section_sign()
        self.section_egg()
        self.section_recap()
        self.end_card()

    # 1. Hook ------------------------------------------------------------------
    def section_hook(self):
        with self.narrate("hook_moon") as b:
            self.hook_drop(b, G_MOON, "Apollo 15 · 1971 · the Moon", "g ≈ 1.6 m/s^2 · no air", 0.66)
        self.sweep()
        with self.narrate("hook_earth") as b:
            together = self.hook_drop(b, G, "Earth · air removed", "g ≈ 9.8 m/s^2", 0.55)
            b.until(0.84)
            mass = display("Mass does not matter.", size=40, color=INK).move_to(DOWN * 0.3)
            self.play(FadeOut(together), run_time=0.3)
            self.play(FadeIn(mass, shift=UP * 0.15), run_time=0.5)
        self.sweep()

    # 2. The one idea --------------------------------------------------------
    def section_one_idea(self):
        with self.narrate("one_idea") as b:
            head = display("Free fall is not a new topic.", size=44).move_to(UP * 1.6)
            line2 = display("It is uniform acceleration", size=44).move_to(UP * 0.4)
            line3 = eq("a = g ≈ 9.8 m/s^2  downward", size=38, color=C_ACC).move_to(DOWN * 0.8)
            line4 = mono("same for everything · mass does not matter", size=24, color=INK_SOFT).move_to(DOWN * 2.0)
            self.play(FadeIn(head, shift=UP * 0.1), run_time=b.span(0.2))
            b.until(0.3)
            self.play(FadeIn(line2, shift=UP * 0.1), run_time=b.span(0.45))
            b.until(0.55)
            self.play(Write(line3), run_time=b.span(0.8))
            b.until(0.86)
            self.play(FadeIn(line4), run_time=0.5)
        self.sweep()

    # 3. The strobe drop (centerpiece) -----------------------------------------
    def section_strobe(self):
        tt = ValueTracker(0.0)

        def ball_center(t):
            return np.array([STROBE_X, STROBE_TOP_Y - fall_y(t) * STROBE_SCALE, 0])

        ball = Dot(ball_center(0), radius=0.16, color=C_POS)
        ball.add_updater(lambda m: m.move_to(ball_center(tt.get_value())))

        def v_arrow():
            t = tt.get_value()
            return vert_arrow(ball_center(t) + RIGHT * 0.45, -G * t * STROBE_VSCALE, C_VEL)

        def v_label():
            t = tt.get_value()
            if t < 0.02:
                return VGroup()
            tail = ball_center(t) + RIGHT * 0.45
            mid = tail + DOWN * G * t * STROBE_VSCALE / 2
            return mono(f"v = {G * t:.1f} m/s", size=22, color=C_VEL).next_to(mid, RIGHT, buff=0.2)

        arrow = always_redraw(v_arrow)
        vlab = always_redraw(v_label)

        # v–t axes to the right; ticks at multiples of 9.8 so the ramp's steps
        # read as the same number every second.
        axes = Axes(
            x_range=[0, 3.3, 1], y_range=[0, 32, G], x_length=5.6, y_length=4.6,
            axis_config={"include_numbers": False, "color": INK_SOFT, "stroke_width": 2,
                         "include_tip": False},
        )
        axes.shift(np.array([-0.3, STROBE_BOT_Y, 0]) - axes.c2p(0, 0))
        xt = VGroup(*[mono(str(k), size=20, color=INK_SOFT).next_to(axes.c2p(k, 0), DOWN, buff=0.15)
                      for k in (1, 2, 3)])
        yt = VGroup(*[mono(f"{G * k:.1f}", size=20, color=INK_SOFT).next_to(axes.c2p(0, G * k), LEFT, buff=0.15)
                      for k in (1, 2, 3)])
        xlab = mono("t (s)", size=20, color=INK_SOFT).next_to(axes.c2p(3.3, 0), RIGHT, buff=0.2)
        ylab = mono("speed (m/s)", size=20, color=INK_SOFT).next_to(axes.c2p(0, 32), UP, buff=0.15).align_to(axes.c2p(0, 0), LEFT)
        ramp = always_redraw(lambda: Line(
            axes.c2p(0, 0), axes.c2p(max(tt.get_value(), 0.01), G * max(tt.get_value(), 0.01)),
            color=C_VEL, stroke_width=5,
        ))

        chip = self.chip("Drop from rest · snapshot every 1 s")

        with self.narrate("strobe_setup") as b:
            self.play(FadeIn(chip), FadeIn(ball), run_time=b.span(0.3))
            self.play(Create(axes), FadeIn(xt), FadeIn(yt), FadeIn(xlab), FadeIn(ylab), run_time=b.span(0.8))
            self.add(arrow, vlab, ramp)

        ghosts, labels, dots = VGroup(), VGroup(), VGroup()
        with self.narrate("strobe_run") as b:
            # Real-time drop: 1 s of screen time per 1 s of fall, snapshot at each step.
            for k in (1, 2, 3):
                self.play(tt.animate.set_value(float(k)), run_time=1.0, rate_func=linear)
                ghost = Circle(radius=0.16, color=INK_SOFT, stroke_width=2).move_to(ball_center(k))
                lab = mono(f"{k} s  {fall_y(k):.1f} m", size=20, color=INK).next_to(ghost, LEFT, buff=0.3)
                dot = Dot(axes.c2p(k, G * k), radius=0.07, color=C_VEL)
                ghosts.add(ghost); labels.add(lab); dots.add(dot)
                self.add(ghost, lab, dot)
                self.bring_to_front(ball)
            b.until(0.78)
            # "Look at the gaps": brace the three growing gaps.
            gaps = VGroup()
            for k in (1, 2, 3):
                y0 = STROBE_TOP_Y - fall_y(k - 1) * STROBE_SCALE
                y1 = STROBE_TOP_Y - fall_y(k) * STROBE_SCALE
                gap = Line([STROBE_X - 0.3, y0 - 0.17, 0], [STROBE_X - 0.3, y1 + 0.17, 0],
                           color=C_HILITE, stroke_width=4)
                gaps.add(gap)
            self.play(LaggedStart(*[Create(g) for g in gaps], lag_ratio=0.4), run_time=b.span(0.95))

        with self.narrate("strobe_v") as b:
            self.play(FadeOut(gaps), Indicate(arrow, color=C_VEL, scale_factor=1.1), run_time=b.span(0.12))
            # Rise-over-run triangle on the ramp between t = 1 and t = 2.
            run = Line(axes.c2p(1, G), axes.c2p(2, G), color=C_ACC, stroke_width=3)
            rise = Line(axes.c2p(2, G), axes.c2p(2, 2 * G), color=C_ACC, stroke_width=3)
            run_l = mono("1 s", size=18, color=C_ACC).next_to(run, DOWN, buff=0.1)
            rise_l = mono("+9.8 m/s", size=18, color=C_ACC).next_to(rise, RIGHT, buff=0.1)
            b.until(0.28)
            self.play(Create(run), Create(rise), FadeIn(run_l), FadeIn(rise_l), run_time=b.span(0.45))
            b.until(0.55)
            # Caption under the axes (clear of the ramp), then the unit itself
            # in the open space beneath the ramp's right half.
            slope = eq("slope = +9.8 m/s every second", size=24, color=C_ACC)
            slope.move_to(np.array([2.7, -3.1, 0]))
            keep_in_frame(slope)
            self.play(Write(slope), run_time=b.span(0.75))
            b.until(0.82)
            unit = eq("g = 9.8 m/s^2", size=36, color=C_ACC).move_to(np.array([5.0, -1.5, 0]))
            keep_in_frame(unit)
            self.play(FadeIn(unit, shift=UP * 0.1), run_time=0.5)
        self.sweep()

    # 4. The four equations ----------------------------------------------------
    def section_equations(self):
        gc = f'<span foreground="{C_ACC}">g</span>'
        before = [
            "v_f = v_i + at",
            "Δx = v_i t + ½at^2",
            "v_f^2 = v_i^2 + 2aΔx",
            "Δx = ½(v_i + v_f)t",
        ]
        after = [
            f"v_f = v_i + {gc}t",
            f"Δy = v_i t + ½{gc}t^2",
            f"v_f^2 = v_i^2 + 2{gc}Δy",
            "Δy = ½(v_i + v_f)t",
        ]
        tags = ["no Δy", "no v_f", "no t", "no g"]
        eqs = VGroup(*[eq(s, size=34) for s in before]).arrange(DOWN, buff=0.55, aligned_edge=LEFT)
        eqs.move_to(np.array([-2.6, 0.3, 0]), aligned_edge=LEFT)
        eqs.shift(LEFT * (eqs.get_left()[0] + 5.6))
        tag_mobs = VGroup(*[
            eq(t, size=24, color=INK_SOFT).move_to(np.array([3.2, e.get_center()[1], 0]), aligned_edge=LEFT)
            for t, e in zip(tags, eqs)
        ])
        chip = self.chip("Week 2 equations · exactly as written")
        rule = body("Find the variable you don't have. Pick the equation that leaves it out.",
                    size=26, color=INK).to_edge(DOWN, buff=0.6)
        keep_in_frame(rule)
        swap = eq(f"a → {gc}      Δx → Δy", size=30, color=INK).to_edge(UP, buff=1.2)

        with self.narrate("equations") as b:
            self.play(FadeIn(chip), LaggedStart(*[FadeIn(e, shift=RIGHT * 0.1) for e in eqs], lag_ratio=0.2),
                      run_time=b.span(0.25))
            b.until(0.3)
            self.play(FadeIn(swap), run_time=0.5)
            b.until(0.42)
            self.play(*[Transform(e, eq(s, size=34).move_to(e, aligned_edge=LEFT)) for e, s in zip(eqs, after)],
                      run_time=b.span(0.55))
            b.until(0.6)
            self.play(LaggedStart(*[FadeIn(t) for t in tag_mobs], lag_ratio=0.2), run_time=b.span(0.75))
            b.until(0.78)
            self.play(FadeIn(rule, shift=UP * 0.1), run_time=0.6)
        self.sweep()

    # 5. Sign convention -------------------------------------------------------
    def section_sign(self):
        chip = self.chip("Sign convention · up = positive")
        axis = Arrow(np.array([-5.4, -2.4, 0]), np.array([-5.4, 2.4, 0]), buff=0, color=INK, stroke_width=4)
        plus = display("+", size=40, color=INK).next_to(axis.get_end(), UP, buff=0.1)
        up_l = mono("up = positive", size=22, color=INK).next_to(axis.get_end(), RIGHT, buff=0.35).shift(DOWN * 0.2)
        g_arrow = Arrow(np.array([-2.6, 1.0, 0]), np.array([-2.6, -0.8, 0]), buff=0, color=C_ACC, stroke_width=6)
        g_l = eq("g = −9.8 m/s^2", size=30, color=C_ACC).next_to(g_arrow, DOWN, buff=0.25)
        always = mono("the entire flight", size=20, color=C_ACC).next_to(g_l, DOWN, buff=0.15)

        blank = Square(side_length=0.01, stroke_width=0, fill_opacity=0)
        head = [blank, mono("v", size=28, color=C_VEL), mono("a", size=28, color=C_ACC)]
        rows = [("going up", "+", "−"), ("at the top", "0", "−"), ("coming down", "−", "−")]
        cells = list(head)
        for name, v, a in rows:
            cells += [mono(name, size=24, color=INK), mono(v, size=30, color=C_VEL), mono(a, size=30, color=C_ACC)]
        table = VGroup(*cells).arrange_in_grid(rows=4, cols=3, buff=(0.9, 0.5), col_alignments="lcc")
        table.move_to(np.array([2.6, 0.2, 0]))
        keep_in_frame(table)
        a_col = VGroup(*[cells[3 * r + 2] for r in range(1, 4)])
        box = SurroundingRectangle(a_col, color=C_ACC, buff=0.18, corner_radius=0.1)
        never = mono("never changes sign", size=22, color=C_ACC).next_to(table, DOWN, buff=0.45)

        with self.narrate("sign") as b:
            self.play(FadeIn(chip), GrowArrow(axis), FadeIn(plus), FadeIn(up_l), run_time=b.span(0.18))
            b.until(0.24)
            self.play(GrowArrow(g_arrow), Write(g_l), run_time=b.span(0.36))
            self.play(FadeIn(always), run_time=0.4)
            b.until(0.45)
            self.play(FadeIn(VGroup(*head)), run_time=0.4)
            for r in range(1, 4):
                b.until(0.46 + 0.1 * r)
                self.play(FadeIn(VGroup(*cells[3 * r:3 * r + 3])), run_time=0.5)
            b.until(0.82)
            self.play(Create(box), run_time=0.5)
            self.play(FadeIn(never), run_time=0.4)
        self.sweep()

    # 6. Worked example: the egg ----------------------------------------------
    def kdea_row(self, letter, lines, top_y, tag=None):
        """One row of a KDEA table: the letter in Cushman blue, then the lines."""
        L = display(letter, size=30, color=BLUE)
        content = VGroup(*lines).arrange(DOWN, buff=0.12, aligned_edge=LEFT)
        content.move_to(np.array([-0.3, top_y, 0]), aligned_edge=UL)
        L.move_to(np.array([-1.1, content[0].get_center()[1], 0]))
        row = VGroup(L, content)
        if tag:
            t = eq(tag, size=20, color=INK_SOFT).next_to(content[0], RIGHT, buff=0.4)
            row.add(t)
        keep_in_frame(row)
        return row

    def section_egg(self):
        tt = ValueTracker(0.0)
        egg = self.egg()

        def egg_center(t):
            return np.array([EGG_X, EGG_GROUND_Y + egg.height / 2 + egg_y(t) * EGG_SCALE, 0])

        egg.add_updater(lambda m: m.move_to(egg_center(tt.get_value())))
        egg.update()

        def v_arrow():
            t = tt.get_value()
            return vert_arrow(egg_center(t) + RIGHT * 0.45, egg_v(t) * EGG_VSCALE, C_VEL)

        def v_label():
            t = tt.get_value()
            v = egg_v(t)
            tail = egg_center(t) + RIGHT * 0.45
            mid = tail + UP * v * EGG_VSCALE / 2
            return mono(f"v = {signed(v)}", size=20, color=C_VEL).next_to(mid, RIGHT, buff=0.2)

        def g_arrow():
            tail = egg_center(tt.get_value()) + LEFT * 0.45 + UP * EGG_G_LIFT
            return vert_arrow(tail, -EGG_G_ARROW, C_ACC, width=6)

        def g_label():
            tail = egg_center(tt.get_value()) + LEFT * 0.45 + UP * EGG_G_LIFT
            return mono("g", size=22, color=C_ACC).next_to(tail + DOWN * EGG_G_ARROW / 2, LEFT, buff=0.15)

        varrow, vlab = always_redraw(v_arrow), always_redraw(v_label)
        garrow, glab = always_redraw(g_arrow), always_redraw(g_label)

        ground = Line(np.array([-6.6, EGG_GROUND_Y, 0]), np.array([-1.6, EGG_GROUND_Y, 0]), color=INK, stroke_width=3)
        chip = self.chip("Worked Example · the egg")
        # Convention line sits under the chip, clear of the arrows at the ground.
        conv = eq("up = +     g = −9.8 m/s^2", size=22, color=INK_SOFT).next_to(chip, DOWN, buff=0.2).align_to(chip, LEFT)

        with self.narrate("egg_setup") as b:
            self.play(FadeIn(chip), Create(ground), FadeIn(egg), FadeIn(conv), run_time=b.span(0.12))
            self.add(garrow, glab, varrow, vlab)
            self.bring_to_front(egg)
            b.until(0.2)
            # One real-time flight: 2.86 s of screen time for 2.86 s of flight.
            self.play(tt.animate.set_value(EGG_T_LAND), run_time=EGG_T_LAND, rate_func=linear)
            q1 = body("(a) How high does it go?", size=30).move_to(np.array([2.6, 1.0, 0]))
            q2 = body("(b) How long is it in the air?", size=30).move_to(np.array([2.6, 0.0, 0]))
            self.play(FadeIn(q1, shift=UP * 0.1), run_time=b.span(0.62))
            self.play(FadeIn(q2, shift=UP * 0.1), run_time=b.span(0.8))
            tt.set_value(0.0)

        # ---- Part (a): how high -------------------------------------------
        vi = f'<span foreground="{C_VEL}">v_i</span>'
        vf = f'<span foreground="{C_VEL}">v_f</span>'
        gg = f'<span foreground="{C_ACC}">g</span>'
        dy = f'<span foreground="{C_POS}">Δy</span>'
        S = 23
        K_a = self.kdea_row("K", [
            eq(f"{vi} = 14.0 m/s", size=S),
            eq(f"{vf} = 0 m/s   (at the peak)", size=S),
            eq(f"{gg} = −9.8 m/s^2", size=S),
        ], 2.75)
        D_a = self.kdea_row("D", [eq(f"{dy}   → meters", size=S)], 1.25)
        E_a = self.kdea_row("E", [eq(f"{vf}^2 = {vi}^2 + 2{gg}{dy}", size=S)], 0.55, tag="no t")
        A_lines = [
            eq(f"{dy} = −{vi}^2 / (2{gg})", size=S),
            eq("= −(14.0)^2 / (2 × −9.8)", size=S),
            eq("= −196 / −19.6", size=S),
            eq(f"{dy} = 10.0 m", size=28, color=C_POS),
        ]
        A_a = self.kdea_row("A", A_lines, -0.2)
        title_a = mono("(a) how high?", size=22, color=INK_SOFT).move_to(np.array([-0.3, 3.25, 0]), aligned_edge=LEFT)

        with self.narrate("a_K") as b:
            self.play(FadeOut(q1), FadeOut(q2), FadeIn(title_a), FadeIn(K_a[0]), run_time=b.span(0.1))
            b.until(0.2)
            self.play(FadeIn(K_a[1][0]), run_time=0.5)
            b.until(0.42)
            self.play(FadeIn(K_a[1][2]), run_time=0.5)
            b.until(0.66)
            self.play(FadeIn(K_a[1][1]), run_time=0.5)
            b.until(0.84)
            self.play(Indicate(K_a[1][1], color=C_HILITE, scale_factor=1.05), run_time=0.8)

        with self.narrate("a_DE") as b:
            self.play(FadeIn(D_a), run_time=b.span(0.15))
            b.until(0.42)
            self.play(FadeIn(E_a[0]), run_time=0.4)
            b.until(0.62)
            self.play(FadeIn(E_a[2]), run_time=0.4)
            b.until(0.72)
            self.play(Write(E_a[1]), run_time=b.span(0.95))

        # Height mark at the egg's centre height at the peak, ending left of the
        # gravity arrow so it never runs through the egg or its labels.
        peak_y = egg_center(EGG_T_PEAK)[1]
        h_line = DashedLine(np.array([-6.7, peak_y, 0]), np.array([EGG_X - 1.2, peak_y, 0]),
                            color=C_POS, stroke_width=2, dash_length=0.12)
        h_lab = eq("Δy = 10.0 m", size=18, color=C_POS).next_to(h_line, DOWN, buff=0.12).align_to(h_line, LEFT)

        with self.narrate("a_A") as b:
            self.play(FadeIn(A_a[0]), run_time=0.4)
            # Slow-motion ascent, one continuous linear play, arriving at the
            # peak just as the number lands.
            self.play(
                tt.animate.set_value(EGG_T_PEAK),
                LaggedStart(*[FadeIn(l) for l in A_lines[:3]], lag_ratio=0.45),
                run_time=b.span(0.72), rate_func=linear,
            )
            self.play(FadeIn(A_lines[3]), Create(h_line), FadeIn(h_lab), run_time=b.span(0.84))
            b.until(0.9)
            self.play(Indicate(h_lab, color=C_POS, scale_factor=1.05), run_time=0.8)

        # ---- The trap: at the peak ------------------------------------------
        with self.narrate("trap") as b:
            self.play(FadeOut(VGroup(K_a, D_a, E_a, A_a, title_a)), run_time=b.span(0.08))
            freeze = mono("at the top", size=22, color=INK_SOFT).move_to(np.array([2.6, 2.4, 0]))
            v0 = eq("v = 0", size=44, color=C_VEL).move_to(np.array([2.6, 1.5, 0]))
            aq = eq("a = ?", size=44, color=C_ACC).move_to(np.array([2.6, 0.4, 0]))
            self.play(FadeIn(freeze), FadeIn(v0), run_time=b.span(0.14))
            b.until(0.2)
            self.play(FadeIn(aq), run_time=0.5)
            b.until(0.4)
            a_ans = eq("a = −9.8 m/s^2", size=44, color=C_ACC).move_to(aq, aligned_edge=LEFT)
            keep_in_frame(a_ans)
            self.play(Transform(aq, a_ans), Indicate(garrow, color=C_ACC, scale_factor=1.3), run_time=0.8)
            b.until(0.55)
            hang = body("if a were 0:  v stays 0 → hangs forever", size=24, color=INK_SOFT)
            hang.move_to(np.array([2.6, -0.8, 0]))
            keep_in_frame(hang)
            self.play(FadeIn(hang), run_time=0.5)
            b.until(0.72)
            cross = Line(hang.get_left() + LEFT * 0.1, hang.get_right() + RIGHT * 0.1, color=C_ACC, stroke_width=3)
            never = eq("gravity never took a break", size=24, color=C_ACC).next_to(hang, DOWN, buff=0.4)
            self.play(Create(cross), run_time=0.4)
            self.play(FadeIn(never), run_time=0.4)
            b.until(0.9)
            # Real-time descent: 1.43 s on screen for 1.43 s of fall.
            self.play(tt.animate.set_value(EGG_T_LAND), run_time=EGG_T_PEAK, rate_func=linear)
            trap_group = VGroup(freeze, v0, aq, hang, cross, never)

        # ---- Part (b): how long -----------------------------------------------
        K_b = self.kdea_row("K", [
            eq(f"{vi} = 14.0 m/s", size=S),
            eq(f"{dy} = 0 m   (back at the ground)", size=S),
            eq(f"{gg} = −9.8 m/s^2", size=S),
        ], 2.75)
        D_b = self.kdea_row("D", [eq("t   → seconds", size=S)], 1.25)
        E_b = self.kdea_row("E", [eq(f"{dy} = {vi} t + ½{gg}t^2", size=S)], 0.55, tag=f"no {vf}")
        B_lines = [
            eq("0 = 14.0 t − 4.9 t^2", size=S),
            eq("0 = t (14.0 − 4.9 t)", size=S),
            eq("t = 0   (launch)", size=S),
            VGroup(
                eq("t = 14.0 / 4.9 ≈ 2.86 s", size=26, color=C_POS),
                mono("(landing)", size=20, color=INK_SOFT),
            ).arrange(RIGHT, buff=0.3),
        ]
        A_b = self.kdea_row("A", B_lines, -0.2)
        title_b = mono("(b) how long in the air?", size=22, color=INK_SOFT).move_to(np.array([-0.3, 3.25, 0]), aligned_edge=LEFT)

        with self.narrate("b_KDE") as b:
            self.play(FadeOut(trap_group), FadeOut(h_line), FadeOut(h_lab), FadeIn(title_b), FadeIn(K_b[0]),
                      run_time=b.span(0.08))
            b.until(0.16)
            self.play(FadeIn(K_b[1][0]), run_time=0.4)
            b.until(0.26)
            self.play(FadeIn(K_b[1][2]), run_time=0.4)
            b.until(0.36)
            self.play(FadeIn(K_b[1][1]), run_time=0.5)
            b.until(0.6)
            self.play(FadeIn(D_b), run_time=0.5)
            b.until(0.72)
            self.play(FadeIn(E_b[0]), FadeIn(E_b[2]), run_time=0.4)
            b.until(0.8)
            self.play(Write(E_b[1]), run_time=b.span(0.98))

        # Stopwatch under the ground line, at the left, clear of the arrows.
        clock = always_redraw(lambda: mono(f"t = {tt.get_value():.2f} s", size=24, color=INK)
                              .next_to(ground, DOWN, buff=0.3).align_to(ground, LEFT))

        with self.narrate("b_A") as b:
            tt.set_value(0.0)
            self.add(clock)
            self.play(FadeIn(A_b[0]), FadeIn(B_lines[0]), run_time=0.4)
            # The whole flight replayed in slow motion; the clock reads 2.86 s
            # exactly when the egg touches down and the answer appears.
            self.play(
                tt.animate.set_value(EGG_T_LAND),
                LaggedStart(FadeIn(B_lines[1]), FadeIn(B_lines[2]), lag_ratio=0.6),
                run_time=b.span(0.8), rate_func=linear,
            )
            self.play(FadeIn(B_lines[3]), run_time=b.span(0.92))
        self.sweep()

    # 7. Recap ------------------------------------------------------------------
    def section_recap(self):
        with self.narrate("recap") as b:
            l1 = display("Free fall = uniform acceleration", size=40).move_to(UP * 2.0)
            l2 = eq("a = g = −9.8 m/s^2   (up = +)", size=36, color=C_ACC).move_to(UP * 0.7)
            l2b = mono("for the entire flight", size=22, color=C_ACC).next_to(l2, DOWN, buff=0.2)
            l3 = mono("mass does not matter", size=26, color=INK).move_to(DOWN * 0.7)
            l4 = mono("same four equations · same KDEA", size=26, color=INK_SOFT).move_to(DOWN * 1.7)
            self.play(FadeIn(l1, shift=UP * 0.1), run_time=b.span(0.2))
            b.until(0.3)
            self.play(FadeIn(l2, shift=UP * 0.1), FadeIn(l2b), run_time=b.span(0.45))
            b.until(0.55)
            self.play(FadeIn(l3, shift=UP * 0.1), run_time=0.5)
            b.until(0.7)
            self.play(FadeIn(l4, shift=UP * 0.1), run_time=b.span(0.85))
