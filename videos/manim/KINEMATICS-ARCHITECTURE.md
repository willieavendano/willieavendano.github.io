# Kinematics Video Architecture (Unit 1)

Design spec for the Unit 1 concept videos. Pipeline, palette and house style are in
`README.md`; every scene builds on `cushman.py` and is narrated. Naming `PHY-U1-<slug>`.

Principle: **animate the one idea a static slide can't show.** A deck can list
the kinematic equations; only motion can show a slope *becoming* the next graph.
Reserve Manim for those; everything else is a deck or a tablet walkthrough.

## Slate

| Code | Scene file | Serves |
|---|---|---|
| `PHY-U0-vectors-components` | `phy_u0_vectors.py` | Workshop III + projectiles |
| `PHY-U1-motion-graphs` | `phy_u1_motion_graphs.py` | Weeks 1–2 (the slope chain; the signature of uniform acceleration) |
| `PHY-U1-kinematic-equations` | `phy_u1_kinematic_equations.py` | Week 2 (the four equations as one v–t picture; choosing one) |
| `PHY-U1-cart-lab-preview` | `phy_u1_cart_lab.py` | Week 3 (pre-lab: setup, data, x vs t², slope = ½a) |
| `PHY-U1-free-fall` | `phy_u1_free_fall.py` | Week 4, Part 1 |
| `PHY-U1-projectile-decomposition` | `phy_u1_projectile.py` | Week 4, Part 2 (cued on the "independent" slide) |

The kinematic-equations video shows where the equations come from as *geometry* — area
under the v–t ramp — which is the part only animation can do. Line-by-line algebra
practice (a full KDEA problem worked by hand) still belongs to the tablet-walkthrough
lane in `docs/recording-kit.md`.

The two scene specs below are the original design notes for the motion-graphs and
projectile videos, kept for the reasoning behind their beats.

## Scene 1 — `PHY-U1-motion-graphs` (the hero, ~75s)

**One idea:** the slope of the position graph *is* the velocity graph; the slope
of the velocity graph *is* the acceleration graph. Three stacked axes update in
lockstep with a moving cart.

Beats:
1. A cart on a track at the top; three empty stacked axes below (x–t, v–t, a–t),
   shared time axis, Fragment-Mono labels.
2. **Constant velocity:** cart glides steadily → x–t traces a straight ramp,
   v–t a flat positive line, a–t sits at zero. Caption: "steady speed = straight
   position line, flat velocity, zero acceleration."
3. **Speeding up:** cart accelerates → x–t curves upward (concave), v–t ramps
   linearly, a–t a flat positive line. Highlight the tangent slope on x–t and
   drop it onto v–t as the SAME value — the "slope becomes the next graph" reveal.
4. **Repeat once for slowing down** (negative a) so the sign logic lands.
5. Title card: "Each graph is the slope of the one above it."

Build notes: use `Axes`, a `Dot`/`Rectangle` cart on a `NumberLine`, `ValueTracker`
for time, `always_redraw` for the tracing dots and the tangent line. Deterministic
(no random). Keep three panels inside frame — scale down if tight (the
`keep_in_frame` habit from the vectors scene).

## Scene 2 — `PHY-U1-projectile-decomposition` (~70s)

**One idea:** horizontal and vertical motions are independent; that independence
is the entire trick of projectile motion. Directly reuses the Workshop III
components language.

Beats:
1. Launch a projectile on a parabolic path (a monkey/ball; Miami flavor welcome —
   a coconut off a seawall).
2. At several instants, freeze and show the velocity vector decomposing into a
   **constant** horizontal component (same arrow length every time) and a
   **changing** vertical component (shrinks to zero at apex, grows downward after).
3. Split-screen the two 1-D motions: horizontal = constant velocity (even spacing),
   vertical = free fall (accelerating spacing). Then recombine into the parabola.
4. Payoff card: "Horizontal: constant. Vertical: gravity. They never talk to each
   other — solve them separately, KDEA each."

Build notes: parametric parabola via `ParametricFunction` or manual kinematics with
a `ValueTracker`; component arrows via `Arrow` keyed to the parametric velocity.
Ends by explicitly invoking KDEA (the house protocol) so it threads Unit 0 → Unit 1.

## Render + publish

Per `README.md`: `./render.sh <file>.py <Scene> final` for the narrated 1080p60 export
and captions, then upload per `docs/recording-kit.md` and paste the YouTube id into the
course README Materials entry for that week.
