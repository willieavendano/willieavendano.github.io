# Scoop robot lab

A Raspberry Pi 3 robot that finds one crumpled ball of bright paper on the
floor, scoops it up, carries it to a coloured dock and drops it in the tray.
It does this once per run, in a small arena, with a person at the kill switch.

You work through four steps. Each step has one script.

| Step | Script | Where | What moves |
|---|---|---|---|
| 1 | `step1_sim.py` | laptop or Pi | nothing (simulator) |
| 2 | `step2_colors.py` | Pi | nothing (camera only) |
| 3 | `step3_calibrate.py` | Pi, teacher present | servos; each wheel once on a stand; one timed spin |
| 4 | `step4_run_cycle.py` | Pi, teacher present | one autonomous cycle |

Steps 3 and 4 and the file `scoopbot/hardware.py` have not been run on a real
robot yet. The tests exercise the simulator, vision, calibration and stop logic. Treat step 3, with the
wheels off the ground, as the first hardware test.

## What this robot does not do

- It is not remote controlled. No script steers it, and nothing listens on the
  network. During a cycle the only human input is the kill switch.
- It does not explore a room. It works in a clear arena about 1.5 m across
  where the paper and the dock can both be seen by spinning on the spot.
- It does not know whether it picked up or delivered the paper. "DONE" means
  the sequence finished. You look in the tray and record the result.
- It has no rear sensor and no bump sensor. The front distance sensor sits
  above the paper, so it does not see low things on the floor.

## Wiring this code expects

Pin numbers are BCM numbers. They are all in `scoopbot/config.py`.

| Part | Connection |
|---|---|
| DRV8833 IN1, IN2 | BCM 17, 27: left TT motor (motor A) |
| DRV8833 IN3, IN4 | BCM 22, 23: right TT motor (motor B) |
| VL53L0X | I2C bus 1 (SDA BCM 2, SCL BCM 3), address 0x29, facing forward |
| PCA9685 | I2C bus 1, address 0x40, 50 Hz |
| MG90S scoop lift | PCA9685 channel 0 |
| MG90S keeper flap | PCA9685 channel 1 |
| USB camera | any UVC webcam, device 0 |
| Kill switch sense | BCM 24 to the switch to GND |

Assumptions about the build. Check each one against the real robot:

1. **Kill switch.** A latching switch you can reach without touching the
   robot's moving parts. One pole cuts the motor and servo battery. That is
   the real stop, and it works even if the Pi has crashed. A second pole (or a
   second switch moved together with the first) closes BCM 24 to GND when in
   RUN. The Pi reads an open loop or a broken wire as STOP.
2. **Power.** Motors and servos run from their own battery (4 AA cells is
   typical), not from the Pi's 5 V pin. All grounds are joined.
3. **Distance sensor height.** The VL53L0X is mounted above the paper ball and
   above the raised scoop, so it sees walls, legs and the dock backboard but
   not the paper or the scoop. Step 3 tests this.
4. **Camera.** It points forward and slightly down, fixed to the chassis, and
   sees the floor from just in front of the scoop outward. A paper ball about
   to enter the scoop appears in the bottom third of the picture.
5. **Scoop and keeper.** With the scoop down, creeping forward slides a paper
   ball onto it. The keeper flap closes over the ball. The scoop has a third
   pose that tips the ball out forward.
6. **Dock.** A flat backboard about 20 cm tall and 30 cm wide in one bright
   colour, with a shallow tray on the floor in front of it. The tray's lip is
   low enough for the scoop to pass over. The backboard is tall enough for the
   distance sensor to see it.
7. **Colours.** The paper, the backboard, the floor and the walls are four
   clearly different colours. The paper and backboard are vivid, the floor is
   not.
8. **Boot state.** While the Pi boots, BCM 17, 27, 22 and 23 are inputs and the
   DRV8833 holds its inputs low, so the motors stay off.

Keep the actuator supply off during boot. Start a new held-out folder for each lighting session. Rename the previous data/heldout folder to archive it. The oldest test image determines score age. Practice photos cannot arm the rover.

## Setup

On a laptop (for step 1 and the tests):

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Copy the extracted `gustavo` folder to your Pi home folder. Use a teacher-approved wireless terminal for floor tests so the rover has no trailing cables. From the Pi terminal, run `cd ~/gustavo/code`. When you start a new terminal, reactivate the environment with `source .venv/bin/activate` after changing directories.

On the Pi, also enable I2C (`sudo raspi-config`, Interface Options, I2C), then:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-pi.txt
```

Run the tests any time. They need no robot:

```
python -m pytest
```

## Step 1: the simulator

```
python step1_sim.py
```

You should see the states go by in order and a result of `DONE` with the paper
in the tray. Then break things on purpose:

```
python step1_sim.py --fault kill
python step1_sim.py --fault camera
python step1_sim.py --fault range
python step1_sim.py --fault obstacle
python step1_sim.py --fault nopaper
python step1_sim.py --save-frames sim_frames
```

For each run, write down which state the robot was in, what stopped it, and
which rule at the top of `scoopbot/body.py` did the stopping. Open the saved
frames to see what a 160 by 120 picture gives the robot to work with.

The simulator is a cartoon: no wheel slip, no motion blur, no shadows. It
checks the logic. It does not predict how well the real robot will do.

## Step 2: teach the colours

The robot does not get its colours typed in. It measures them from your
photos, then has to prove them on photos it has never seen.

Take all photos with the robot's own camera, in the arena, in the light you
will run in. If you can lock the camera's auto white balance and auto
exposure, do it first.

**2a. Training photos.** Take at least 8 of each.

```
python step2_colors.py capture paper
python step2_colors.py capture dock
python step2_colors.py capture background
```

For `paper` and `dock`, the target must fill the small centre box. Open
`data/preview.png` after a shot to check your aim. Change something between
shots: distance, angle, shade, direct light. For `background`, photograph the
arena with neither target in view, including anything colourful nearby.

**2b. Learn.**

```
python step2_colors.py learn
```

Read what it prints. If a colour matches more than 1% of the background, or
the two hue ranges overlap, choose different paper or a different backboard.
Changing the materials fixes this. Editing numbers does not.

**2c. Held-out scenes.** Take at least 10 new photos from where the robot
would sit, with the targets at ordinary distances. Include at least 5 with
the paper, 3 without it, 5 with the dock and 3 without it. Put a distractor
(a shoe, a book, a different colour of paper) in some of them. For each photo
you tell the script where each target is: left, centre, right or not there.

```
python step2_colors.py heldout
```

**2d. Score.**

```
python step2_colors.py score
```

To pass, each colour must be found in at least 90% of the scenes that contain
it, in the correct third of the picture, with zero false alarms in the scenes
that do not. The score refuses a held-out photo that is a copy of a training
photo. A pass is good for 8 hours, because the light changes.

Questions to answer in your notebook: Why must the held-out photos be new?
What happened to the score when you added a distractor close to the paper's
colour? What would a false alarm make the robot do?

To practise 2b and 2d with no robot, use the pretend photos:

```
python step2_colors.py --data data_sim --colors calibration/colors_sim.json sim-data
python step2_colors.py --data data_sim --colors calibration/colors_sim.json learn
python step2_colors.py --data data_sim --colors calibration/colors_sim.json score
```

## Step 3: calibrate the robot

A teacher is present. The robot starts on a stand with both wheels off the
ground. Keep one hand near the kill switch.

```
python step3_calibrate.py
```

The script walks you through six parts and saves nothing unless all pass:

1. **Kill switch.** You flip it to STOP and back. The Pi must read both.
2. **Servo poses.** You type `ARM`, then set five poses by typing angles:
   keeper open, keeper closed, scoop down, scoop carry, scoop drop. Start each
   servo near 90 and move in small steps. Keep the lowered lip 1–2 mm off the floor. CAD angles are relative to a horizontal link. They are not servo commands. The first move of each servo is a
   jump, so keep fingers out.
3. **Sensor view.** With the scoop raised, the distance sensor must read more
   than 40 cm to a matte target about 60–80 cm ahead. Check for a blocked beam, floor reflection or bad return if it fails.
4. **Wheels.** Each wheel runs once for 0.4 s. You say whether the correct
   wheel turned forward. The script records the fix. Nothing ahead of the
   sensor within 12 cm, or it will refuse.
5. **Turn speed.** You put the robot on the floor, type `ARM` again, and it
   spins right for one second. You measure the angle.
6. **Dock distance.** You place the robot by hand where it should drop. The
   script records the distance to the backboard and how much of the picture
   the dock fills. Nothing moves.

With power to the wheels and servos cut, set a paper ball at the entry mark. Step clear. During a supervised cycle check that one
`capture_push_s` of creeping (0.6 s, in `config.py`) is enough to slide it
fully onto the scoop. Change that number if not.

## Step 4: one supervised cycle

```
python step4_run_cycle.py --check
```

This checks the files and the sensors and moves nothing. When it passes:

```
python step4_run_cycle.py
```

You answer a six-line checklist, type `ARM`, and the robot runs one cycle and
the program exits. The person at the kill switch watches the robot, not the
screen, for the whole cycle.

Flip the kill switch at once if the robot heads for a person, a wall or the
edge of the arena, if it touches anything, or if it does something you cannot
explain. After a fault the program must be restarted. That is deliberate.

Run at least five cycles. For each, record the start position, the result
word, the time, and whether the paper really ended up in the tray.

## How the robot stays safe

These are the rules the code enforces. Each has a test in `tests/`.

| Rule | In the code |
|---|---|
| Nothing moves until armed. Arming needs a passing preflight, both calibration files, and a typed `ARM`. | `Body.arm`, `Body.preflight` |
| Any fault latches the motors off until the program restarts. | `Body.trip`, `WatchedMotors.latch_off` |
| The kill switch is read every 50 ms, by the main loop and by a background thread. | `Body.check`, `Body.guard_poll` |
| Wheels move in pulses of at most 1 s, then stop. | `Body.drive_pulse` |
| Forward motion stops when the distance sensor reads 12 cm or less. | `Body.drive_pulse` |
| A wheel pulse must be based on a picture under 0.5 s old. | `STALE_FRAME` |
| A camera that gives no picture, or the same picture three times, is a fault. | `Body.look` |
| A distance sensor error is a fault. | `Body.range_mm` |
| Servos move only with the wheels stopped, in 3 degree steps. | `Body.move_servo` |
| If the program stops refreshing the motors for 0.3 s, they are cut. | `WatchedMotors.poll` |
| Searching is limited to 1.25 turns, each approach to 15 s of wheel time, the whole cycle to 120 s. | `scoopbot/cycle.py` |
| Reversing has no sensor behind it, so it is limited to 0.6 s. | `Body.drive_pulse` |

Things the code cannot protect against, and why a person must be there:

- If the Pi is killed with `kill -9` or loses power mid-pulse, the motor pins
  can stay as they were. Only the battery pole of the kill switch stops that.
- The distance sensor has a narrow view. It misses things beside the robot,
  behind it, low on the floor, and some dark or shiny surfaces.
- A servo may drop when the code exits or the physical cutoff opens. Keep hands clear. The scoop may block the distance sensor while dumping, so the wheels stay stopped through release.
- The simulator knows the wall distance. On real hardware, an out-of-range code such as 8190 blocks movement. Start with a pale wall 60–90 cm ahead. Shim the sensor closer to level if the floor gives a false return. Retest all poses.

## The cycle

The robot stops, takes a picture, makes one small move, and stops again.

| State | What it does | Leaves when |
|---|---|---|
| SEARCH | spins left in small steps | paper colour seen, or the turn budget is spent |
| ALIGN | turns toward the paper | paper within 20% of centre |
| CREEP | forward 0.2 s at a time | paper is low in the picture and centred |
| CAPTURE | one last creep, stop, close keeper, raise scoop | servos finish |
| CARRY | scoop is up | at once |
| FIND_DOCK | spins left in small steps | dock colour seen, or the budget is spent |
| DOCK_APPROACH | centres the dock and creeps | sensor reads the calibrated drop distance and the dock fills the view |
| DROP | stop, tip scoop, open keeper, close keeper and return to carry without driving | servos finish |
| DONE | wheels stopped, disarmed | |

Result words: `DONE`, `PAPER_NOT_FOUND`, `DOCK_NOT_FOUND`, `OBSTACLE`,
`APPROACH_BUDGET`, `TIMEOUT`, and the faults `KILL`, `CAMERA_FAULT`,
`CAMERA_FROZEN`, `RANGE_FAULT`, `STALE_FRAME`, `WATCHDOG`.

## Files

```
scoopbot/config.py       pins, channels, every tunable number
scoopbot/vision.py       learn a colour, find it, score it
scoopbot/body.py         the safety layer
scoopbot/cycle.py        the cycle
scoopbot/sim.py          the simulator
scoopbot/hardware.py     the real Pi drivers
scoopbot/calibration.py  the two calibration files and their checks
scoopbot/calibrate.py    the guided calibration
tests/                   run with: python -m pytest
```

`data/` and `calibration/` are created as you work and are not committed:
photos can show people, and a calibration fits one robot in one light.
