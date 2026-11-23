"""Pre-approval probe: `Schedule.with_change` with 07 D182's end rule (successor ends no earlier than one pass after it
is whole, never earlier than the old line end), applied by wrapping, so the tree's code is untouched."""
from cdawn.autonomy import conveyor as cv
_orig = cv.Schedule.with_change


def with_change(self, t_a, inp, effect_s, sysids, pads=None):
    end = self.line_end_t
    self.line_end_t = None
    try:
        old = _orig(self, t_a, inp, effect_s, sysids, pads)
    finally:
        self.line_end_t = end
    old.line_end_t = end
    if end is not None and old.successor is not None:
        s = old.successor
        old.successor = s.with_line_end(max(end, s.sweep_t0 + s.ch.pass_s))
    return old


cv.Schedule.with_change = with_change
