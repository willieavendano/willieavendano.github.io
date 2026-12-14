"""Every pin, channel and tunable number lives here.

Wiring facts are constants. Numbers you tune are fields of Settings, so a
test (or you) can make a copy with one value changed:

    from dataclasses import replace
    fast = replace(Settings(), cycle_timeout_s=30)
"""

from dataclasses import dataclass

# ---- Wiring (BCM pin numbers, not board pin numbers) -----------------------

# DRV8833 dual H-bridge. IN1/IN2 drive motor A, IN3/IN4 drive motor B.
# We call motor A the LEFT wheel and motor B the RIGHT wheel.
LEFT_IN1 = 17
LEFT_IN2 = 27
RIGHT_IN3 = 22
RIGHT_IN4 = 23

# Kill-switch sense loop: BCM 24 -> switch -> GND, using the Pi's pull-up.
# Switch CLOSED (pin reads LOW) means RUN. Open switch, or a broken wire,
# reads HIGH and means STOP. A broken wire therefore stops the robot.
KILL_PIN = 24

# I2C devices (bus 1: SDA = BCM 2, SCL = BCM 3)
VL53L0X_ADDRESS = 0x29   # front distance sensor
PCA9685_ADDRESS = 0x40   # servo driver

# PCA9685 servo outputs
SERVO_FREQUENCY_HZ = 50
SCOOP_CHANNEL = 0        # MG90S that lifts the scoop
KEEPER_CHANNEL = 1       # MG90S that closes the keeper flap over the paper
SERVO_MIN_PULSE_US = 500
SERVO_MAX_PULSE_US = 2400

# The five named servo poses. Their angles come from calibration.
POSES = {
    "scoop_down": SCOOP_CHANNEL,     # scoop lip on the floor, ready to collect
    "scoop_carry": SCOOP_CHANNEL,    # scoop raised for driving
    "scoop_drop": SCOOP_CHANNEL,     # scoop tipped so the paper leaves it
    "keeper_open": KEEPER_CHANNEL,   # flap out of the way
    "keeper_closed": KEEPER_CHANNEL  # flap holding the paper in the scoop
}

# The VL53L0X reports about 8190 mm when it sees nothing in range.
RANGE_NOTHING_MM = 8190


@dataclass(frozen=True)
class Settings:
    # ---- Camera ----
    camera_index: int = 0
    frame_w: int = 160            # we shrink every frame to this size
    frame_h: int = 120
    camera_half_fov_deg: float = 31.0   # half of the camera's horizontal view

    # ---- Vision ----
    min_paper_area_px: int = 20   # smaller blobs are treated as noise
    min_dock_area_px: int = 60
    train_box_frac: float = 0.20  # size of the centre sampling box
    align_tol: float = 0.20       # |x_err| at or under this counts as "centred"
    capture_bottom_frac: float = 0.70   # paper this low in the frame = at the scoop

    # ---- Held-out scoring: the colours must pass this before a real run ----
    min_heldout_scenes: int = 10
    min_positive_scenes: int = 5  # per colour
    min_negative_scenes: int = 3  # per colour
    min_recall: float = 0.90
    max_false_alarms: int = 0
    min_zone_accuracy: float = 0.90
    max_color_age_h: float = 8.0  # re-score after this long (the light changes)

    # ---- Motion: the robot moves in short pulses and stops to look ----
    slice_s: float = 0.05         # safety checks happen this often in a pulse
    creep_pulse_s: float = 0.20
    search_pulse_s: float = 0.12
    min_turn_pulse_s: float = 0.03
    turn_gain: float = 0.8        # turn a little less than computed, then re-look
    capture_push_s: float = 0.60  # final creep to slide the paper into the scoop
    max_pulse_s: float = 1.0      # no single wheel pulse is ever longer
    max_reverse_s: float = 0.60   # no rear sensor, so reversing stays short

    # ---- Servo motion (wheels are always stopped first) ----
    settle_s: float = 0.25        # wait for the robot to stop rocking
    servo_step_deg: float = 3.0
    servo_step_s: float = 0.03

    # ---- Safety limits ----
    obstacle_stop_mm: float = 120.0   # never drive forward closer than this
    max_frame_age_s: float = 0.5      # never act on a picture older than this
    frozen_frames: int = 3            # identical frames in a row = dead camera
    camera_retries: int = 3
    watchdog_s: float = 0.30          # motors cut if not refreshed this often
    cycle_timeout_s: float = 120.0    # whole-cycle clock limit
    search_budget_turns: float = 1.25  # search spins at most this many turns
    approach_budget_s: float = 15.0   # wheel-on seconds allowed per approach
    lost_frames: int = 3              # misses in a row before searching again
