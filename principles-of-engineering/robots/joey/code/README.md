# Joey's brick-sorting arm: Pi 3 Python lab

This code runs a Raspberry Pi 3 arm that sorts LEGO 2x2, 2x4, and 2x6 bricks.

- A **VL53L0X** distance sensor measures how far each brick reaches toward it.
- A **PCA9685** board drives four servos at 50 Hz:

| Channel | Joint    | Servo  |
|---------|----------|--------|
| 0       | base yaw | MG996R |
| 1       | shoulder | MG996R |
| 2       | elbow    | MG996R |
| 3       | parallel jaw | MG90S |

You teach the arm its poses by hand, then it plays them back.

Everything runs offline in a simulator first. The tests need only Python 3.9 or newer, no extra packages, and no hardware.

## Quick start (any computer, no hardware)

```bash
cd joey/code  # from the folder where you extracted the kit
python3 -m joey sim                      # the whole pipeline, offline; saves nothing
python3 -m unittest discover -s tests    # core tests plus optional vision tests
python3 -m joey --help                   # every command
```

Without `--hardware`, every command uses the simulator. It sends no I2C traffic and no servo pulses, and nothing moves. Simulated runs save their files under `data/sim/`, so they never mix with your real data in `data/`.

## Safety rules (read before wiring)

1. **The motors get their own power, on a switch you can reach.**
   - Use the enclosed regulated 5 V / 10 A supply (three MG996Rs can each pull about 2.5 A when stalled).
   - Use a teacher-checked fused servo distribution harness with a physical DC cutoff. Feed servo red and ground wires from that block. Only the signal leads go to PCA channels. Leave PCA V+ disconnected with this split harness.
   - Put a 470–1000 µF capacitor across the switched 5 V rail and GND at the distribution block, observing polarity.
   - The Pi has its own USB power supply.
   - Join the grounds (the Pi, the PCA9685, and the motor supply share one GND).
   - Never power servos from the Pi's 5 V pin.
2. **Turning the Pi on moves nothing.**
   - Keep actuator power off while the Pi boots. A warm restart can leave the PCA9685 powered with old outputs. Wait for the control program to clear all channels before enabling actuator power.
   - No program, including the optional boot service, sends a servo pulse at start-up.
3. **Nothing has a default pose.**
   - A limp joint only starts when you type `enable JOINT US` with a pulse you choose, or when playback starts after you type `MOVE`.
   - That first command may make the joint jump, so keep your hands clear.
4. **Every joint has explicit limits.** They are set in [`joey/config.py`](joey/config.py), the `JOINTS` table.
   - A command outside a joint's limits is refused, not quietly clipped.
   - Jogging stops at a limit and says `AT LIMIT`.
   - The code never goes outside 600–2400 µs at all.
   - The limits start narrow (1200–1800 µs).
   - To widen a limit, first check that the joint still moves freely at the current limit, with no buzzing, binding, or collision. Then widen it by no more than 25 µs and test again.
5. **One brick at a time.**
   - The arm moves only after the sensor gives a confident label.
   - `empty` and `reject` both mean **do not move**.
   - After the grab, the station must read empty, or the arm safely stops.
6. **To stop safely:**
   - Press **Ctrl+C**, or type **`s`** at any prompt. Stopping the service also works (systemd sends SIGTERM).
   - Every servo signal turns off, the servos go limp, and **the arm sags**. So teach a `home` pose that rests low.
   - Then **switch OFF the motor supply**.
   - If a program crashes, cut actuator power immediately. With it off, run `python3 -m joey stop --hardware` to turn off all 16 outputs.

For the January 12 practice log, run `python3 -m joey calibrate` and then `python3 -m joey score` without hardware flags. Inspect `data/sim/holdout.csv`. Add three gap readings to your notes and predict what should happen between bands.

## Pi setup

```bash
sudo raspi-config                 # Interface Options -> I2C -> Enable, then reboot
sudo apt install -y python3-venv i2c-tools
i2cdetect -y 1                    # expect 29 (VL53L0X) and 40 (PCA9685)
cd ~/joey/code                    # wherever this folder lives on the Pi
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-pi.txt
python3 -m joey check --hardware  # prints settings; moves nothing
```

## The sensing station

- Mount the VL53L0X so it looks straight at a backstop, **105 mm** from the lens to the backstop's face (`SENSOR_TO_STOP_MM`).
- Push each brick flat against the backstop with its **long side pointing at the sensor**. The sensor then reads 105 mm minus the brick's length:

| Brick | Length | Ideal reading |
|-------|--------|---------------|
| empty | — | 105.0 mm |
| 2x2 | 15.8 mm | 89.2 mm |
| 2x4 | 31.8 mm | 73.2 mm |
| 2x6 | 47.8 mm | 57.2 mm |

Real sensors read a few mm off. That is why you calibrate.

### How calibration works (`joey/calibration.py`)

- **Median groups.** One reading is 9 raw readings, and the code keeps the median, so a stray reading or two cannot fool it.
  - Readings outside 20–300 mm are thrown away.
  - A group counts as *unstable* if it has fewer than 7 valid readings, or if they jump around (median absolute deviation over 2 mm). Unstable groups are retried until the 10 s limit.
- **Labelled placements.**
  - You place each label (`empty`, `2x2`, `2x4`, `2x6`) 10 times, in a shuffled order, re-seating the brick every time.
  - Each label's **centre** is the median of its 10 group medians. Its **spread** is how far the furthest placement landed from the centre.
- **Accept bands with reject gaps.**
  - Each label accepts readings within centre ± (spread + 2 mm).
  - Neighbouring bands must leave a **gap of at least 3 mm**. A reading in a gap, or past either end, is a **reject**: the arm does not move, and you re-seat the brick.
  - If two labels are too close to leave a gap, or the labels come out in the wrong physical order, calibration **fails on purpose** and tells you why.

```bash
python3 -m joey calibrate --hardware      # follow the prompts; about 40 placements
python3 -m joey calibrate --from-csv data/calibration_raw.csv   # refit without re-placing
```

### Hold-out test for the sensor alone

The test uses fresh placements made **after** calibration, never the calibration data:

- 30 trials, 10 of each brick, in a shuffled order;
- **at least 27 of 30 correct**;
- each decision must come **within 10 s** of you pressing Enter, or that trial counts as wrong.

A reject is safe but does not count as correct. The report lists wrong labels separately, because those would put a brick in the wrong bin.

```bash
python3 -m joey score --hardware          # exit code 0 = PASS, 2 = not yet
```

## Teach, then play back

```bash
python3 -m joey teach --hardware
```

1. Switch the motor supply **OFF**. Support the links and align to the marked neutral positions without forcing the gears.
2. Start teach with actuator power **OFF**. Confirm the prompt with `YES`. At the teach prompt the outputs are clear. With the area clear, the teacher may switch actuator power on.
3. Type `enable base 1500` (then the shoulder, elbow, and jaw), choosing pulses near where each joint already sits.
4. Jog the joints:
   - `base +` or `base -` moves 10 µs;
   - `base ++` or `base --` moves 50 µs;
   - `base = 1600` steps safely to that pulse.
5. Type `show` to read every joint's pulse and limits.
6. Save these poses. Arm poses hold the base, shoulder, and elbow; jaw poses hold only the jaw.

| Pose | Save it with |
|------|--------------|
| `home` (rests low) | `save home base shoulder elbow` |
| `station_above` | `save station_above base shoulder elbow` |
| `station` | `save station base shoulder elbow` |
| `bin_2x2`, `bin_2x4`, `bin_2x6` | `save bin_2x2 base shoulder elbow` and so on |
| `jaw_open`, `jaw_closed` | `save jaw_open jaw`, `save jaw_closed jaw` |

7. Check your poses with `goto NAME`. Then type `quit`, which saves `data/poses.json` and releases the servos.

```bash
python3 -m joey check --hardware   # lists any pose still to teach
python3 -m joey play --hardware    # type YES, then MOVE; one brick per Enter
```

Start play with actuator power OFF. Confirm that the arm is already supported near home. Wait for the prompt before powering the actuators. To start, playback jumps to `home` with the jaw open. For each brick:

1. sense the brick;
2. open the jaw;
3. move to `station_above`, then `station`;
4. close the jaw;
5. lift back to `station_above` and **check the brick lifted**;
6. move to `bin_<label>`;
7. open the jaw and go `home`.

The FULL CYCLE timer runs from Enter through the return home. Record the actual bin by eye. A sensor pass by itself cannot prove the 10 s mechanical goal.

Each joint moves in small steps at its `speed_us_per_s`. The real arm only plays a pose file taught on the real arm. It refuses simulation poses, and it refuses any pose outside the current limits.

To change what the arm does, edit `routine_for()` in [`joey/playback.py`](joey/playback.py). It is a plain list of steps.

## Optional: log readings at boot (sense only)

[`systemd/joey-sense.service`](systemd/joey-sense.service) runs `python -m joey sense --hardware` at boot and adds readings to `data/sense_log.csv`.

The `sense` command never imports the servo code, and a test checks this, so the service cannot move the arm.

1. Edit `User=` and the paths in the file if yours differ.
2. Install it:

   ```bash
   sudo cp systemd/joey-sense.service /etc/systemd/system/
   sudo systemctl daemon-reload && sudo systemctl enable --now joey-sense.service
   sudo systemctl stop joey-sense.service    # before calibrate, score, or play
   ```

## Accessibility

- Every program speaks in plain lines of text: no colours, full-screen menus, or symbols that carry meaning alone. It works with a screen reader, braille display, or large-print terminal.
- Each status line starts with a word: `SENSED`, `REJECT`, `NO BRICK`, `DONE`, `REFUSED`, `STOPPED`, or `SAFE STOP`.
- Every prompt says exactly what to type, and nothing depends on timing your keypresses. The only timed part is the 10 s hold-out clock, which starts after you press Enter.

## Files

| File | What it does |
|------|--------------|
| `joey/config.py` | **Every number you might change:** geometry, thresholds, pass criteria, the joint table |
| `joey/sensors.py` | The real VL53L0X, the simulated bench, and median groups |
| `joey/calibration.py` | Fits the bands and gaps; classifies; saves and loads |
| `joey/scoring.py` | The hold-out plan, timed trials, and the 27/30 and 10 s report |
| `joey/servos.py` | The PCA9685 and simulated drivers, poses, and the limit-checked `Arm` |
| `joey/teach.py` | The typed teach session |
| `joey/playback.py` | Required poses, the routine, and `Sorter.sort_one()` |
| `joey/cli.py` | The commands: `sim`, `check`, `calibrate`, `score`, `sense`, `teach`, `play`, `stop` |
| `tests/` | Offline tests for all of the above |
| `data/` | Your calibration, raw placements, hold-out trials, poses, and logs (made on first run) |

## Optional camera lab

Open [the March–April computer vision guide](vision.md) after your sensor baseline. The camera program runs separately with actuator power off.
