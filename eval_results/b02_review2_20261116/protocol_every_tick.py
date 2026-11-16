"""Review of B02 Part 2 gate item 2: the suite checks the chain half a period after a step. This
counts, at EVERY beacon tick, drones that fly the same slot at the same time (ground truth of the
harness, whether or not they hear each other), and drones flying a slot different from the one the
majority view gives them."""
import sys, collections
sys.path.insert(0, "tests")
import test_conveyor_protocol as T

class H(T.Harness):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.same = 0; self.same_ticks = 0; self.worst_run = 0; self._run = 0; self.ticks = 0
        self.pairs = collections.Counter()
    def tick(self):
        super().tick()
        t = self.t; self.ticks += 1
        fl = collections.defaultdict(list)
        for d in self.chain_drones():
            s = d.flown(t)
            if s: fl[s].append(d.sysid)
        dup = {s: v for s, v in fl.items() if len(v) > 1}
        if dup:
            self.same += sum(len(v) - 1 for v in dup.values()); self.same_ticks += 1; self._run += 1
            self.worst_run = max(self.worst_run, self._run)
            for s, v in dup.items(): self.pairs[s] += 1
        else:
            self._run = 0

def full(**kw):
    h = H(n_drones=T.CHAIN.n_slots + 6, **kw); h.run(h.period * (h.n + 2)); h.check(); return h

print("slots", T.CHAIN.n_slots, "period", round(T.CHAIN.period_s, 1), "timeout", T.TIMEOUT, "beacon", T.BEACON, "flood", T.FLOOD, "reach", T.REACH)
def report(name, h):
    print(f"{name:34s} ticks {h.ticks:6d} same-slot ticks {h.same_ticks:4d} longest {h.worst_run * T.BEACON:5.1f} s  refutes {h.refuted:4d}  beacon clashes {h.clashes:4d}  slots {dict(h.pairs)}")
for slot in (1, T.CHAIN.n_slots // 2, T.CHAIN.n_slots):
    h = full(seed=slot); h.run(h.period / 3); h.kill(next(d for d in h.chain_drones() if d.slot == slot).sysid); T.settle(h); h.check(); report(f"lost at slot {slot}, no drops", h)
bad = 0
for drop in (0.3, 0.5):
    for seed in range(20, 40):
        try:
            h = full(seed=seed, drop=drop); h.run(h.period / 3)
            h.kill(next(d for d in h.chain_drones() if d.slot == h.n // 2).sysid); T.settle(h, steps=4); h.check()
            report(f"drop {drop} seed {seed}", h)
        except AssertionError as e:
            bad += 1; print(f"drop {drop} seed {seed}: CHECK FAILED {str(e)[:90]}")
print("failed checks", bad)
