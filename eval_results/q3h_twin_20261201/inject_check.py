"""Run an inject file through the real cdawn Injector (the uavsim runner's own class) on a stub runner, and report
any command it refuses. Usage (inside the container, from the code tree): python3 inject_check.py <inject.jsonl>"""
import sys
from types import SimpleNamespace as NS

sys.path.insert(0, ".")
from cdawn.backends.uavsim.inject import Injector, load_schedule  # noqa: E402

events = []
names = [f"ardupilot_iris_gimbal_{k}" for k in range(24)]


class Agent:
    conv = object()

    def switch_off(self, t):
        pass


class Live:
    def set(self, key, value):
        return value


r = NS(agents={n: Agent() for n in names}, switched_off=set(), radio_off=set(), conveyor=object(), t_start=38.742,
       net=NS(drop_node_queue=lambda n: None, loss=0.0), gcs=NS(switch_off=lambda n, t: None, emergency=lambda x, y, t: None),
       gcs_up=True, live=Live(), rec=NS(event=events.append), slot_of=lambda n: {"slot": None}, pilots={}, links={},
       batt={})
sched = load_schedule(sys.argv[1])
inj = Injector(r, sched, t0=r.t_start)
for k in range(0, 40001):
    inj.tick(r.t_start + k * 0.1)
refused = [e for e in events if e["ev"] == "inject_refused"]
for a in inj.applied:
    print(round(a["t"] - r.t_start, 1), a["msg"], {k: v for k, v in a.items() if k not in ("t", "msg")})
print(f"scheduled {len(sched)} applied {len(inj.applied)} refused {len(refused)} pending {len(inj.pending)}")
sys.exit(1 if refused or inj.pending or len(inj.applied) != len(sched) else 0)
