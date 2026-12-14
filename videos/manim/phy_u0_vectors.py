"""
phy_u0_vectors.py — Manim CE scene: VectorComponents
=====================================================

Video code: PHY-U0-vectors-components

A narrated scene built on cushman.py: a delivery drone's 5 km displacement at
37° north of east is decomposed into its east (x) and north (y) components,
the right triangle is relabelled opposite/adjacent/hypotenuse, and SOH-CAH-TOA
turns into 4.0 km east and 3.0 km north — the classic 3-4-5 triangle. The words
are spoken as the picture moves; every label is Pango `Text` (no LaTeX).

Render:
    ./render.sh phy_u0_vectors.py VectorComponents draft
"""

import math

from cushman import *

# ---------------------------------------------------------------------------
# The story's numbers. A drone launches from a fixed pad and flies a
# straight-line displacement of 5 km at 37 degrees north of east. Because
# cos(37 deg) ~ 0.7986 and sin(37 deg) ~ 0.6018, 5 km at 37 degrees resolves
# to (almost exactly) a 3-4-5 right triangle — deliberately chosen so the
# on-screen arithmetic lands on clean, memorable numbers.
# ---------------------------------------------------------------------------
ANGLE_DEG = 37
HYP_KM = 5.0
ADJ_KM = round(HYP_KM * math.cos(math.radians(ANGLE_DEG)), 1)  # -> 4.0 km east
OPP_KM = round(HYP_KM * math.sin(math.radians(ANGLE_DEG)), 1)  # -> 3.0 km north

# Layout: the triangle lives on the left half of the frame, and the right half
# is a "work column" where the reasoning is written out line by line.
SCALE = 1.1    # manim units per kilometer — screen size only, not physics
COL_X = 0.75   # left edge of the work column


def in_column(mobject, y):
    """Left-align a mobject in the work column at height y."""
    mobject.move_to(UP * y)
    mobject.align_to(RIGHT * COL_X, LEFT)
    return mobject


class VectorComponents(NarratedScene):
    """A displacement vector decomposed into components, with SOH-CAH-TOA
    shown as geometry on the resulting right triangle."""

    VIDEO_CODE = "PHY-U0-vectors-components"
    TITLE = "Vectors & Components"
    SUBTITLE = "Physics · Unit 0 · Triangles & Vectors"
    SCRIPT = {
        "hook": (
            "Every GPS route, every airplane heading, every pass a quarterback throws "
            "comes down to one move: taking an arrow, and breaking it into two pieces. "
            "Let's learn that move."
        ),
        "drone": (
            "A delivery drone lifts off from South Beach and flies five kilometers, in a "
            "straight line, thirty-seven degrees north of east. That arrow is its "
            "displacement: how far it went, and in which direction."
        ),
        "decompose": (
            "Now ask a different question. How far east did it actually get? And how far "
            "north? Drop a line straight down from the tip, and the arrow splits into two "
            "pieces: an east piece, which we'll call x, and a north piece, y. And notice "
            "what just appeared. A right triangle."
        ),
        "sohcahtoa": (
            "A right triangle means your old friend SOH CAH TOA is back. But don't think "
            "of it as formulas to memorize. Those are just names for the sides of this "
            "triangle. The side touching the angle is the adjacent. The side across from "
            "the angle is the opposite. And the arrow itself, the longest side, is the "
            "hypotenuse."
        ),
        "cosine": (
            "Start with the east piece. It's adjacent to the angle, and adjacent means "
            "cosine. Cosine of thirty-seven degrees is adjacent over hypotenuse. So the "
            "adjacent side is five kilometers times the cosine of thirty-seven degrees. "
            "About four kilometers east."
        ),
        "sine": (
            "The north piece sits opposite the angle, and opposite means sine. Five "
            "kilometers times the sine of thirty-seven degrees. About three kilometers "
            "north."
        ),
        "threefourfive": (
            "Four, three, five. That's the famous three four five right triangle, and "
            "it's exactly why physics teachers love thirty-seven degrees. One arrow "
            "pointing off at an angle just became two simple numbers. Four east. Three "
            "north."
        ),
        "outro": (
            "Remember this move. Any time something travels at an angle, a kicked ball, "
            "a launched coconut, you break it into components first. Cosine for the side "
            "that touches the angle. Sine for the side across from it."
        ),
    }

    def construct(self):
        # The triangle's three corners, computed once from the story's numbers.
        self.origin = LEFT * 6.0 + DOWN * 2.0                 # O: launch pad
        self.foot = self.origin + RIGHT * ADJ_KM * SCALE      # Q: directly below the tip
        self.tip = self.foot + UP * OPP_KM * SCALE            # P: where the drone ends up

        self.preview_the_move()
        self.fly_the_drone()
        self.decompose_into_components()
        self.reveal_soh_cah_toa()
        self.compute_adjacent_cosine()
        self.compute_opposite_sine()
        self.call_out_three_four_five()
        self.recap_the_move()
        self.end_card()

    # -- 1. Hook: one arrow becomes two ----------------------------------------
    def preview_the_move(self):
        """A bare arrow splits into a sideways piece and an upward piece —
        the whole video in four seconds, before any numbers show up."""
        start = LEFT * 2.2 + DOWN * 1.3
        end = RIGHT * 2.2 + UP * 1.5
        corner = RIGHT * 2.2 + DOWN * 1.3
        arrow = Arrow(start, end, buff=0, color=BLUE, stroke_width=8, tip_length=0.3)
        across = Arrow(start, corner, buff=0, color=INK, stroke_width=6, tip_length=0.24)
        upward = Arrow(corner, end, buff=0, color=INK, stroke_width=6, tip_length=0.24)

        with self.narrate("hook") as b:
            self.play(GrowArrow(arrow), run_time=b.span(0.3))
            b.until(0.5)
            # "taking an arrow, and breaking it into two pieces"
            self.play(Indicate(arrow, color=BRIGHT, scale_factor=1.04), run_time=b.span(0.6))
            self.play(GrowArrow(across), run_time=b.span(0.7))
            self.play(GrowArrow(upward), run_time=b.span(0.8))
            b.until(0.9)
            self.play(FadeOut(VGroup(arrow, across, upward)), run_time=b.span(1.0))

    # -- 2. The displacement vector ---------------------------------------------
    def fly_the_drone(self):
        """Compass axes, then the drone flies its 5 km at 37 degrees and
        leaves the displacement arrow behind it."""
        east_axis = Arrow(
            self.origin, self.origin + RIGHT * 5.1,
            buff=0, color=INK_SOFT, stroke_width=2, tip_length=0.18,
        )
        north_axis = Arrow(
            self.origin, self.origin + UP * 4.2,
            buff=0, color=INK_SOFT, stroke_width=2, tip_length=0.18,
        )
        east_label = mono("EAST", size=20, color=INK_SOFT).next_to(east_axis.get_end(), RIGHT, buff=0.15)
        north_label = mono("NORTH", size=20, color=INK_SOFT).next_to(north_axis.get_end(), UP, buff=0.15)
        pad_dot = Dot(self.origin, color=INK, radius=0.07)
        pad_label = mono("launch pad", size=18, color=INK_SOFT).next_to(pad_dot, DOWN, buff=0.2)

        where = in_column(body("A delivery drone\nleaves South Beach.", size=30), 2.2)
        numbers = in_column(mono("5 km · 37° north of east", size=24, color=BLUE), 1.2)
        meaning = in_column(body("Displacement:\nhow far, and which way.", size=26, color=INK_SOFT), 0.0)

        vector = Arrow(
            self.origin, self.tip, buff=0, color=BLUE, stroke_width=7,
            tip_length=0.28, max_tip_length_to_length_ratio=0.15,
        )
        drone = Dot(self.origin, color=BLUE, radius=0.11)

        # Labels ride along the arrow, on its upper side, so nothing sits on
        # top of the line itself.
        angle = math.radians(ANGLE_DEG)
        midpoint = (self.origin + self.tip) / 2
        normal = np.array([-math.sin(angle), math.cos(angle), 0])
        self.vector_label = mono("5 km", size=28, color=BLUE).rotate(angle).move_to(midpoint + normal * 0.32)
        self.hyp_label = mono("hypotenuse", size=22, color=BLUE).rotate(angle).move_to(midpoint + normal * 0.74)

        angle_arc = Angle(east_axis, Line(self.origin, self.tip), radius=0.9, color=INK)
        angle_label = mono(f"{ANGLE_DEG}°", size=26, color=INK).move_to(self.origin + RIGHT * 1.25 + UP * 0.42)

        with self.narrate("drone") as b:
            self.play(
                Create(east_axis), Create(north_axis),
                FadeIn(east_label), FadeIn(north_label), FadeIn(pad_dot), FadeIn(pad_label),
                run_time=b.span(0.12),
            )
            self.play(Write(where), run_time=b.span(0.23))
            # "...and flies five kilometers, in a straight line"
            self.play(
                Create(vector), MoveAlongPath(drone, Line(self.origin, self.tip)),
                run_time=b.span(0.46),
            )
            self.play(FadeOut(drone), Write(self.vector_label), run_time=b.span(0.52))
            # "thirty-seven degrees north of east"
            self.play(Create(angle_arc), Write(angle_label), Write(numbers), run_time=b.span(0.64))
            b.until(0.7)
            self.play(Write(meaning), Indicate(vector, color=BRIGHT, scale_factor=1.03), run_time=b.span(0.9))

        self.vector = vector
        self.intro_notes = VGroup(where, numbers, meaning)

    # -- 3. Decompose into x/y components --------------------------------------
    def decompose_into_components(self):
        """Drop a dashed line from the tip to the east axis, then solidify the
        two pieces it reveals: O->Q (east) and Q->P (north)."""
        how_far_east = in_column(body("How far east?", size=32), 2.2)
        how_far_north = in_column(body("How far north?", size=32), 1.5)
        triangle_note = in_column(display("A right triangle.", size=40, color=BLUE), 0.2)

        projection = DashedLine(self.tip, self.foot, color=INK_SOFT, stroke_width=3, dash_length=0.12)
        x_component = Arrow(self.origin, self.foot, buff=0, color=INK, stroke_width=6, tip_length=0.22)
        y_component = Arrow(self.foot, self.tip, buff=0, color=INK, stroke_width=6, tip_length=0.22)
        self.x_label = mono("x", size=28, color=INK).next_to(x_component, DOWN, buff=0.2)
        self.y_label = mono("y", size=28, color=INK).next_to(y_component, RIGHT, buff=0.2)
        right_angle = RightAngle(
            Line(self.foot, self.origin), Line(self.foot, self.tip), length=0.3, color=INK,
        )

        with self.narrate("decompose") as b:
            self.play(FadeOut(self.intro_notes), run_time=b.span(0.08))
            b.until(0.1)
            self.play(Write(how_far_east), run_time=b.span(0.23))
            self.play(Write(how_far_north), run_time=b.span(0.31))
            # "Drop a line straight down from the tip"
            self.play(Create(projection), run_time=b.span(0.47))
            b.until(0.61)
            # "an east piece, which we'll call x"
            self.play(GrowArrow(x_component), Write(self.x_label), run_time=b.span(0.74))
            # "and a north piece, y"
            self.play(GrowArrow(y_component), Write(self.y_label), FadeOut(projection), run_time=b.span(0.84))
            # "And notice what just appeared. A right triangle."
            self.play(Create(right_angle), run_time=b.span(0.93))
            self.play(Write(triangle_note), run_time=b.span(1.0))

        self.x_component = x_component
        self.y_component = y_component
        self.questions = VGroup(how_far_east, how_far_north, triangle_note)

    # -- 4. SOH-CAH-TOA as geometry --------------------------------------------
    def reveal_soh_cah_toa(self):
        """The mnemonic, then the triangle's own sides renamed opposite /
        adjacent / hypotenuse: SOH-CAH-TOA describes THIS triangle."""
        mnemonic = in_column(mono("SOH   CAH   TOA", size=36, weight=BOLD), 3.2)
        names = VGroup(
            in_column(mono("adjacent · touches the angle", size=22), 2.2),
            in_column(mono("opposite · across from it", size=22), 1.6),
            in_column(mono("hypotenuse · the longest side", size=22, color=BLUE), 1.0),
        )
        adjacent_label = mono("adjacent", size=24).next_to(self.x_component, DOWN, buff=0.2)
        opposite_label = mono("opposite", size=24).next_to(self.y_component, RIGHT, buff=0.2)

        with self.narrate("sohcahtoa") as b:
            self.play(FadeOut(self.questions), run_time=b.span(0.06))
            self.play(Write(mnemonic), run_time=b.span(0.2))
            b.until(0.5)
            # "The side touching the angle is the adjacent."
            self.play(Transform(self.x_label, adjacent_label), Write(names[0]), run_time=b.span(0.62))
            # "The side across from the angle is the opposite."
            self.play(Transform(self.y_label, opposite_label), Write(names[1]), run_time=b.span(0.77))
            # "And the arrow itself, the longest side, is the hypotenuse."
            self.play(Write(self.hyp_label), Write(names[2]), run_time=b.span(0.97))

        self.mnemonic = mnemonic
        self.names = names

    # -- 5a. The east component: cosine ----------------------------------------
    def compute_adjacent_cosine(self):
        """CAH: 5 km × cos 37° -> 4.0 km east, written out in the work column."""
        cah = self.mnemonic[3:6]
        setup = in_column(mono("cos 37° = adjacent / hypotenuse", size=22), 2.2)
        solve = in_column(mono("adjacent = 5 km × cos 37°", size=22), 1.65)
        result = in_column(mono(f"≈ {ADJ_KM:.1f} km east", size=30, color=BLUE, weight=BOLD), 1.0)

        with self.narrate("cosine") as b:
            self.play(
                FadeOut(self.names),
                Indicate(self.x_component, color=BRIGHT, scale_factor=1.05),
                run_time=b.span(0.12),
            )
            # "adjacent means cosine"
            b.until(0.2)
            self.play(cah.animate.set_color(BLUE), Indicate(cah, color=BRIGHT), run_time=b.span(0.32))
            self.play(Write(setup), run_time=b.span(0.5))
            b.until(0.55)
            self.play(Write(solve), run_time=b.span(0.8))
            # "About four kilometers east."
            self.play(Write(result), run_time=b.span(0.97))

        self.cah_work = VGroup(setup, solve, result)

    # -- 5b. The north component: sine -----------------------------------------
    def compute_opposite_sine(self):
        """SOH: 5 km × sin 37° -> 3.0 km north."""
        soh = self.mnemonic[0:3]
        setup = in_column(mono("sin 37° = opposite / hypotenuse", size=22), -0.1)
        solve = in_column(mono("opposite = 5 km × sin 37°", size=22), -0.65)
        result = in_column(mono(f"≈ {OPP_KM:.1f} km north", size=30, color=BLUE, weight=BOLD), -1.3)

        with self.narrate("sine") as b:
            self.play(Indicate(self.y_component, color=BRIGHT, scale_factor=1.05), run_time=b.span(0.2))
            # "opposite means sine"
            self.play(soh.animate.set_color(BLUE), Indicate(soh, color=BRIGHT), run_time=b.span(0.42))
            self.play(Write(setup), run_time=b.span(0.55))
            self.play(Write(solve), run_time=b.span(0.8))
            # "About three kilometers north."
            self.play(Write(result), run_time=b.span(0.97))

        self.soh_work = VGroup(setup, solve, result)

    # -- 6. The punchline: it's a 3-4-5 triangle --------------------------------
    def call_out_three_four_five(self):
        """Put the three lengths on the triangle itself and name the pattern."""
        four = mono(f"{ADJ_KM:.1f} km", size=26, color=BLUE, weight=BOLD).next_to(self.x_component, DOWN, buff=0.2)
        three = mono(f"{OPP_KM:.1f} km", size=26, color=BLUE, weight=BOLD).next_to(self.y_component, RIGHT, buff=0.2)
        headline = in_column(display("The 3-4-5 triangle", size=38, color=BLUE), -2.35)
        why = in_column(mono("why physics loves 37°", size=22, color=INK_SOFT), -2.95)

        with self.narrate("threefourfive") as b:
            # "Four, three, five."
            self.play(
                Transform(self.x_label, four), Transform(self.y_label, three),
                FadeOut(self.hyp_label), run_time=b.span(0.1),
            )
            self.play(Write(headline), run_time=b.span(0.3))
            self.play(Write(why), run_time=b.span(0.55))
            b.until(0.6)
            # "One arrow pointing off at an angle just became two simple numbers."
            self.play(Indicate(self.vector, color=BRIGHT, scale_factor=1.04), run_time=b.span(0.72))
            self.play(
                Indicate(self.x_component, color=BRIGHT, scale_factor=1.05),
                Indicate(self.x_label, color=BRIGHT),
                run_time=b.span(0.9),
            )
            self.play(
                Indicate(self.y_component, color=BRIGHT, scale_factor=1.05),
                Indicate(self.y_label, color=BRIGHT),
                run_time=b.span(1.0),
            )

        self.callout = VGroup(headline, why)

    # -- 7. Recap: the move, for any angle --------------------------------------
    def recap_the_move(self):
        """Swap the worked numbers for the general rule the student keeps."""
        any_angle = in_column(body("Any angle. Same move.", size=32), 2.0)
        cos_rule = in_column(
            mono("adjacent = hypotenuse × cos θ", size=22, t2c={"cos θ": BLUE}), 0.9,
        )
        sin_rule = in_column(
            mono("opposite = hypotenuse × sin θ", size=22, t2c={"sin θ": BLUE}), 0.2,
        )

        with self.narrate("outro") as b:
            self.play(
                FadeOut(self.cah_work), FadeOut(self.soh_work), FadeOut(self.callout),
                run_time=b.span(0.1),
            )
            self.play(Write(any_angle), run_time=b.span(0.4))
            b.until(0.55)
            # "Cosine for the side that touches the angle."
            self.play(
                Write(cos_rule), Indicate(self.x_component, color=BRIGHT, scale_factor=1.05),
                run_time=b.span(0.77),
            )
            # "Sine for the side across from it."
            self.play(
                Write(sin_rule), Indicate(self.y_component, color=BRIGHT, scale_factor=1.05),
                run_time=b.span(0.98),
            )
