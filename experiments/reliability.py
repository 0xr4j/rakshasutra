"""Additional synthetic stress scenarios. No radio traffic or human data."""
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rakshasutra import simulate, sync
from rakshasutra.emergency import MEDICAL
from rakshasutra.resolver import Registry
from rakshasutra.server import ControlRoom


def simultaneous(calls):
    """Replay simultaneous calls at a junction with one modeled team per post."""
    registry = Registry()
    for i in range(calls):
        registry.register(str(i), bytes(16), i, 0)
    room = ControlRoom(registry)
    for uid in registry.tags:
        room._open_incident(uid, MEDICAL, 131, 0)
    assigned = [name for inc in room.dispatcher.incidents for _, name in inc.sent]
    assert len(assigned) == len(set(assigned))
    return dict(calls=calls, assigned_posts=len(assigned),
                unstaffed_services=sum(e.kind == "UNSTAFFED" for e in room.events))


def benchmark(n, repeats=100):
    """One changed family after indexing. Excludes initialization, radio and registry lookup."""
    reg = Registry()
    for i in range(n):
        for role in ("parent", "band"):
            uid = f"{role}-{i}"
            reg.register(uid, bytes(16), 0, 0, str(i), role)
            reg.location[uid] = (1 + i % 255, 0)
    room = ControlRoom(reg)
    room.tick(0)
    samples = []
    for i in range(repeats):
        start = time.perf_counter_ns()
        room._changed(f"band-{i % n}")
        room._check_families(i)
        samples.append((time.perf_counter_ns() - start) / 1000)
    return dict(families=n, median_us=round(statistics.median(samples), 2),
                p95_us=round(statistics.quantiles(samples, n=100)[94], 2))


def scenarios():
    misses = [1 - sync.sync_packet_success(), 0.25, 0.5]
    out = dict(tether=[dict(p_miss_after_miss=q, false_per_hour=sync.burst_alarm_rate(q)) for q in misses],
               simultaneous_medical=[simultaneous(n) for n in (1, 6, 10, 50)])
    outage = [(pole, 690, 880) for pole in range(1, 256)]
    w = simulate.family_walk(outages=outage)
    out["all_receivers_offline_690_to_880"] = dict(
        seed=7, sos_attempt_s=w["sos_s"], alarms=sum(e.kind == "SOS" for e in w["room"].events))
    return out


if __name__ == "__main__":
    if "--benchmark" in sys.argv:
        print(json.dumps([benchmark(n) for n in (100, 500, 1500, 5000)], indent=2))
    else:
        (ROOT / "results/reliability.json").write_bytes((json.dumps(scenarios(), indent=2) + "\n").encode())
