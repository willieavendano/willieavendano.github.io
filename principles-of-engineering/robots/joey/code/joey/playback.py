"""Sort ONE brick: sense it, then play back taught poses to move it to a bin.

The routine is a plain list of steps, so it is easy to change. Each step is
one of:

    ("pose", name)        move to a taught pose (interpolated, speed-limited)
    ("wait", seconds)     pause (let the jaw finish closing, etc.)
    ("check_lifted",)     the station must now read empty, or the arm stops

Nothing moves unless the sensor gave a confident label. Empty and reject
both mean "do not move".
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Tuple

from . import config
from .calibration import Calibration, Decision
from .sensors import read_stable_group
from .servos import Arm, PoseBook, StopRequested

ARM = config.ARM_JOINTS
JAW = (config.JAW_JOINT,)

# Poses that must be taught before playback, and the joints each must hold.
REQUIRED_POSES: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("home", ARM),
    ("station_above", ARM),
    ("station", ARM),
    ("jaw_open", JAW),
    ("jaw_closed", JAW),
) + tuple((f"bin_{label}", ARM) for label in config.BRICK_LABELS)


def routine_for(label: str) -> List[tuple]:
    """Steps to move a brick with this label from the station to its bin."""
    return [
        ("pose", "jaw_open"),
        ("pose", "station_above"),
        ("pose", "station"),
        ("pose", "jaw_closed"),
        ("wait", 0.4),
        ("pose", "station_above"),
        ("check_lifted",),
        ("pose", f"bin_{label}"),
        ("pose", "jaw_open"),
        ("wait", 0.3),
        ("pose", "home"),
    ]


@dataclass
class SortResult:
    decision: Decision
    moved: bool
    steps_done: List[tuple] = field(default_factory=list)


class Sorter:
    def __init__(self, arm: Arm, sensor, calibration: Calibration, poses: PoseBook,
                 say: Callable[[str], None] = print,
                 sleep: Callable[[float], None] = time.sleep,
                 clock: Callable[[], float] = time.monotonic,
                 on_step: Optional[Callable[[tuple], None]] = None):
        missing = poses.missing(REQUIRED_POSES)
        if missing:
            raise ValueError("Teach these poses before playback: " + "; ".join(missing))
        self.arm, self.sensor, self.calibration, self.poses = arm, sensor, calibration, poses
        self.say, self.sleep, self.clock = say, sleep, clock
        self.on_step = on_step  # optional hook called after each step (logging, simulator)

    def start(self) -> None:
        """First powered move: jump straight to home with the jaw open."""
        self.arm.enable_at_pose(self.poses.get("home"))
        self.arm.enable_at_pose(self.poses.get("jaw_open"))

    def sense(self) -> Decision:
        group = read_stable_group(self.sensor, clock=self.clock)
        return self.calibration.classify(group.median if group.stable else None)

    def station_empty(self) -> bool:
        return self.sense().label == config.EMPTY

    def sort_one(self) -> SortResult:
        decision = self.sense()
        if decision.label == config.EMPTY:
            self.say("NO BRICK: the station reads empty. Nothing moved.")
            return SortResult(decision, moved=False)
        if decision.label == config.REJECT:
            self.say(f"REJECT: {decision.reason}. Nothing moved.")
            return SortResult(decision, moved=False)

        self.say(f"SENSED: {decision.label} ({decision.reading_mm:.1f} mm). Moving it to bin_{decision.label}.")
        result = SortResult(decision, moved=True)
        for step in routine_for(decision.label):
            if self.arm.stop_requested:
                raise StopRequested("stop requested")
            kind = step[0]
            if kind == "pose":
                self.arm.move_to(self.poses.get(step[1]))
            elif kind == "wait":
                self.sleep(step[1])
            elif kind == "check_lifted":
                if not self.station_empty():
                    raise StopRequested("the brick is still at the station after the grab")
            else:
                raise ValueError(f"Unknown routine step {step!r}")
            result.steps_done.append(step)
            if self.on_step:
                self.on_step(step)
        self.say(f"DONE: {decision.label} release commanded. Verify the bin and home position.")
        return result
