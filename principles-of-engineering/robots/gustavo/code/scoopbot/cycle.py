"""One autonomous cycle: find the paper, scoop it, carry it to the dock, drop it.

The robot works in a "stop, look, move a little" rhythm. Each loop takes a
fresh picture with the wheels stopped, decides one small move, makes it, and
stops again. That is slow, and it is why the code stays simple and safe.

States, in order:

  SEARCH        spin in small steps until the paper colour is seen
  ALIGN         turn until the paper is centred
  CREEP         move forward in short pulses
  CAPTURE       final push, wheels stop, keeper closes, scoop lifts
  CARRY         scoop is up; from here on the robot looks for the dock
  FIND_DOCK     spin in small steps until the dock colour is seen
  DOCK_APPROACH centre the dock and creep until the distance sensor says stop
  DROP          wheels stop, scoop tips, keeper opens, wheels stay stopped
  DONE

Every loop is bounded three ways: a turn budget for searching, a wheel-time
budget for approaching, and a clock limit on the whole cycle.
"""

from dataclasses import dataclass, field

from .body import NotReady, SafetyFault
from .vision import detect


class Abort(Exception):
    """The cycle gave up for an ordinary reason (nothing is broken)."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


@dataclass
class Outcome:
    ok: bool
    reason: str            # "DONE", an Abort reason, or a fault name
    state: str             # the state the cycle ended in
    elapsed_s: float
    history: list = field(default_factory=list)   # [(time, state), ...]


def run_cycle(body, models):
    """Run exactly one cycle. The body must already be armed.

    However the cycle ends, the wheels are stopped and the robot is disarmed,
    so a second cycle needs a person to arm it again.
    """
    if not body.armed:
        raise NotReady("arm the robot before run_cycle")
    cycle = _Cycle(body, models)
    try:
        cycle.run()
        ok, reason = True, "DONE"
    except Abort as abort:
        ok, reason = False, abort.reason
    except SafetyFault as fault:
        ok, reason = False, fault.reason
    finally:
        body.disarm()
    elapsed = body.clock.now() - cycle.start
    body.log(f"cycle ended: {reason} in state {cycle.state} after {elapsed:.1f} s")
    return Outcome(ok, reason, cycle.state, elapsed, cycle.history)


class _Cycle:
    def __init__(self, body, models):
        self.body, self.models = body, models
        self.s, self.cal = body.settings, body.cal
        self.start = body.clock.now()
        self.state = "START"
        self.history = []
        self.search_used = {"paper": 0.0, "dock": 0.0}   # seconds spent spinning

    def enter(self, state):
        if state != self.state:
            self.state = state
            self.history.append((round(self.body.clock.now() - self.start, 2), state))
            self.body.log(f"[{self.history[-1][0]:6.2f} s] {state}")

    def tick(self):
        """Called once per loop: the whole-cycle clock limit."""
        if self.body.clock.now() - self.start > self.s.cycle_timeout_s:
            raise Abort("TIMEOUT")

    def see(self, target):
        """Stop, take a picture, look for one colour."""
        self.tick()
        frame = self.body.look()
        min_area = self.s.min_paper_area_px if target == "paper" else self.s.min_dock_area_px
        return frame, detect(frame.image, self.models[target], min_area)

    # ---- The cycle -----------------------------------------------------

    def run(self):
        body = self.body
        body.pose("keeper_open")
        body.pose("scoop_down")

        self.search("paper", "SEARCH")
        self.approach_paper()

        self.enter("CAPTURE")
        if body.creep(self.s.capture_push_s, frame_t=None) == "blocked":
            raise Abort("OBSTACLE")
        body.pose("keeper_closed")       # wheels are stopped inside pose()
        body.pose("scoop_carry")
        self.enter("CARRY")

        self.search("dock", "FIND_DOCK")
        self.approach_dock()

        self.enter("DROP")
        body.pose("scoop_drop")
        body.pose("keeper_open")
        body.clock.sleep(0.5)            # give the paper time to leave
        # The raised scoop can mask the sensor. No wheel commands at the drop.
        body.pose("keeper_closed")
        body.pose("scoop_carry")
        self.enter("DONE")

    def search(self, target, state):
        """Spin left in small steps until the target is seen, or give up."""
        self.enter(state)
        budget = self.s.search_budget_turns * self.cal["motors"]["seconds_per_full_turn"]
        while True:
            frame, det = self.see(target)
            if det.found:
                return
            if self.search_used[target] >= budget:
                raise Abort(f"{target.upper()}_NOT_FOUND")
            self.body.turn(-1, self.s.search_pulse_s, frame.t)
            self.search_used[target] += self.s.search_pulse_s

    def approach_paper(self):
        """ALIGN and CREEP until the paper sits low and centred in the frame."""
        budget_end = self.body.wheel_on_s + self.s.approach_budget_s
        lost = 0
        while True:
            if self.body.wheel_on_s > budget_end:
                raise Abort("APPROACH_BUDGET")
            frame, det = self.see("paper")
            if not det.found:
                lost += 1
                if lost >= self.s.lost_frames:
                    self.search("paper", "SEARCH")
                    lost = 0
                continue
            lost = 0
            if abs(det.x_err) > self.s.align_tol:
                self.enter("ALIGN")
                self.body.turn_toward(det.x_err, frame.t)
            elif det.bottom_frac >= self.s.capture_bottom_frac:
                return
            else:
                self.enter("CREEP")
                if self.body.creep(self.s.creep_pulse_s, frame.t) == "blocked":
                    raise Abort("OBSTACLE")

    def approach_dock(self):
        """Centre the dock and creep until the backboard is at drop distance.

        The distance sensor sees the backboard. "Close AND the dock colour
        fills the view" is the dock. "Close" without that is an obstacle.
        """
        stop_mm = self.cal["dock"]["stop_mm"]
        budget_end = self.body.wheel_on_s + self.s.approach_budget_s
        lost = 0
        while True:
            if self.body.wheel_on_s > budget_end:
                raise Abort("APPROACH_BUDGET")
            frame, det = self.see("dock")
            if not det.found:
                lost += 1
                if lost >= self.s.lost_frames:
                    self.search("dock", "FIND_DOCK")
                    lost = 0
                continue
            lost = 0
            self.enter("DOCK_APPROACH")
            if abs(det.x_err) > self.s.align_tol:
                self.body.turn_toward(det.x_err, frame.t)
            elif self.body.range_mm() <= stop_mm:
                if det.area_frac >= self.cal["dock"]["near_area_frac"]:
                    return
                raise Abort("OBSTACLE")
            else:
                self.body.creep(self.s.creep_pulse_s, frame.t, stop_below_mm=stop_mm)
