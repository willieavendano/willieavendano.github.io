"""Servo output with guard rails.

Safety rules this file enforces:

* Creating a driver sends NO pulses. The PCA9685 starts with every output
  off, and ``PCA9685Driver`` turns every output off again when it opens.
* A joint is "released" (no pulse, servo limp) until someone deliberately
  enables it with an explicit starting pulse, or playback deliberately moves
  to a taught pose after the operator types MOVE.
* Every commanded pulse is checked against that joint's explicit limits in
  config.py. A target outside the limits raises ``LimitError``; it is never
  quietly clipped. (Jogging while teaching stops AT the limit and says so.)
* ``stop()`` turns off every channel. The servos go limp and the arm sags,
  so teach a "home" pose that rests low.
"""
from __future__ import annotations

import json
import math
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Tuple

from . import config


class LimitError(Exception):
    """A pulse outside a joint's explicit limits was requested."""


class NotEnabledError(Exception):
    """A joint was asked to move before it was enabled."""


class StopRequested(Exception):
    """The operator asked for a stop (Ctrl+C, 's', or a failed check)."""


def pulse_to_duty(pulse_us: float, frequency_hz: int = config.PWM_FREQUENCY_HZ) -> int:
    """Microseconds -> 16-bit duty cycle used by the Adafruit PCA9685 library."""
    period_us = 1_000_000 / frequency_hz
    return max(0, min(0xFFFF, round(pulse_us / period_us * 0xFFFF)))


# ---------------------------------------------------------------------------
# Drivers
# ---------------------------------------------------------------------------
class SimServoDriver:
    """Records every pulse instead of moving anything."""

    def __init__(self):
        self.log: List[Tuple[int, Optional[int]]] = []   # (channel, pulse_us or None=off)

    def set_pulse_us(self, channel: int, pulse_us: int) -> None:
        self.log.append((channel, int(pulse_us)))

    def release(self, channel: int) -> None:
        self.log.append((channel, None))

    def release_all(self) -> None:
        for j in config.JOINTS:
            self.release(j.channel)

    def close(self) -> None:
        pass


class PCA9685Driver:
    """The real 16-channel PWM board at 50 Hz."""

    def __init__(self, i2c=None, address: int = config.PCA9685_ADDRESS):
        from adafruit_pca9685 import PCA9685  # imported late on purpose

        if i2c is None:
            import board
            import busio

            i2c = busio.I2C(board.SCL, board.SDA)
        self._pca = PCA9685(i2c, address=address)
        self._pca.frequency = config.PWM_FREQUENCY_HZ
        self.release_all()   # belt and braces: nothing is driven at start

    def set_pulse_us(self, channel: int, pulse_us: int) -> None:
        self._pca.channels[channel].duty_cycle = pulse_to_duty(pulse_us)

    def release(self, channel: int) -> None:
        self._pca.channels[channel].duty_cycle = 0

    def release_all(self) -> None:
        for channel in range(16):
            self.release(channel)

    def close(self) -> None:
        self.release_all()
        self._pca.deinit()


# ---------------------------------------------------------------------------
# Poses
# ---------------------------------------------------------------------------
SOURCE_HARDWARE = "taught-on-hardware"
SOURCE_SIM = "simulation"


@dataclass
class Pose:
    name: str
    pulses: Dict[str, int]   # joint name -> pulse in us (may be a subset)


@dataclass
class PoseBook:
    poses: Dict[str, Pose] = field(default_factory=dict)
    source: str = SOURCE_HARDWARE

    def add(self, pose: Pose) -> None:
        check_pose(pose)
        self.poses[pose.name] = pose

    def get(self, name: str) -> Pose:
        if name not in self.poses:
            raise KeyError(f"No taught pose called {name!r}. Teach it first.")
        return self.poses[name]

    def missing(self, required: Iterable[Tuple[str, Tuple[str, ...]]]) -> List[str]:
        """Names (with joints) that are required but absent or incomplete."""
        problems = []
        for name, joints in required:
            pose = self.poses.get(name)
            if pose is None:
                problems.append(f"{name} (not taught)")
            else:
                lacking = [j for j in joints if j not in pose.pulses]
                if lacking:
                    problems.append(f"{name} (missing {', '.join(lacking)})")
        return problems

    def save(self, path: Path = config.POSES_FILE) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "format": "joey-poses-1",
            "source": self.source,
            "limits_when_saved": {j.name: [j.min_us, j.max_us] for j in config.JOINTS},
            "poses": {p.name: p.pulses for p in self.poses.values()},
        }
        path.write_text(json.dumps(data, indent=2) + "\n")
        return path

    @classmethod
    def load(cls, path: Path = config.POSES_FILE, for_hardware: bool = False) -> "PoseBook":
        data = json.loads(Path(path).read_text())
        if data.get("format") != "joey-poses-1":
            raise ValueError(f"{path} is not a Joey pose file")
        source = data.get("source", "")
        if for_hardware and source != SOURCE_HARDWARE:
            raise ValueError(
                f"{path} holds {source!r} poses. The real arm only plays poses taught on the real arm."
            )
        book = cls(source=source)
        for name, pulses in data["poses"].items():
            book.add(Pose(name, {k: int(v) for k, v in pulses.items()}))  # add() re-checks limits
        return book


def check_pose(pose: Pose) -> None:
    for joint_name, pulse in pose.pulses.items():
        joint = config.joint_by_name(joint_name)
        if not joint.min_us <= pulse <= joint.max_us:
            raise LimitError(
                f"Pose {pose.name!r}: {joint_name} {pulse} us is outside its limits "
                f"{joint.min_us}-{joint.max_us} us. Re-teach this pose."
            )


# ---------------------------------------------------------------------------
# The arm
# ---------------------------------------------------------------------------
class Arm:
    def __init__(self, driver, joints=config.JOINTS,
                 sleep: Callable[[float], None] = time.sleep,
                 step_s: float = config.MOTION_STEP_S):
        problems = config.check_joint_table(joints)
        if problems:
            raise ValueError("Joint table problems: " + " ".join(problems))
        self.driver = driver
        self.joints = {j.name: j for j in joints}
        self.current: Dict[str, Optional[float]] = {j.name: None for j in joints}  # None = limp
        self.sleep = sleep
        self.step_s = step_s
        self.stop_requested = False

    # -- checks ---------------------------------------------------------------
    def _check(self, name: str, pulse: float) -> None:
        joint = self.joints[name]
        if not joint.min_us <= pulse <= joint.max_us:
            raise LimitError(f"{name}: {pulse:.0f} us is outside its limits {joint.min_us}-{joint.max_us} us")

    def _send(self, name: str, pulse: float) -> None:
        self._check(name, pulse)
        self.driver.set_pulse_us(self.joints[name].channel, int(round(pulse)))
        self.current[name] = pulse

    def enabled(self, name: str) -> bool:
        return self.current[name] is not None

    # -- deliberate starts ----------------------------------------------------
    def enable(self, name: str, start_us: int) -> None:
        """Start driving one limp joint at an explicit pulse. It may jump."""
        self._check(name, start_us)
        self._send(name, start_us)

    def enable_at_pose(self, pose: Pose) -> None:
        """Start driving the pose's joints straight at the pose. They may jump."""
        check_pose(pose)
        for name, pulse in pose.pulses.items():
            self._send(name, pulse)

    # -- moves ----------------------------------------------------------------
    def jog(self, name: str, delta_us: int) -> Tuple[float, bool]:
        """Nudge one enabled joint. Returns (new pulse, hit_limit)."""
        if not self.enabled(name):
            raise NotEnabledError(f"{name} is limp; enable it first")
        if abs(delta_us) > config.MAX_JOG_US:
            raise LimitError(f"Jog steps are at most {config.MAX_JOG_US} us")
        joint = self.joints[name]
        wanted = self.current[name] + delta_us
        target = min(joint.max_us, max(joint.min_us, wanted))
        self._send(name, target)
        return target, target != wanted

    def move_to(self, pose: Pose) -> None:
        """Move every joint in the pose together, at each joint's speed limit."""
        check_pose(pose)
        for name in pose.pulses:
            if not self.enabled(name):
                raise NotEnabledError(f"{name} is limp; playback must start from a taught pose")
        start = {n: self.current[n] for n in pose.pulses}
        duration = max(
            (abs(pose.pulses[n] - start[n]) / self.joints[n].speed_us_per_s for n in pose.pulses),
            default=0.0,
        )
        steps = max(1, math.ceil(duration / self.step_s))
        for i in range(1, steps + 1):
            if self.stop_requested:
                raise StopRequested("stop requested during a move")
            f = i / steps
            for n, target in pose.pulses.items():
                self._send(n, start[n] + (target - start[n]) * f)
            self.sleep(self.step_s)

    # -- stopping -------------------------------------------------------------
    def release(self) -> None:
        """Turn off every channel (servos go limp) but allow re-enabling later."""
        try:
            self.driver.release_all()
        finally:
            for name in self.current:
                self.current[name] = None

    def stop(self) -> None:
        """Safe stop: release everything and refuse further moves. Always safe to call."""
        self.stop_requested = True
        self.release()
