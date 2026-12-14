"""The real devices on the Raspberry Pi 3.

Each class is a thin wrapper that offers the same few methods as its pretend
twin in sim.py. The Pi-only libraries are imported inside the functions, so
importing this file on a laptop is harmless.

This file has not been run on a robot by its author. Treat step 3
(calibration, wheels off the ground) as its first test.
"""

import sys
import threading
import time

import cv2

from . import config
from .body import Hardware


class RealClock:
    now = staticmethod(time.monotonic)
    sleep = staticmethod(time.sleep)


class UsbCamera:
    """A USB (UVC) webcam, shrunk to the small frame the lab uses."""

    def __init__(self, settings):
        backend = cv2.CAP_V4L2 if sys.platform.startswith("linux") else cv2.CAP_ANY
        self.cap = cv2.VideoCapture(settings.camera_index, backend)
        if not self.cap.isOpened():
            raise RuntimeError("camera did not open: check the USB cable and camera_index")
        # Most webcams cannot go below 320x240, so ask for that and shrink.
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.size = (settings.frame_w, settings.frame_h)
        for _ in range(15):               # let auto-exposure settle
            self.cap.read()

    def read(self):
        # The driver queues old frames. Throw two away so the one we keep
        # was taken after the wheels stopped.
        self.cap.grab()
        self.cap.grab()
        ok, image = self.cap.read()
        if not ok or image is None:
            return None
        return cv2.resize(image, self.size, interpolation=cv2.INTER_AREA)

    def close(self):
        self.cap.release()


class Drv8833Motors:
    """Two TT motors on a DRV8833. Both inputs of a motor low = coast."""

    def __init__(self):
        from gpiozero import Motor
        self.left = Motor(forward=config.LEFT_IN1, backward=config.LEFT_IN2, pwm=True)
        self.right = Motor(forward=config.RIGHT_IN3, backward=config.RIGHT_IN4, pwm=True)
        self.stop()

    def set(self, left, right):
        self.left.value = max(-1.0, min(1.0, left))
        self.right.value = max(-1.0, min(1.0, right))

    def stop(self):
        self.left.stop()
        self.right.stop()

    def close(self):
        self.stop()
        self.left.close()
        self.right.close()


class Pca9685Servos:
    """Two MG90S servos on a PCA9685 at 50 Hz."""

    def __init__(self):
        from adafruit_servokit import ServoKit
        self.kit = ServoKit(channels=16, address=config.PCA9685_ADDRESS,
                            frequency=config.SERVO_FREQUENCY_HZ)
        self.release()
        for channel in (config.SCOOP_CHANNEL, config.KEEPER_CHANNEL):
            self.kit.servo[channel].set_pulse_width_range(
                config.SERVO_MIN_PULSE_US, config.SERVO_MAX_PULSE_US)

    def release(self):
        for ch in (config.SCOOP_CHANNEL, config.KEEPER_CHANNEL):
            self.kit.servo[ch].angle = None

    def set_angle(self, channel, degrees):
        self.kit.servo[channel].angle = max(0.0, min(180.0, degrees))


class Vl53l0xRange:
    """Front time-of-flight distance sensor."""

    def __init__(self):
        import adafruit_vl53l0x
        import board
        import busio
        self.sensor = adafruit_vl53l0x.VL53L0X(busio.I2C(board.SCL, board.SDA),
                                               address=config.VL53L0X_ADDRESS)

    def read_mm(self):
        mm = float(self.sensor.range)
        # A missing return (e.g. 8190) cannot certify an empty path.
        if not 0 < mm <= 2000:
            raise RuntimeError("No reliable range. Check the target and shorten the arena.")
        return mm


class KillSwitch:
    """Reads the kill loop. Closed to ground = RUN. Open or broken = STOP."""

    def __init__(self):
        from gpiozero import DigitalInputDevice
        self.pin = DigitalInputDevice(config.KILL_PIN, pull_up=True)

    def is_safe(self):
        return bool(self.pin.is_active)    # active means the pin is pulled low


def open_hardware(settings, camera_only=False):
    """Open the real devices. With camera_only, the rest are left as None."""
    camera = UsbCamera(settings)
    if camera_only:
        return Hardware(RealClock(), camera, None, None, None, None)
    motors = Drv8833Motors()
    try:
        return Hardware(RealClock(), camera, motors, Pca9685Servos(),
                        Vl53l0xRange(), KillSwitch())
    except Exception:
        motors.close()
        raise


def start_guard(body, period_s=0.05):
    """Start the background thread that watches the kill switch and the
    motor watchdog. It keeps working if the main loop is stuck."""

    def loop():
        while True:
            try:
                body.guard_poll()
            except Exception:
                body.trip("GUARD_ERROR")
            time.sleep(period_s)

    thread = threading.Thread(target=loop, daemon=True, name="guard")
    thread.start()
    return thread


def close_hardware(hw):
    if hw.motors is not None:
        hw.motors.close()
    try:
        if hw.servos is not None:
            hw.servos.release()
    finally:
        hw.camera.close()
