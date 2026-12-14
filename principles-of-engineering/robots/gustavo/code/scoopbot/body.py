"""The safety layer. Nothing else in the lab talks to motors or servos.

The rules this file enforces, in the order you should be able to recite them:

  1. Nothing moves until the robot is ARMED, and arming needs a passing
     preflight plus a person who says so.
  2. Any fault LATCHES: motors go off and stay off until the program is
     restarted. (Kill switch, dead or frozen camera, range-sensor error,
     stale picture, watchdog.)
  3. Wheels move only in short pulses. Every 50 ms of a pulse the kill switch
     is read, and for forward motion the distance sensor is read too.
  4. A pulse must be based on a fresh picture. An old picture is refused.
  5. Servos move only while the wheels are stopped, and wheel commands are
     refused while a servo is moving.
  6. If the program stops refreshing the motors, a watchdog cuts them.

The same Body runs on the real robot and in the simulator. Only the five
hardware objects behind it differ.
"""

from dataclasses import dataclass

import numpy as np

from . import calibration
from .config import POSES


@dataclass
class Hardware:
    """The five devices plus a clock. Real and simulated versions both offer:

    clock.now() -> seconds          clock.sleep(seconds)
    camera.read() -> BGR image or None
    motors.set(left, right)         each -1..+1;  motors.stop()
    servos.set_angle(channel, degrees)
    rangefinder.read_mm() -> millimetres (raises on a sensor error)
    kill.is_safe() -> True while the kill switch says RUN
    """
    clock: object
    camera: object
    motors: object
    servos: object
    rangefinder: object
    kill: object


@dataclass(frozen=True)
class Frame:
    image: np.ndarray
    t: float          # clock time when the picture was read


class SafetyFault(Exception):
    """A latched fault. The robot has already been stopped."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


class NotReady(Exception):
    """Motion was requested before arming or calibration allowed it."""


class WatchedMotors:
    """Wraps the motor driver with a watchdog and an off-latch.

    set() must be called again within timeout_s or poll() stops the motors.
    After latch_off() every later set() is ignored.
    """

    def __init__(self, motors, clock, timeout_s):
        self._motors, self._clock, self._timeout = motors, clock, timeout_s
        self._on = False
        self._last_set = 0.0
        self.latched = False

    def set(self, left, right):
        if self.latched:
            self._motors.stop()
            return
        self._motors.set(left, right)
        self._on = bool(left or right)
        self._last_set = self._clock.now()

    def stop(self):
        self._motors.stop()
        self._on = False

    def latch_off(self):
        self.latched = True
        self.stop()

    def poll(self):
        """Returns True if the watchdog just had to stop the motors."""
        if self._on and self._clock.now() - self._last_set > self._timeout:
            self.stop()
            return True
        return False

    @property
    def stopped(self):
        return not self._on


class Body:
    def __init__(self, hw, settings, cal=None, log=print):
        self.hw, self.settings, self.cal, self.log = hw, settings, cal, log
        self.clock = hw.clock
        self.motors = WatchedMotors(hw.motors, hw.clock, settings.watchdog_s)
        self.armed = False
        self.fault = None
        self.wheel_on_s = 0.0        # total seconds the wheels have been driven
        self.servo_angle = {}        # channel -> last commanded angle
        self._servo_moving = False
        self._last_image = None
        self._same_images = 0

    # ---- Arming --------------------------------------------------------

    def preflight(self, need_cal=True):
        """Checks that need no motion. Returns a list of problems (empty = go)."""
        problems = []
        if self.fault:
            problems.append(f"a fault is latched ({self.fault}); restart the program")
        if not self._kill_safe():
            problems.append("kill switch is in STOP (or its wire is broken)")
        if need_cal:
            problems += calibration.robot_cal_problems(self.cal, self.settings)
        try:
            if self.hw.camera.read() is None:
                problems.append("camera gave no picture")
        except Exception as error:
            problems.append(f"camera error: {error}")
        try:
            if not self._valid_range(self.hw.rangefinder.read_mm()):
                problems.append("distance sensor gave a bad reading")
        except Exception as error:
            problems.append(f"distance sensor error: {error}")
        return problems

    def arm(self, confirm, need_cal=True):
        """Arm for motion. confirm() is a person saying yes; it must return True."""
        problems = self.preflight(need_cal)
        if problems:
            raise NotReady("cannot arm: " + "; ".join(problems))
        if confirm() is not True:
            raise NotReady("not armed: the operator did not confirm")
        self.armed = True

    def disarm(self):
        self.motors.stop()
        self.armed = False

    # ---- Faults --------------------------------------------------------

    def trip(self, reason):
        """Latch a fault. Safe to call from the guard thread."""
        self.motors.latch_off()
        self.armed = False
        if self.fault is None:
            self.fault = reason
            self.log(f"FAULT {reason}: motors latched off")

    def _fail(self, reason):
        self.trip(reason)
        raise SafetyFault(self.fault)

    def check(self):
        """Raise if a fault is latched or the kill switch says STOP."""
        if self.fault is None and self.armed and not self._kill_safe():
            self.trip("KILL")
        if self.fault:
            raise SafetyFault(self.fault)

    def guard_poll(self):
        """Called 20 times a second by a background thread on the real robot,
        so the kill switch and watchdog still work if the main loop hangs."""
        if self.armed and not self._kill_safe():
            self.trip("KILL")
        if self.motors.poll():
            self.trip("WATCHDOG")

    def _kill_safe(self):
        try:
            return self.hw.kill.is_safe() is True
        except Exception:
            return False

    def _require_armed(self):
        self.check()
        if not self.armed:
            raise NotReady("not armed")

    # ---- Sensing -------------------------------------------------------

    def look(self):
        """Stop, then take a fresh picture."""
        self.check()
        self.motors.stop()
        image = None
        for _ in range(self.settings.camera_retries):
            try:
                image = self.hw.camera.read()
            except Exception:
                image = None
            if image is not None:
                break
        if image is None:
            self._fail("CAMERA_FAULT")
        # A real sensor always has a little noise, so identical frames in a
        # row mean the camera is replaying an old picture.
        if self._last_image is not None and np.array_equal(image, self._last_image):
            self._same_images += 1
        else:
            self._same_images = 0
        self._last_image = image
        if self._same_images >= self.settings.frozen_frames:
            self._fail("CAMERA_FROZEN")
        return Frame(image, self.clock.now())

    @staticmethod
    def _valid_range(mm):
        return mm is not None and np.isfinite(mm) and mm > 0

    def range_mm(self):
        """Distance to whatever is in front, in millimetres."""
        try:
            mm = self.hw.rangefinder.read_mm()
        except Exception:
            mm = None
        if not self._valid_range(mm):
            self._fail("RANGE_FAULT")
        return float(mm)

    # ---- Wheels --------------------------------------------------------

    def drive_pulse(self, left, right, seconds, frame_t=None,
                    stop_below_mm=None, need_cal=True):
        """Drive the wheels for a short time, then stop.

        left, right    -1..+1 for each wheel (+ is forward)
        frame_t        time of the picture this move is based on
        stop_below_mm  stop early when the distance sensor reads this or less
                       (never lower than the obstacle limit)
        Returns "ok", or "blocked" if the distance sensor ended the pulse.
        """
        s = self.settings
        self._require_armed()
        if need_cal and calibration.robot_cal_problems(self.cal, s):
            raise NotReady("robot calibration is missing or incomplete")
        if self._servo_moving:
            self._fail("WHEELS_DURING_SERVO")
        if frame_t is not None and self.clock.now() - frame_t > s.max_frame_age_s:
            self._fail("STALE_FRAME")

        seconds = min(seconds, s.max_pulse_s)
        forward = left + right > 0
        if left + right < 0:
            seconds = min(seconds, s.max_reverse_s)
        limit = max(stop_below_mm or 0.0, s.obstacle_stop_mm)
        wire_left, wire_right = self._to_wires(left, right)

        result = "ok"
        start = self.clock.now()
        try:
            while self.clock.now() - start < seconds:
                self.check()
                if forward and self.range_mm() <= limit:
                    result = "blocked"
                    break
                self.motors.set(wire_left, wire_right)
                remaining = seconds - (self.clock.now() - start)
                self.clock.sleep(max(0.001, min(s.slice_s, remaining)))
        finally:
            self.motors.stop()
            self.wheel_on_s += self.clock.now() - start
        self.check()
        return result

    def _to_wires(self, left, right):
        """Apply the wiring fixes found in calibration."""
        m = (self.cal or {}).get("motors", {})
        if m.get("left_invert"):
            left = -left
        if m.get("right_invert"):
            right = -right
        if m.get("swap_sides"):
            left, right = right, left
        return left, right

    def creep(self, seconds, frame_t, stop_below_mm=None):
        pwm = self.cal["motors"]["creep_pwm"]
        return self.drive_pulse(pwm, pwm, seconds, frame_t, stop_below_mm)

    def reverse(self, seconds):
        pwm = self.cal["motors"]["creep_pwm"]
        return self.drive_pulse(-pwm, -pwm, seconds)

    def turn(self, direction, seconds, frame_t):
        """Spin in place. direction +1 turns right, -1 turns left."""
        pwm = self.cal["motors"]["turn_pwm"] * (1 if direction > 0 else -1)
        return self.drive_pulse(pwm, -pwm, seconds, frame_t)

    def turn_toward(self, x_err, frame_t):
        """One small turn that should bring a target at x_err near the centre."""
        s = self.settings
        degrees = abs(x_err) * s.camera_half_fov_deg
        seconds = degrees / 360.0 * self.cal["motors"]["seconds_per_full_turn"] * s.turn_gain
        seconds = float(np.clip(seconds, s.min_turn_pulse_s, s.search_pulse_s))
        return self.turn(1 if x_err > 0 else -1, seconds, frame_t)

    # ---- Servos --------------------------------------------------------

    def move_servo(self, channel, target):
        """Stop the wheels, wait, then walk the servo to the target angle."""
        s = self.settings
        self._require_armed()
        self.motors.stop()
        self._servo_moving = True
        try:
            self.clock.sleep(s.settle_s)
            target = float(np.clip(target, 0.0, 180.0))
            angle = self.servo_angle.get(channel)
            if angle is None:
                # First command after power-up: the servo's position is
                # unknown, so this one move is a jump. Keep hands clear.
                angle = target
            while True:
                self.check()
                step = float(np.clip(target - angle, -s.servo_step_deg, s.servo_step_deg))
                angle += step
                self.hw.servos.set_angle(channel, angle)
                self.servo_angle[channel] = angle
                self.clock.sleep(s.servo_step_s)
                if abs(target - angle) < 1e-6:
                    break
        finally:
            self._servo_moving = False

    def pose(self, name):
        """Move to one of the five named, calibrated poses."""
        self.move_servo(POSES[name], self.cal["servo"][name])
