"""Teach poses by typing commands. Works with a screen reader: one plain line
in, one plain line out, no colours, no full-screen menus.

Commands (type `help` at any time):

    enable JOINT US     start driving a limp joint at an explicit pulse (it may jump)
    JOINT + / JOINT -   jog 10 us        JOINT ++ / JOINT --   jog 50 us
    JOINT = US          jog toward US in safe steps
    show                every joint's pulse and limits
    save NAME [JOINTS]  save the enabled joints (or just the ones listed) as a pose
    poses               list saved poses
    goto NAME           move smoothly to a saved pose (its joints must be enabled)
    release             all servos limp (arm will sag); keeps your poses
    s  or  stop         safe stop: everything limp, then quit
    quit                save the pose file and quit (servos are released)
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional

from . import config
from .servos import Arm, LimitError, NotEnabledError, Pose, PoseBook

SMALL, BIG = 10, config.MAX_JOG_US


def _parse_int(text: str) -> Optional[int]:
    try:
        return int(text)
    except ValueError:
        return None


def run_teach(arm: Arm, poses: PoseBook, pose_path: Path,
              read: Callable[[str], str] = input, say: Callable[[str], None] = print) -> PoseBook:
    say("TEACH MODE. All servos are limp. Type help for commands, s to stop.")
    say("Before enabling a joint, move it by hand near the middle of its travel with the motor switch OFF.")
    while True:
        try:
            line = read("teach> ").strip()
        except EOFError:
            line = "quit"
        if not line:
            continue
        words = line.split()
        cmd = words[0].lower()
        try:
            if cmd == "help":
                say(__doc__.split("Commands", 1)[1].strip())
            elif cmd in ("s", "stop"):
                arm.stop()
                say("STOPPED. All servo signals are off. Switch OFF the motor supply now.")
                break
            elif cmd == "quit":
                arm.release()
                poses.save(pose_path)
                say(f"Saved {len(poses.poses)} poses to {pose_path}. Servos released. Switch OFF the motor supply.")
                break
            elif cmd == "release":
                arm.release()
                say("All servos limp. The arm may sag. Use enable to start again.")
            elif cmd == "show":
                for name, joint in arm.joints.items():
                    now = arm.current[name]
                    state = "limp" if now is None else f"{now:.0f} us"
                    say(f"{name} (channel {joint.channel}, {joint.servo}): {state}; limits {joint.min_us}-{joint.max_us} us")
            elif cmd == "poses":
                if not poses.poses:
                    say("No poses saved yet.")
                for pose in poses.poses.values():
                    say(f"{pose.name}: " + ", ".join(f"{k} {v} us" for k, v in pose.pulses.items()))
            elif cmd == "enable" and len(words) == 3:
                name, value = words[1], _parse_int(words[2])
                if name not in arm.joints or value is None:
                    say("Usage: enable JOINT US, for example enable base 1500")
                elif arm.enabled(name):
                    say(f"{name} is already enabled at {arm.current[name]:.0f} us.")
                else:
                    arm.enable(name, value)
                    say(f"{name} enabled at {value} us.")
            elif cmd == "save" and len(words) >= 2:
                name = words[1]
                joints = words[2:] or [n for n in arm.joints if arm.enabled(n)]
                limp = [j for j in joints if j not in arm.joints or not arm.enabled(j)]
                if not joints or limp:
                    say("Cannot save: these joints are unknown or limp: " + (", ".join(limp) or "all of them"))
                else:
                    poses.add(Pose(name, {j: int(round(arm.current[j])) for j in joints}))
                    poses.save(pose_path)
                    say(f"Saved pose {name} with {', '.join(joints)}.")
            elif cmd == "goto" and len(words) == 2:
                arm.move_to(poses.get(words[1]))
                say(f"At pose {words[1]}.")
            elif cmd in arm.joints and len(words) >= 2:
                name, op = cmd, words[1]
                steps = {"+": SMALL, "-": -SMALL, "++": BIG, "--": -BIG}
                if op in steps:
                    value, hit = arm.jog(name, steps[op])
                    say(f"{name} {value:.0f} us" + (" (AT LIMIT)" if hit else ""))
                elif op == "=" and len(words) == 3 and _parse_int(words[2]) is not None:
                    target = _parse_int(words[2])
                    joint = arm.joints[name]
                    if not joint.min_us <= target <= joint.max_us:
                        raise LimitError(f"{target} us is outside {name} limits {joint.min_us}-{joint.max_us} us")
                    while arm.current[name] is not None and round(arm.current[name]) != target:
                        delta = max(-BIG, min(BIG, target - round(arm.current[name])))
                        arm.jog(name, delta)
                        arm.sleep(0.1)
                    say(f"{name} {target} us")
                else:
                    say("Use JOINT +, JOINT -, JOINT ++, JOINT --, or JOINT = US")
            else:
                say("Not understood. Type help.")
        except (LimitError, NotEnabledError, KeyError, ValueError) as exc:
            say(f"REFUSED: {exc}")
    return poses
