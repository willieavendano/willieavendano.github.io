"""
phy_u1_projectile.py — Manim CE scene: ProjectileMotion
=======================================================

Video code: PHY-U1-projectile-decomposition. Pipeline, house style and render
commands: videos/manim/README.md. Shared engine + palette: cushman.py.
Design spec: KINEMATICS-ARCHITECTURE.md, "Scene 2". Supports Part 2 of
physics/slides/u1-w4-free-fall-and-projectiles.html (same numbers as its
Worked Example 2).

The one idea: horizontal and vertical motion are independent. Gravity pulls
down, not sideways. Time is the only thing the two directions share.

Sections — every position below is computed from the physics constants at the
top of the file, scaled to the frame; nothing is hand-drawn:
  1. Hook      two coconuts leave a 15 m seawall at the same instant (one
               dropped, one launched horizontally); strobe guide lines show
               they are at the same height at every instant and splash together.
  2. Arc       a launched projectile frozen at five instants: v splits into a
               constant v_x and a changing v_y; the pieces are collected in rows.
  3. Shadows   the arc projected onto the ground (even spacing) and a wall
               (free-fall spacing), then rebuilt from the two shadows.
  4. Callback  Workshop III: v_x = v·cos θ, v_y = v·sin θ on a right triangle.
  5. Example   15.0 m wall, 12.0 m/s at 25°: two KDEA columns bridged only by
               t; the flight is animated to scale and lands at 25.5 m.
  6. Trap, recap, end card.
"""

import math

import numpy as np

from cushman import *

G = 9.8  # m/s², magnitude; sign convention on screen is up = +, so g = −9.8

# -- Hook: two coconuts off the seawall --------------------------------------
H_WALL = 15.0                            # m — the same seawall as Worked Example 2
U_HOOK = 10.0                            # m/s — horizontal launch speed of coconut 2
T_HOOK = math.sqrt(2 * H_WALL / G)       # 1.75 s — BOTH hit the water here
STROBE = 0.25                            # s between strobe instants

# -- Arc demo: a generic ground launch ---------------------------------------
V_ARC, TH_ARC = 12.0, 50.0
VX_ARC = V_ARC * math.cos(math.radians(TH_ARC))
VY_ARC = V_ARC * math.sin(math.radians(TH_ARC))
T_ARC = 2 * VY_ARC / G                   # time back to the ground
FREEZE = [0.06, 0.28, 0.50, 0.72, 0.94]  # fractions of T_ARC to freeze at

# -- Worked Example 2 (deck numbers) -----------------------------------------
V0, TH0, DY = 12.0, 25.0, -H_WALL        # 12.0 m/s, 25° above horizontal, lands 15.0 m below
VX = V0 * math.cos(math.radians(TH0))    # 10.9 m/s
VIY = V0 * math.sin(math.radians(TH0))   # 5.07 m/s
T_FLIGHT = (VIY + math.sqrt(VIY ** 2 - 2 * G * DY)) / G   # positive root: 2.34 s
RANGE = VX * T_FLIGHT                    # 25.5 m


# ---------------------------------------------------------------------------
# Small builders
# ---------------------------------------------------------------------------
def coconut(color=INK, r=0.13):
    shell = Dot(radius=r, color=color)
    shine = Dot(radius=r * 0.28, color=PAPER).move_to(shell.get_center() + (UP + LEFT) * r * 0.4)
    return VGroup(shell, shine)


def arrow(a, b, color, sw=5, tip=0.2):
    return Arrow(a, b, buff=0, color=color, stroke_width=sw, tip_length=tip,
                 max_tip_length_to_length_ratio=0.3)


def splash(p, color=BLUE):
    return VGroup(*[Line(p, p + np.array([dx, 0.32, 0]), color=color, stroke_width=2.5)
                    for dx in (-0.24, 0.0, 0.24)])


def fit(m, max_w=None, max_h=None):
    """Scale a mobject down (never up) so it fits a box."""
    s = 1.0
    if max_w and m.width > max_w:
        s = min(s, max_w / m.width)
    if max_h and m.height > max_h:
        s = min(s, max_h / m.height)
    if s < 1.0:
        m.scale(s)
    return m


def make_triangle(O, L, th_deg, sw=(7, 6)):
    """Velocity vector of length L at th_deg above horizontal from O, with its
    two components drawn tip-to-tail: v (INK), v_x and v_y (C_VEL)."""
    th = math.radians(th_deg)
    foot = O + RIGHT * L * math.cos(th)
    tip = foot + UP * L * math.sin(th)
    parts = dict(
        v=Arrow(O, tip, buff=0, color=INK, stroke_width=sw[0], tip_length=0.26,
                max_tip_length_to_length_ratio=0.15),
        x=Arrow(O, foot, buff=0, color=C_VEL, stroke_width=sw[1], tip_length=0.22,
                max_tip_length_to_length_ratio=0.15),
        y=Arrow(foot, tip, buff=0, color=C_VEL, stroke_width=sw[1], tip_length=0.22,
                max_tip_length_to_length_ratio=0.22),
        ang=Angle(Line(O, foot), Line(O, tip), radius=0.24 * L, color=INK, stroke_width=2),
        ra=RightAngle(Line(O, foot), Line(foot, tip), length=0.06 * L, color=INK_SOFT, stroke_width=2),
    )
    return parts, foot, tip


def kline(letter, text, size=20):
    """One KDEA row: a bold grey step letter (or an invisible placeholder for a
    continuation row, so the text column stays aligned) plus the content."""
    tag = (f'<span foreground="{INK_SOFT}" weight="bold">{letter}</span>'
           if letter else f'<span foreground="{PAPER}">K</span>')
    return eq(f"{tag}  {text}", size=size)


class ProjectileMotion(NarratedScene):
    VIDEO_CODE = "PHY-U1-projectile-decomposition"
    TITLE = "Projectile Motion"
    SUBTITLE = "Physics · Unit 1 · Kinematics"

    SCRIPT = {
        "hook": (
            "Picture a seawall in Miami, fifteen meters above the water. Two coconuts sit on "
            "the edge. I drop one. At the exact same instant, I fire the other one straight "
            "out, sideways. Which coconut hits the water first?"
        ),
        "race": (
            "Watch them. Same height. Same height. Same height. They splash down at the same "
            "moment. The one flying sideways still falls exactly like the one that was "
            "dropped. Gravity pulls down. It does not pull sideways. Moving sideways neither "
            "helps the fall nor fights it."
        ),
        "independence": (
            "So here is the whole trick. Horizontal motion: no acceleration, constant "
            "velocity. Vertical motion: free fall, with g. Two separate motions, happening at "
            "the same time, to the same object. The only thing they share is the clock."
        ),
        "arc": (
            "Now launch one at an angle, and freeze it at a few instants. At every freeze, "
            "the velocity splits into two pieces. The horizontal piece, v x, is the same "
            "length every single time. The vertical piece, v y, shrinks on the way up, hits "
            "zero at the very top, and grows back downward on the way down. That vertical "
            "piece is the only thing gravity touches."
        ),
        "shadows": (
            "Look at it as two shadows. The shadow on the ground moves with even spacing. "
            "That is constant velocity. The shadow on the wall moves with free fall spacing, "
            "bunched up near the top, spreading out as it falls. Put the two shadows back "
            "together, instant by instant, and you get the arc. The parabola is nothing more "
            "than those two motions glued together by time."
        ),
        "callback": (
            "Which means every projectile problem starts with a move you already own from "
            "Workshop Three. The launch velocity is a vector. Break it into components first. "
            "v x is v times cosine of theta. v y is v times sine of theta. Adjacent, cosine. "
            "Opposite, sine. Same triangle as always."
        ),
        "setup": (
            "Let's do a real one. A coconut is launched from a fifteen point oh meter seawall "
            "at twelve point oh meters per second, twenty-five degrees above the horizontal. "
            "How far from the base of the wall does it splash down?"
        ),
        "decompose": (
            "Decompose first. v x is twelve point oh times cosine of twenty-five degrees, "
            "about ten point nine meters per second. v initial y is twelve point oh times "
            "sine of twenty-five degrees, about five point oh seven meters per second. From "
            "this moment on, those two numbers live in separate columns."
        ),
        "vertical": (
            "Vertical column, K D E A. Known: v initial y is five point oh seven, delta y is "
            "negative fifteen point oh, because it lands below where it started, and g is "
            "negative nine point eight. Don't know: time. Equation: the one with no v final "
            "y. Algebra: negative fifteen equals five point oh seven t minus four point nine "
            "t squared. That's a quadratic. Take the positive root. t is about two point "
            "three four seconds."
        ),
        "horizontal": (
            "Now that time crosses the bridge into the horizontal column. Known: v x is ten "
            "point nine, and t is two point three four. Equation: delta x equals v x times "
            "t. Nothing else, because there is no horizontal acceleration. Ten point nine "
            "times two point three four. About twenty-five point five meters. Watch it fly. "
            "Splash."
        ),
        "trap": (
            "Here is the trap, and almost everyone falls in once. Twelve point oh meters per "
            "second does not belong in the vertical equation. Neither does v x. And no g "
            "ever goes in the horizontal equation. x numbers stay in the x column. y numbers "
            "stay in the y column. Two columns. Two K D E A passes. One t crossing between "
            "them."
        ),
        "recap": (
            "Horizontal: constant. Vertical: gravity. Time is the only thing they share. "
            "That independence is the whole trick."
        ),
    }

    # -- pacing helper --------------------------------------------------------
    def reveal(self, b, frac, *mobs, rt=0.45, shift=None):
        """Hold until `frac` of the line, then fade the mobjects in quickly."""
        b.until(max(0.0, frac - rt / b.duration))
        kw = {"shift": shift} if shift is not None else {}
        self.play(*[FadeIn(m, **kw) for m in mobs], run_time=rt)

    def construct(self):
        self.two_coconuts()
        self.velocity_freeze()
        self.two_shadows()
        self.workshop_callback()
        self.worked_example()
        self.the_trap()
        self.recap()

    # =========================================================================
    # 1. Hook — two coconuts, one dropped, one launched sideways
    # =========================================================================
    def two_coconuts(self):
        S = 0.30                                 # frame units per metre
        xw, yw = -3.4, -3.0                      # seawall face x, water level y
        top = yw + H_WALL * S
        wall = Rectangle(width=0.7, height=H_WALL * S, fill_color=PAPER_DEEP, fill_opacity=1,
                         stroke_color=INK_SOFT, stroke_width=2).move_to([xw - 0.35, (yw + top) / 2, 0])
        water = Rectangle(width=6.7 - xw, height=0.55, fill_color=PALE_BLUE, fill_opacity=0.8,
                          stroke_width=0).move_to([(xw + 6.7) / 2, yw - 0.275, 0])
        waterline = Line([xw, yw, 0], [6.7, yw, 0], color=BLUE, stroke_width=2.5)

        start = np.array([xw + 0.15, top + 0.14, 0])   # sitting on the edge
        tt = ValueTracker(0.0)

        def drop_pos(t):
            return start + DOWN * 0.5 * G * t * t * S

        def launch_pos(t):
            return start + RIGHT * (0.18 + U_HOOK * t * S) + DOWN * 0.5 * G * t * t * S

        dropped = always_redraw(lambda: coconut(INK).move_to(drop_pos(tt.get_value())))
        launched = always_redraw(lambda: coconut(BLUE).move_to(launch_pos(tt.get_value())))
        lab_d = mono("dropped", 22, INK).next_to(start, UP, buff=0.45).shift(LEFT * 0.7)
        lab_l = mono("launched", 22, BLUE).next_to(start, UP, buff=0.45).shift(RIGHT * 1.2)
        title = display("Which one splashes first?", size=40).to_edge(UP, buff=0.5)

        with self.narrate("hook") as b:
            self.play(FadeIn(wall), FadeIn(water), Create(waterline), run_time=b.span(0.22))
            self.play(FadeIn(dropped), FadeIn(launched), run_time=b.span(0.36))
            self.reveal(b, 0.5, lab_d)
            self.reveal(b, 0.72, lab_l)
            b.until(0.82)
            self.play(Write(title), run_time=b.span(0.98))

        with self.narrate("race") as b:
            # Strobe the fall: at each instant drop a dot on each coconut and a
            # horizontal guide between them — same height, every time.
            times = [k * STROBE for k in range(1, int(T_HOOK / STROBE) + 1)] + [T_HOOK]
            flight_end = 0.4                     # fraction of the line spent in the air
            strobes = VGroup()
            for t_k in times:
                self.play(tt.animate.set_value(t_k), rate_func=linear,
                          run_time=b.span(flight_end * t_k / T_HOOK, floor=0.1))
                d, l = drop_pos(t_k), launch_pos(t_k)
                guide = DashedLine(d, l, color=INK_SOFT, stroke_width=2, dash_length=0.1)
                strobe = VGroup(guide, Dot(d, radius=0.05, color=INK), Dot(l, radius=0.05, color=BLUE))
                strobes.add(strobe)
                self.add(strobe)
            d_land, l_land = drop_pos(T_HOOK), launch_pos(T_HOOK)
            sp = VGroup(splash([d_land[0], yw, 0]), splash([l_land[0], yw, 0]))
            self.play(Create(sp), run_time=0.3)
            same = mono("same moment", 22, BLUE).move_to([(d_land[0] + l_land[0]) / 2, yw - 0.28, 0])
            title2 = display("Same height. Same moment.", size=40).to_edge(UP, buff=0.5)
            b.until(0.5)
            self.play(ReplacementTransform(title, title2), FadeIn(same), run_time=0.6)
            title = title2
            # Gravity: one arrow, straight down, nowhere else.
            g_arrow = arrow([4.8, 1.9, 0], [4.8, 0.5, 0], C_ACC, sw=6, tip=0.25)
            g_lab = mono("g", 30, C_ACC).next_to(g_arrow, RIGHT, buff=0.15)
            title3 = display("Gravity pulls down. Not sideways.", size=40).to_edge(UP, buff=0.5)
            b.until(0.7)
            self.play(ReplacementTransform(title, title3), GrowArrow(g_arrow), FadeIn(g_lab), run_time=0.7)
            title = title3

        with self.narrate("independence") as b:
            card = VGroup(
                eq(f'<span foreground="{C_VEL}">horizontal</span>: constant velocity    a_x = 0', size=30),
                eq(f'<span foreground="{C_ACC}">vertical</span>: free fall    a_y = g', size=30),
                eq("they share only one thing: t", size=30),
            ).arrange(DOWN, aligned_edge=LEFT, buff=0.22).to_edge(UP, buff=0.45)
            b.until(0.1)
            self.play(FadeOut(title), FadeOut(lab_d), FadeOut(lab_l), FadeIn(card[0]), run_time=0.6)
            self.reveal(b, 0.5, card[1])
            self.reveal(b, 0.85, card[2])

    # =========================================================================
    # 2. Arc — freeze the velocity and split it
    # =========================================================================
    def velocity_freeze(self):
        S, VS = 0.5, 0.12                        # units per metre, units per (m/s)
        origin = np.array([-3.6, -2.3, 0])
        gy = origin[1]

        def pos(t):
            return origin + np.array([VX_ARC * t, VY_ARC * t - 0.5 * G * t * t, 0]) * S

        def vel(t):
            return np.array([VX_ARC, VY_ARC - G * t, 0])

        self.arc_pos = pos
        self.arc_gy = gy
        ground = Line([-6.7, gy, 0], [6.7, gy, 0], color=INK_SOFT, stroke_width=2)
        tt = ValueTracker(0.0)
        ball = always_redraw(lambda: coconut(BLUE).move_to(pos(tt.get_value())))
        trail = always_redraw(lambda: ParametricFunction(
            pos, t_range=[0, max(tt.get_value(), 1e-3)], color=C_POS, stroke_width=3))

        # Collection rows: every v_x copy lands here (equal), every v_y copy there (changing).
        row_vx_y, row_vy_y = -3.2, 2.1
        slots = [-0.9 + 1.3 * k for k in range(5)]
        lab_vx = eq("v_x: same every time", size=24, color=C_VEL).move_to([-6.7, row_vx_y, 0], aligned_edge=LEFT)
        lab_vy = eq("v_y: shrinks · zero · grows", size=24, color=C_VEL).move_to([-6.7, row_vy_y, 0], aligned_edge=LEFT)
        row_vx, row_vy = VGroup(), VGroup()
        for sx, f in zip(slots, FREEZE):
            v = vel(f * T_ARC)
            row_vx.add(arrow([sx, row_vx_y, 0], [sx + v[0] * VS, row_vx_y, 0], C_VEL))
            if abs(v[1]) > 1e-6:
                row_vy.add(arrow([sx, row_vy_y, 0], [sx, row_vy_y + v[1] * VS, 0], C_VEL))
            else:
                row_vy.add(Dot([sx, row_vy_y, 0], radius=0.06, color=C_VEL))

        def comp_arrows(t):
            p, v = pos(t), vel(t)
            tip_x = p + RIGHT * v[0] * VS
            a_x = arrow(p, tip_x, C_VEL)
            a_y = arrow(tip_x, tip_x + UP * v[1] * VS, C_VEL) if abs(v[1]) > 1e-6 \
                else Dot(tip_x, radius=0.06, color=C_VEL)
            a_v = arrow(p, p + v * VS, INK, sw=4)
            return a_x, a_y, a_v

        freeze = VGroup()
        move_end = [0.17, 0.33, 0.50, 0.66, 0.80]
        with self.narrate("arc") as b:
            self.clear()
            self.play(Create(ground), FadeIn(ball), run_time=b.span(0.08))
            self.add(trail)
            for k, (f, m_end) in enumerate(zip(FREEZE, move_end)):
                t_k = f * T_ARC
                self.play(tt.animate.set_value(t_k), rate_func=linear, run_time=b.span(m_end))
                a_x, a_y, a_v = comp_arrows(t_k)
                grow = [GrowArrow(a_v), GrowArrow(a_x),
                        GrowArrow(a_y) if isinstance(a_y, Arrow) else FadeIn(a_y)]
                labels = VGroup()
                if k == 0:
                    labels.add(mono("v", 24, INK).move_to(a_v.get_center() + UP * 0.22 + LEFT * 0.22),
                               eq("v_x", size=22, color=C_VEL).next_to(a_x, DOWN, buff=0.06),
                               eq("v_y", size=22, color=C_VEL).next_to(a_y, RIGHT, buff=0.06))
                if k == 2:
                    labels.add(eq("v_y = 0", size=22, color=C_VEL).next_to(a_y, UP, buff=0.12))
                self.play(*grow, FadeIn(labels), run_time=0.5)
                copies = [TransformFromCopy(a_x, row_vx[k]), TransformFromCopy(a_y, row_vy[k])]
                if k == 1:
                    copies.append(FadeIn(lab_vx))
                if k == 2:
                    copies.append(FadeIn(lab_vy))
                self.play(*copies, run_time=0.5)
                freeze.add(a_x, a_y, a_v, labels)
            g_arrow = arrow([-2.4, 1.0, 0], [-2.4, 0.3, 0], C_ACC, sw=6, tip=0.22)
            g_lab = mono("g", 28, C_ACC).next_to(g_arrow, LEFT, buff=0.12)
            self.reveal(b, 0.9, g_arrow, g_lab)
            self.play(tt.animate.set_value(T_ARC), rate_func=linear, run_time=b.span(0.99))

        self.arc_trail, self.arc_ball, self.arc_ground = trail, ball, ground
        self.arc_extras = VGroup(freeze, row_vx, row_vy, lab_vx, lab_vy, g_arrow, g_lab)

    # =========================================================================
    # 3. Shadows — the arc as two 1-D motions, then recombined
    # =========================================================================
    def two_shadows(self):
        pos, gy = self.arc_pos, self.arc_gy
        N = 8
        ts = [k / N * T_ARC for k in range(N + 1)]
        pts = [pos(t) for t in ts]
        apex_y = max(p[1] for p in pts)
        x_wall = -4.7

        arc_dots = VGroup(*[Dot(p, radius=0.06, color=C_POS) for p in pts])
        g_lines = VGroup(*[DashedLine(p, [p[0], gy, 0], color=INK_SOFT, stroke_width=1.5,
                                      dash_length=0.08, stroke_opacity=0.6) for p in pts])
        g_dots = VGroup(*[Dot([p[0], gy, 0], radius=0.07, color=C_VEL) for p in pts])
        lab_g = eq("from above: even spacing", size=22, color=C_VEL).move_to([-6.7, gy - 0.5, 0], aligned_edge=LEFT)
        wall = Line([x_wall, gy, 0], [x_wall, apex_y + 0.15, 0], color=INK_SOFT, stroke_width=2)
        w_lines = VGroup(*[DashedLine(p, [x_wall, p[1], 0], color=INK_SOFT, stroke_width=1.5,
                                      dash_length=0.08, stroke_opacity=0.6) for p in pts])
        w_dots = VGroup(*[Dot([x_wall, p[1], 0], radius=0.07, color=C_ACC) for p in pts])
        lab_w = eq("from the side: free-fall spacing", size=22, color=C_ACC).move_to([-6.7, 0.4, 0], aligned_edge=LEFT)

        with self.narrate("shadows") as b:
            self.play(FadeOut(self.arc_extras), FadeOut(self.arc_ball), run_time=b.span(0.06))
            self.play(FadeIn(arc_dots), run_time=b.span(0.12))
            self.play(Create(g_lines), FadeIn(g_dots), run_time=b.span(0.24))
            self.reveal(b, 0.32, lab_g)
            self.play(Create(wall), run_time=0.3)
            self.play(Create(w_lines), FadeIn(w_dots), run_time=b.span(0.52))
            self.reveal(b, 0.58, lab_w)
            # Recombine: forget the arc, rebuild each point from its two shadows.
            b.until(0.62)
            self.play(FadeOut(self.arc_trail), FadeOut(arc_dots), FadeOut(g_lines), FadeOut(w_lines),
                      run_time=0.5)
            rebuilds = []
            for p in pts:
                vl = DashedLine([p[0], gy, 0], p, color=C_VEL, stroke_width=1.5, dash_length=0.08, stroke_opacity=0.7)
                hl = DashedLine([x_wall, p[1], 0], p, color=C_ACC, stroke_width=1.5, dash_length=0.08, stroke_opacity=0.7)
                rebuilds.append(AnimationGroup(Create(vl), Create(hl), FadeIn(Dot(p, radius=0.07, color=C_POS))))
            self.play(LaggedStart(*rebuilds, lag_ratio=0.25), run_time=b.span(0.86))
            curve = ParametricFunction(pos, t_range=[0, T_ARC], color=C_POS, stroke_width=3)
            key = eq("two 1-D motions · one clock: t", size=28).to_edge(UP, buff=0.5)
            self.play(Create(curve), FadeIn(key), run_time=b.span(0.97))

    # =========================================================================
    # 4. Workshop III callback — components of the launch velocity
    # =========================================================================
    def workshop_callback(self):
        O = np.array([-2.6, -1.4, 0])
        tri, foot, tip = make_triangle(O, 4.2, TH0)
        base_ref = Line(O, foot + RIGHT * 0.8, color=INK_SOFT, stroke_width=2)
        labs = dict(
            v=mono("v", 28, INK).move_to(tri["v"].get_center() + UP * 0.35 + LEFT * 0.1),
            th=mono("θ", 26, INK).move_to(O + RIGHT * 1.25 + UP * 0.3),
            x=eq("v_x", size=28, color=C_VEL).next_to(tri["x"], DOWN, buff=0.15),
            y=eq("v_y", size=28, color=C_VEL).next_to(tri["y"], RIGHT, buff=0.15),
        )
        eyebrow = mono("Workshop III callback", 22, INK_SOFT).to_edge(UP, buff=0.45)
        f1 = eq("v_x = v · cos θ", size=34, color=C_VEL)
        n1 = mono("adjacent → cosine", 22, INK_SOFT)
        f2 = eq("v_y = v · sin θ", size=34, color=C_VEL)
        n2 = mono("opposite → sine", 22, INK_SOFT)
        formulas = VGroup(
            VGroup(f1, n1).arrange(DOWN, buff=0.12, aligned_edge=LEFT),
            VGroup(f2, n2).arrange(DOWN, buff=0.12, aligned_edge=LEFT),
        ).arrange(DOWN, buff=0.45, aligned_edge=LEFT).move_to([2.4, 1.7, 0])

        with self.narrate("callback") as b:
            self.clear()
            self.play(FadeIn(eyebrow), Create(base_ref), run_time=b.span(0.14))
            b.until(0.26)
            self.play(GrowArrow(tri["v"]), FadeIn(labs["v"]), run_time=0.6)
            b.until(0.4)
            self.play(GrowArrow(tri["x"]), GrowArrow(tri["y"]), Create(tri["ang"]), Create(tri["ra"]),
                      FadeIn(labs["x"]), FadeIn(labs["y"]), FadeIn(labs["th"]), run_time=0.8)
            self.reveal(b, 0.62, f1)
            self.reveal(b, 0.78, f2)
            self.reveal(b, 0.9, n1, n2)

        self.tri, self.tri_labs = tri, labs
        self.tri_extras = VGroup(eyebrow, formulas, base_ref)

    # =========================================================================
    # 5. Worked Example 2 — two KDEA columns, one bridge
    # =========================================================================
    def worked_example(self):
        # -- the small triangle, top-left ------------------------------------
        # (25° is a thin triangle: the labels sit clear of the hypotenuse, above
        # it on the left and below the base, never inside the angle.)
        O2 = np.array([-6.2, 1.25, 0])
        tri2, foot2, tip2 = make_triangle(O2, 2.0, TH0, sw=(5, 4))
        labs2 = dict(
            v=mono(f"{V0:.1f} m/s", 18, INK).move_to(O2 + RIGHT * 0.6 + UP * 1.1),
            th=mono(f"{TH0:.0f}°", 18, INK).move_to(O2 + RIGHT * 0.9 + UP * 0.2),
            x=eq("v_x", size=18, color=C_VEL).next_to(tri2["x"], DOWN, buff=0.08),
            y=eq("v_{iy}", size=18, color=C_VEL).next_to(tri2["y"], RIGHT, buff=0.08),
        )
        # -- the picture, bottom-left, to scale ------------------------------
        S = 0.16
        xw, yw = -6.0, -3.0
        top = yw + H_WALL * S
        wall = Rectangle(width=0.6, height=H_WALL * S, fill_color=PAPER_DEEP, fill_opacity=1,
                         stroke_color=INK_SOFT, stroke_width=2).move_to([xw - 0.3, (yw + top) / 2, 0])
        x_right = -1.5
        water = Rectangle(width=x_right - xw, height=0.5, fill_color=PALE_BLUE, fill_opacity=0.8,
                          stroke_width=0).move_to([(xw + x_right) / 2, yw - 0.25, 0])
        waterline = Line([xw, yw, 0], [x_right, yw, 0], color=BLUE, stroke_width=2.5)
        P0 = np.array([xw + 0.12, top + 0.1, 0])

        def pos2(t):
            return P0 + np.array([VX * t, VIY * t - 0.5 * G * t * t, 0]) * S

        land = pos2(T_FLIGHT)
        tt = ValueTracker(0.0)
        ball = always_redraw(lambda: coconut(BLUE, r=0.1).move_to(pos2(tt.get_value())))
        trail = always_redraw(lambda: ParametricFunction(
            pos2, t_range=[0, max(tt.get_value(), 1e-3)], color=C_POS, stroke_width=2.5))
        th = math.radians(TH0)
        launch_dir = arrow(P0, P0 + np.array([math.cos(th), math.sin(th), 0]) * 0.9, INK_SOFT, sw=3, tip=0.15)
        dim_h = DoubleArrow([xw + 0.35, yw, 0], [xw + 0.35, top - 0.3, 0], buff=0, color=INK_SOFT,
                            stroke_width=2, tip_length=0.12)
        h_lab = mono(f"{H_WALL:.1f} m", 20, INK_SOFT).next_to(dim_h, RIGHT, buff=0.1)
        # Sign convention sits under the arc, beside the wall (the arc never
        # dips below y = -1.5 until x > -2.9, so this pocket stays clear).
        sign = mono("up +   right +", 18, INK_SOFT).move_to([-4.0, -2.4, 0])
        dx_q = mono("Δx = ?", 20, INK).move_to([(xw + land[0]) / 2, yw - 0.3, 0])
        statement = fit(mono(f"A coconut off a {H_WALL:.1f} m seawall · {V0:.1f} m/s, {TH0:.0f}° above horizontal", 24),
                        max_w=13.2).to_edge(UP, buff=0.4)

        with self.narrate("setup") as b:
            self.play(
                FadeOut(self.tri_extras),
                *[ReplacementTransform(self.tri[k], tri2[k]) for k in self.tri],
                *[ReplacementTransform(self.tri_labs[k], labs2[k]) for k in ("x", "y")],
                FadeOut(self.tri_labs["v"]), FadeOut(self.tri_labs["th"]),
                run_time=b.span(0.2),
            )
            self.play(Write(statement), FadeIn(wall), FadeIn(water), Create(waterline), run_time=b.span(0.42))
            self.play(FadeIn(dim_h), FadeIn(h_lab), run_time=0.4)
            self.reveal(b, 0.58, ball, launch_dir, labs2["v"])
            self.reveal(b, 0.74, labs2["th"], sign)
            self.reveal(b, 0.92, dx_q)

        # -- decomposition formulas (temporary, right side) ------------------
        d1 = eq(f"v_x = {V0:.1f} · cos {TH0:.0f}° ≈ {VX:.1f} m/s", size=26, color=C_VEL)
        d2 = eq(f"v_{{iy}} = {V0:.1f} · sin {TH0:.0f}° ≈ {VIY:.2f} m/s", size=26, color=C_VEL)
        decomp = VGroup(d1, d2).arrange(DOWN, buff=0.35, aligned_edge=LEFT).move_to([2.6, 1.6, 0])
        keep_in_frame(decomp)
        # The two numbers stay on screen under the triangle for the rest of the example.
        x_num = eq(f"v_x ≈ {VX:.1f} m/s", size=20, color=C_VEL).move_to([-6.6, 0.55, 0], aligned_edge=LEFT)
        y_num = eq(f"v_{{iy}} ≈ {VIY:.2f} m/s", size=20, color=C_VEL).move_to([-6.6, 0.18, 0], aligned_edge=LEFT)

        # -- the two KDEA columns --------------------------------------------
        x1, x2 = -1.6, 3.2                     # left edges
        widths = {x1: 4.5, x2: 3.5}
        head_y = 2.75
        head_v = mono("VERTICAL (y)", 24, C_ACC, weight=BOLD).move_to([x1, head_y, 0], aligned_edge=LEFT)
        head_h = mono("HORIZONTAL (x)", 24, C_VEL, weight=BOLD).move_to([x2, head_y, 0], aligned_edge=LEFT)
        divider = DashedLine([3.05, head_y + 0.25, 0], [3.05, -1.2, 0], color=INK_SOFT,
                             stroke_width=1.5, dash_length=0.1)
        v_rows = [
            ("K", f"v_{{iy}} = {VIY:.2f} m/s"),
            ("", f"Δy = −{H_WALL:.1f} m"),
            ("", f"g = −{G:.1f} m/s²"),
            ("D", "t = ?"),
            ("E", "Δy = v_{iy}t + ½gt²"),
            ("A", f"−{H_WALL:.1f} = {VIY:.2f}t − {G / 2:.1f}t²"),
            ("", "quadratic → positive root"),
            ("", f"t ≈ {T_FLIGHT:.2f} s"),
        ]
        h_rows = [
            ("K", f"v_x = {VX:.1f} m/s"),
            ("", f"t = {T_FLIGHT:.2f} s"),
            ("", "a_x = 0"),
            ("D", "Δx = ?"),
            ("E", "Δx = v_x·t"),
            ("A", f"Δx = {VX:.1f} × {T_FLIGHT:.2f}"),
            ("", f"Δx ≈ {RANGE:.1f} m"),
        ]
        col_v = VGroup(*[kline(l, t) for l, t in v_rows]).arrange(DOWN, buff=0.14, aligned_edge=LEFT)
        col_h = VGroup(*[kline(l, t) for l, t in h_rows]).arrange(DOWN, buff=0.14, aligned_edge=LEFT)
        for col, x_left in ((col_v, x1), (col_h, x2)):
            fit(col, max_w=widths[x_left])
            col.next_to([x_left, head_y - 0.35, 0], DOWN, buff=0, aligned_edge=LEFT)
            col.shift(RIGHT * (x_left - col.get_left()[0]))
        t_box = SurroundingRectangle(col_v[-1], color=C_HILITE, buff=0.08, stroke_width=2)
        t_box2 = SurroundingRectangle(col_h[1], color=C_HILITE, buff=0.08, stroke_width=2)
        bridge = arrow([col_v[1].get_right()[0] + 0.35, col_h[1].get_y(), 0],
                       [col_h[1].get_left()[0] - 0.12, col_h[1].get_y(), 0], C_HILITE, sw=4, tip=0.2)
        bridge_lab = mono("t", 22, C_HILITE).next_to(bridge, UP, buff=0.08)
        ans_box = SurroundingRectangle(col_h[-1], color=C_POS, buff=0.08, stroke_width=2)
        self.cols = VGroup(head_v, head_h, divider, col_v, col_h, t_box, t_box2, bridge, bridge_lab, ans_box)

        with self.narrate("decompose") as b:
            self.reveal(b, 0.14, d1)
            b.until(0.4)
            self.play(TransformFromCopy(d1, x_num), run_time=0.6)
            self.reveal(b, 0.52, d2)
            b.until(0.72)
            self.play(TransformFromCopy(d2, y_num), run_time=0.6)
            b.until(0.84)
            self.play(FadeOut(decomp), FadeIn(head_v), FadeIn(head_h), Create(divider), run_time=0.7)

        with self.narrate("vertical") as b:
            for frac, row in zip([0.12, 0.27, 0.43, 0.5, 0.58, 0.7, 0.85, 0.95], col_v):
                self.reveal(b, frac, row, shift=RIGHT * 0.15)
            self.play(Create(t_box), run_time=0.4)

        with self.narrate("horizontal") as b:
            b.until(0.06)
            self.play(TransformFromCopy(col_v[-1], col_h[1]), GrowArrow(bridge), FadeIn(bridge_lab),
                      run_time=0.9)
            self.play(Create(t_box2), run_time=0.3)
            self.reveal(b, 0.27, col_h[0], shift=RIGHT * 0.15)
            self.reveal(b, 0.36, col_h[2], shift=RIGHT * 0.15)
            self.reveal(b, 0.43, col_h[3], shift=RIGHT * 0.15)
            self.reveal(b, 0.52, col_h[4], shift=RIGHT * 0.15)
            self.reveal(b, 0.66, col_h[5], shift=RIGHT * 0.15)
            # Fly it, to scale, and land on the number.
            self.add(trail)
            self.play(tt.animate.set_value(T_FLIGHT), rate_func=linear, run_time=b.span(0.86))
            dim_x = Line([xw, yw - 0.15, 0], [land[0], yw - 0.15, 0], color=INK, stroke_width=2)
            ticks = VGroup(*[Line([x, yw - 0.25, 0], [x, yw - 0.05, 0], color=INK, stroke_width=2)
                             for x in (xw, land[0])])
            dx_a = mono(f"Δx ≈ {RANGE:.1f} m", 20, C_POS, weight=BOLD).move_to([(xw + land[0]) / 2, yw - 0.38, 0])
            self.play(Create(splash([land[0], yw, 0])), ReplacementTransform(dx_q, dx_a),
                      Create(dim_x), FadeIn(ticks), run_time=0.5)
            self.reveal(b, 0.95, col_h[6], shift=RIGHT * 0.15)
            self.play(Create(ans_box), run_time=0.4)

    # =========================================================================
    # 6. The trap — never mix x-numbers and y-numbers
    # =========================================================================
    def the_trap(self):
        cx = 2.55                              # centre of the free area under the columns
        wrong1 = eq(f'Δy = <span foreground="{C_HILITE}">{V0:.1f}</span>·t + ½gt²', size=30).move_to([cx, -1.85, 0])
        note1 = eq(f"{V0:.1f} m/s is the whole vector, not v_{{iy}}", 18, INK_SOFT).next_to(wrong1, DOWN, buff=0.12)
        wrong2 = eq(f'Δx = v_x·t <span foreground="{C_HILITE}">+ ½gt²</span>', size=30).move_to([cx, -2.95, 0])
        note2 = mono("no g in the x column", 18, INK_SOFT).next_to(wrong2, DOWN, buff=0.12)
        keep_in_frame(note2)
        cross1 = Cross(wrong1, stroke_color=C_ACC, stroke_width=4)
        cross2 = Cross(wrong2, stroke_color=C_ACC, stroke_width=4)
        key = fit(eq("x stays in x  ·  y stays in y  ·  only t crosses", size=24), max_w=7.2).move_to([cx, -2.3, 0])

        with self.narrate("trap") as b:
            self.reveal(b, 0.2, wrong1, note1)
            b.until(0.32)
            self.play(Create(cross1), run_time=0.3)
            self.reveal(b, 0.48, wrong2, note2)
            b.until(0.56)
            self.play(Create(cross2), run_time=0.3)
            b.until(0.64)
            self.play(FadeOut(VGroup(wrong1, note1, cross1, wrong2, note2, cross2)), FadeIn(key), run_time=0.6)
            b.until(0.8)
            self.play(Indicate(self.cols[0], color=C_ACC), Indicate(self.cols[1], color=C_VEL), run_time=0.8)
            b.until(0.9)
            self.play(Indicate(self.cols[7], color=C_HILITE, scale_factor=1.3),
                      Indicate(self.cols[8], color=C_HILITE, scale_factor=1.3), run_time=0.8)

    # =========================================================================
    # 7. Recap + end card
    # =========================================================================
    def recap(self):
        lines = VGroup(
            eq(f'<span foreground="{C_VEL}">Horizontal</span>: constant v_x', size=36),
            eq(f'<span foreground="{C_ACC}">Vertical</span>: free fall, g', size=36),
            eq("They share only t", size=36),
        ).arrange(DOWN, buff=0.4).move_to(ORIGIN)
        with self.narrate("recap") as b:
            self.clear()
            self.reveal(b, 0.2, lines[0])
            self.reveal(b, 0.45, lines[1])
            self.reveal(b, 0.75, lines[2])
        self.end_card()
