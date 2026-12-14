# Assemble the cleanup rover

**First make a cardboard fit model.** Draw a 164 × 120 mm lower deck. The tires extend the width to 180 mm. In the five modeled poses the scoop reaches up to about 243 mm overall length. Leave extra room for steering, connectors and cables.

- Front is +X, left is +Y and height above the floor is Z. The axle sits at X = 44 mm. A 65 mm wheel puts its center 32.5 mm above the floor.
- Print four deck pillars, two upper links and one of every other STL. Use the Bambu Studio figures in the print queue. The CAD validation file uses a simpler estimate without supports.
- Inspect the mesh and support preview. Check for supports in the bucket pod, sensor bridge, narrow pivot holes and horn recesses. Remove supports fully. Use only the printed skid for the first build.
- The STEP assembly shows simplified hardware. Collision checks cover the printed parts at five poses and selected drive and battery envelopes. Check the full sweep by hand with horns disconnected. Include heads, nuts, wires, a 25 mm ball and a 35 mm ball.

## Check the real parts

| Part | Nominal fit | First check |
|---|---|---|
| TT gearmotors | 70 × 18.8 × 22.5 mm with 17.5 mm hole spacing | Check mounting slots 19.7 mm behind each axle. Test both 65 × 26 mm wheels for rubbing. |
| Covered AA holder | 69 × 65 × 20 mm clearance model | Measure the actual holder with the lid and switch. The case must clear the TT shaft stubs and the fasteners. |
| USB power bank | [UE5035C](https://files.bbystatic.com/achS7V1WMlJLa0Hod4VPqA%3D%3D/93dbcd59-72f5-434d-89f8-f6297c24a930) · 105 × 69 × 15.15 mm | Narrow fit. Test a paper template between the two rear pillars and motor ends before printing. |
| Pi 3 B/B+ | 58 × 49 mm hole pattern | USB and Ethernet face left. Keep the microSD end accessible. |
| PCA9685 and DRV8833 | 55.88 × 19.05 mm holes and 26 × 28 mm driver space | Check your board. Use insulated spacers and ties for a variant. |
| MG90S | 23.3 × 12.7 mm opening, 27.5 mm mounting pitch | Match a single-arm horn to the 2 mm pocket. Keep the spline screw accessible. |
| VL53L0X and camera | 10–22 mm mounting range, 52 × 26 mm camera shelf | Aim the beam over the raised load and keep the USB board insulated. |

## Trace the motion before using power

The lower link runs 36 mm from the powered pivot A to bucket pivot C. The 45.3 mm upper link runs from B to D. C and D are 18 mm apart. Trace the linkage in the STEP file. Each arm turns around A while the upper links change the pitch of the bucket.

| State | Link / flap angle relative to CAD zero | Lip above floor | Check |
|---|---|---|---|
| Approach | −42° / +55° | 1.5 mm | Open mouth, no dragging |
| Capture | −42° / −42° | 1.5 mm | Keep the ball inside without crushing it |
| Carry | −15° / −42° | 15.7 mm | Test the range sensor. The modeled clearance is only about 3.4 mm. |
| Release | +46° / +55° | 32.7 mm | At rest, tip nose down about 27° into a flush-entry tray. Open the keeper and check that the ball leaves. |

These are **link angles**, not servo commands. The servo zero changes with the horn spline. Calibrate with small increments from center. A tall scoop may block the range sensor during release. Keep both wheels stopped until the arm is clear. If the tilted range sensor sees the floor in place of the wall, shim it toward level and repeat the checks.

For a first torque estimate, weigh the bucket, keeper, keeper servo, links and hardware, then add a 5 g paper ball. A 60 g moving assembly with its center 6 cm from the pivot produces 0.36 kg·cm before friction and linkage effects. Recalculate at the least favorable angle and compare with your own servo data. A stall figure is not a continuous working rating. Lift the empty bucket first and stop immediately for chatter, heat or binding.

## Gather the hardware

### By Assembly Location
| Assembly Joint | Fastener Spec | Qty | Notes |
|---|---|---:|---|
| 2× TT Motors → `chassis_base` | M3 × 30 mm bolt + M3 hex nut + M3 washer | 4 | Through gearbox & inner bulkhead |
| `skid_caster` (or 16 mm ball caster) → `chassis_base` | M3 × 10 mm bolt + M3 hex nut | 2 | Slotted 25–33 mm Y spacing |
| `scoop_mount` → `chassis_base` | M3 × 10 mm bolt + M3 hex nut | 4 | Rear `(51.5, ±20)`, front `(65, -2/+18)` |
| 4× `deck_pillar` (`chassis_base` ↔ `electronics_deck`) | M3 × 50 mm bolt + M3 hex nut + M3 washer | 4 | `3.0 + 39.0 + 3.0 = 45.0 mm` stack |
| `sensor_mast` → `electronics_deck` | M3 × 12 mm bolt + M3 hex nut | 4 | `4.5 + 3.0 = 7.5 mm` stack |
| 4-bar Pivot `A` (left passive coaxial) | M3 × 20 mm bolt + M3 nyloc nut + 2× M3 washers | 1 | Leave snug-free for smooth rotation |
| 4-bar Pivots `B` (left & right upper) | M3 × 14 mm bolt + M3 nyloc nut + 2× M3 washers | 2 | Leave snug-free |
| 4-bar Pivots `C` (left & right lower scoop) | M3 × 22 mm (or 25 mm) bolt + M3 nyloc nut + 2× M3 washers | 2 | Leave snug-free |
| 4-bar Pivots `D` (left & right upper scoop) | M3 × 14 mm bolt + M3 nyloc nut + 2× M3 washers | 2 | Leave snug-free |
| Retaining flap right passive pivot | M3 × 10 mm bolt + M3 nyloc nut + 1× M3 washer | 1 | Leave snug-free |
| Lift MG90S → `scoop_mount` | M2 × 10 mm bolt + M2 nut | 2 | Through 3.5 mm wall + 2.5 mm flange |
| Flap MG90S → `scoop_bucket` | M2 × 14 mm bolt + M2 nut | 2 | Through 8.0 mm pod + 2.5 mm flange |
| 2× MG90S nylon horns → `lift_arm_right` & `retaining_flap` | M2 × 8 mm screw + M2 nut *(or included Ø1.5 mm horn screws)* | 4 | Plus 2× included MG90S center spline screws |
| Raspberry Pi 3 → `electronics_deck` | M2.5 × 12 mm bolt + M2.5 nut | 4 | Through 5 mm standoffs |
| PCA9685 → `electronics_deck` | M2.5 × 12 mm bolt + M2.5 nut | 4 | Through 4 mm standoffs |
| DRV8833 → `electronics_deck` | M2.5 × 8 mm bolt + M2.5 nut *(or zip tie)* | 2 | Fits universal M2.5 bay slots |
| VL53L0X → `sensor_mast` | M2.5 × 10 mm bolt + M2.5 nut | 2 | Fits 10–22 mm horizontal hole spacing |
| Optional tripod USB webcam → `sensor_mast` | `1/4"-20 × 1/2"` tripod screw *(optional if clip-on)* | 0–1 | Standard clip-on webcams need 0 screws |
| Battery retention & wire management | `8–10 mm × 250 mm` thin straps (`×2`) + `200 mm` ties (`×12`) | 14 | 4×AA pack, USB power bank, motor/servo leads |

### Consolidated Fastener Shopping List (Totals)
- **M3 Hardware**: `7×` M3×10 mm, `4×` M3×12 mm, `4×` M3×14 mm (or M3×16 mm), `1×` M3×20 mm, `2×` M3×22/25 mm, `4×` M3×30 mm, `4×` M3×50 mm; **`18×` standard M3 hex nuts**, **`8×` M3 nyloc (lock) nuts**, **`23×` M3 flat washers**.
- **M2.5 Hardware**: `2×` M2.5×8 mm, `2×` M2.5×10 mm, `8×` M2.5×12 mm; **`12×` M2.5 hex nuts**.
- **M2 Hardware**: `4×` M2×8 mm, `2×` M2×10 mm, `2×` M2×14 mm; **`8×` M2 hex nuts** (plus the 2× center spline screws included with the MG90S servos).

---

## Build in this order

1. **Dry-Fit & Ream Pivot Bores**: Pass an M3 bolt through the pivot holes on `lift_arm_right`, `lift_arm_left`, `upper_link` (×2), `scoop_mount`, `scoop_bucket`, and `retaining_flap`. Every hinge bore (`Ø3.35 mm`) should spin freely on an M3 shank with zero binding; chase lightly with a `3.3–3.4 mm` drill bit if elephant's foot tightens the first layer.
2. **Lower Drivetrain (`chassis_base.stl`)**:
   - Bolt `skid_caster.stl` (or a 16 mm ball caster) to the rear underside with `2× M3×10 mm`.
   - Seat both yellow TT motors against the outer faces of the inner bulkheads (wire tabs facing `-X`, shafts aligned with the Ø10 mm holes) and bolt with `4× M3×30 mm` + washers + nuts inside.
   - Press both Ø65 mm wheels onto the outer TT shafts and verify `≥ 4 mm` clearance to the chassis.
3. **Install Batteries on Lower Deck**:
   - Secure the AA case first in the center bay with two thin ties through the floor slots. Its rear edge fits under the bank. Place the USB bank crosswise on the two raised saddles, ports facing out. Thread two thin 8–10 mm wide bands through the saddle openings. Check that straps and fasteners never press into the bank. Keep 1 mm of clearance over the AA case. Use low-profile screw heads underneath the electronics deck and check clearance before tightening.
4. **Pre-Center Both MG90S Servos Before Mounting Horns!** *(Critical)*:
   - With teacher supervision use a servo tester to center each unloaded servo at about 1500 µs. Disconnect actuator power before fitting horns. Follow the wiring guide for separate Pi and actuator supplies.
   - **Lift MG90S**: Mount into the right wall of `scoop_mount.stl` from the inside (cable pointing `-X` into the chassis, spline pointing outward `-Y`) using `2× M2×10 mm` + nuts.
   - Seat a single-arm nylon MG90S horn into the recessed pocket on `lift_arm_right.stl` and lock it with `2× M2×8 mm` screws (or included horn screws).
   - Bolt `scoop_mount.stl` onto the front of `chassis_base.stl` (`4× M3×10 mm`).
   - **Flap MG90S**: Mount into the left pod of `scoop_bucket.stl` from the outside (cable pointing `-x_s` back toward the rover, spline pointing inward `-Y`) with `2× M2×14 mm` + nuts.
   - Seat the second single-arm nylon horn into the pocket on `retaining_flap.stl` and lock it with `2× M2×8 mm` screws.
5. **Assemble Retaining Flap & 4-Bar Scoop Linkage**:
   - Slide `retaining_flap.stl` into `scoop_bucket.stl`: engage the right arm onto the right wall passive pivot (`1× M3×10 mm` + washer + nyloc nut), and press the left arm horn onto the Flap MG90S spline at **neutral (`ψ ≈ 0°`, crossbar straight forward)**, then install the MG90S center spline screw through the `Ø5.6 mm` access bore.
   - Connect `upper_link.stl` (×2) to `scoop_mount` pivots `B` (`2× M3×14 mm` + washers + nyloc nuts) and to `scoop_bucket` pivots `D` (`2× M3×14 mm` + washers + nyloc nuts).
   - Connect `lift_arm_left.stl` to `scoop_mount` left pivot `A` (`1× M3×20 mm`) and `scoop_bucket` left pivot `C` (`1× M3×22/25 mm`).
   - Connect `lift_arm_right.stl` to `scoop_bucket` right pivot `C` (`1× M3×22/25 mm`), hold the lower arms horizontal (`θ₁ ≈ 0°`, or mid-stroke `θ₁ = +2°`), press the horn onto the Lift MG90S spline, and tighten the MG90S center spline screw through the `Ø5.6 mm` access bore.
   - Route the Flap MG90S lead back along the left `upper_link` with 2 loose zip ties (leave a small service loop at pivots `D` and `B` so the wire flexes freely through the full `-42°` to `+46°` stroke!).
6. **Upper Electronics Deck & Sensor Mast**:
   - Mount **Raspberry Pi 3** (`4× M2.5×12 mm`), **PCA9685** (`4× M2.5×12 mm`), and **DRV8833** (`2× M2.5×8 mm`) onto `electronics_deck.stl`.
   - Mount **VL53L0X** onto the front angled faceplate of `sensor_mast.stl` (`2× M2.5×10 mm`, optical chip centered in the `8×5.5 mm` window).
   - Bolt `sensor_mast.stl` onto `electronics_deck.stl` (`4× M3×12 mm`).
   - Join `electronics_deck.stl` to `chassis_base.stl` through the 4× `deck_pillar.stl` columns using `4× M3×50 mm` bolts + washers + nuts.
   - Route power, motor, servo, and I2C wires cleanly through the deck pass-through slots; fix the GC0307 camera on a small insulated wedge aimed down at the floor with two ties on the top shelf of `sensor_mast.stl` and route its USB cord through the rear cable slot into a Pi 3 USB-A port.
7. **Software Servo End-Stop Calibration**:
   - Slowly step the Lift MG90S from midpoint (`0°`) down to **Pickup** (`~-42°`, stop when beveled lip is `1–2 mm` above floor without pressing hard into the floor!) and up to **Low Floor Tray Dump** (`~+46°`, scoop pitched `-27°` nose-down).
   - Step the Flap MG90S between **Closed** (`~-42°`, fingers clear a 35 mm ball and trap a 25 mm ball) and **Open** (`~+55°`, crossbar lifted clear for ball entry/exit).

---

## Regenerate the CAD

To rebuild all 11 STLs, the full STEP assembly (`gustavo_assembly.step`), and the automated verification report (`validation.json`):

```bash
uv run --no-project --python 3.12 --with cadquery --with trimesh python build_gustavo.py
```

### Files in This Directory
- `build_gustavo.py` — Parametric CadQuery CAD source, kinematic solver, mesh exporter, and automated verification suite.
- `stl/*.stl` — 11 individual print-ready, watertight STLs.
- `gustavo_assembly.step` — Full assembled 3D STEP model (Carry pose) including simplified hardware envelopes (`REF_*`).
- `validation.json` — Machine-readable summary of bounding boxes, volumes, PLA mass, print time estimates, kinematics, and collision checks.
- `README.md` — This engineering, BOM interface, and assembly manual.
