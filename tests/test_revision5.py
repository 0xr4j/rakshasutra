"""Regression cases from the reliability review."""
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from rakshasutra import simulate, sync
from rakshasutra.drill import Drill
from rakshasutra.edge import FPORT_SOS
from rakshasutra.emergency import FALL, HELP, MEDICAL, Dispatcher
from rakshasutra.protocol import F_SOS, build_frame
from rakshasutra.server import ControlRoom
from rakshasutra.trek import Trek

B, PARENT = "band-0421", "tag-0421"


def fixture():
    reg, keys = simulate.demo_registry()
    return ControlRoom(reg), keys


def alarm(keys, uid=B, kind=HELP):
    return build_frame(keys[uid], 17 if uid == B else 40, role=int(uid == PARENT),
                       flags=F_SOS, emergency=kind) + bytes([55])


@pytest.mark.parametrize("kind", [HELP, MEDICAL, FALL])
def test_every_pole_and_escalation(kind):
    route = Trek()
    for pole in route.poles:
        room = ControlRoom(simulate.demo_registry()[0], route)
        room._open_incident(B, kind, pole.pid, 0)
        inc = room.dispatcher.incidents[0]
        assert len(inc.sent) == len(room.dispatcher.needs(inc))
        room.tick(121)
        assert len(set(n for _, n in inc.sent)) == 2 * len(room.dispatcher.needs(inc))
        assert set(inc.stages.values()) == {2}


def test_tie_is_independent_of_post_order():
    room, keys = fixture()
    room.on_uplink(0, 10, FPORT_SOS, alarm(keys))
    post = room.dispatcher.incidents[0].sent[0][1]
    room.dispatcher.posts.reverse()
    assert room.dispatcher.nearest(10, "guard")[0][1].name == post


def test_two_guardians_and_personal_help():
    room, keys = fixture()
    room.registry.register("other", bytes(16), 1, 0, "family-0421", "parent")
    room.registry.location.update({B: (100, 1), "other": (100, 1)})
    room.on_uplink(2, 1, FPORT_SOS, alarm(keys, PARENT))
    assert room.separation_m("family-0421") == 0
    assert room.dispatcher.incidents[0].target_pole == 1


def test_no_dispatch_to_old_location():
    reg, _ = simulate.demo_registry()
    reg.location.update({B: (100, 0), PARENT: (1, 0)})
    room = ControlRoom(reg)
    assert room.location_state(B, 61) == "uncertain"
    room.tick(3600)
    assert room.location_state(B, 3600) == "stale"
    assert room.separation_m("family-0421") is None
    assert room.report_missing(PARENT, B, 3600) is None
    assert room.events[-1].kind == "SEARCH_REVIEW"
    assert not room.dispatcher.incidents


def test_guard_cannot_cancel_medical_escalation():
    room, keys = fixture()
    room.on_uplink(0, 10, FPORT_SOS, alarm(keys, kind=MEDICAL))
    room.acknowledge(1, 10, "guard")
    room.arrive(1, 40, "guard")
    room.tick(180)
    inc = room.dispatcher.incidents[0]
    assert inc.stages == {"medical": 2}
    assert inc.arrivals == {"guard": 40}
    assert len(inc.sent) == 3
    room.acknowledge(1, 190, inc.sent[-1][1])
    assert room.events[-1].detail.endswith("unavailable")


def test_upgrade_has_own_deadline():
    room, keys = fixture()
    room.on_uplink(0, 10, FPORT_SOS, alarm(keys))
    room.acknowledge(1, 1, "guard")
    room.on_uplink(15, 10, FPORT_SOS, alarm(keys, kind=MEDICAL))
    room.tick(61)
    assert room.dispatcher.incidents[0].deadlines == {"medical": 75}
    room.tick(75)
    assert room.dispatcher.incidents[0].stages == {"medical": 1}


def test_out_of_service_and_concurrent_calls():
    d = Dispatcher(Trek())
    d.unavailable.update(p.name for p in d.posts if p.kind == "guard")
    room = ControlRoom(simulate.demo_registry()[0], d.trek, dispatcher=d)
    room._open_incident(B, HELP, 10, 1)
    assert [e.kind for e in room.events] == ["UNSTAFFED", "NOTIFY_PARENT"]
    d.unavailable.clear()
    room.tick(61)
    room._open_incident(PARENT, HELP, 10, 62)
    assert d.incidents[0].sent[0][1] != d.incidents[1].sent[0][1]


def test_arrival_order_and_outage():
    w = simulate.family_walk(sos_delay_s=None, outages=[(130, 0, 5000)])
    times = [r["time_s"] for r in w["log"]]
    assert times == sorted(times)
    assert all(r["pole"] != 130 and r["fport"] != FPORT_SOS for r in w["log"])


def test_all_attempts_denominator():
    s = simulate.simulate_sos(trials=2000, forwarders=7, reserved=True, samples=True)
    assert s["within_4s"] == np.count_nonzero(s["samples"] <= 4) / 2000
    assert s["within_4s"] <= s["delivered"] < 0.5
    assert s["within_30s"] + s["undelivered"] == pytest.approx(1)


def test_correlated_misses():
    q = 1 - sync.sync_packet_success()
    assert sync.burst_alarm_rate(q) == pytest.approx(sync.tether_false_alarm_per_hour())
    assert sync.burst_alarm_rate(0.25) > sync.burst_alarm_rate(q)
    with pytest.raises(ValueError):
        sync.burst_alarm_rate(1.2)


def test_membership_changes_and_expiry():
    room, keys = fixture()
    room.on_uplink(0, 10, FPORT_SOS, alarm(keys))
    room.end_journey(B, 30, "lost")
    assert B not in room.registry.families["family-0421"]
    assert B not in room._at[10]
    assert room.purge(30 + 72 * 3600) == 1
    assert B not in repr(room.events)
    assert B not in repr(room.dispatcher.incidents)


def test_restart_and_duplicates(tmp_path):
    store = tmp_path / "training.sqlite"
    log = Drill(store)
    _, keys = fixture()
    data = dict(pole=10, fport=FPORT_SOS, payload=alarm(keys, kind=MEDICAL).hex())
    assert log.record("1", 1, "gateway", "uplink", **data)
    assert not log.record("1", 1, "gateway", "uplink", **data)
    with pytest.raises(ValueError):
        log.record("1", 2, "gateway", "uplink", **data)
    guard = log.room.dispatcher.nearest(10, "guard")[0][1].name
    with pytest.raises(PermissionError):
        log.record("2", 2, "medical", "ack", iid=1, post=guard)
    log.record("2", 2, "guard", "ack", iid=1, post=guard)
    recovered = Drill(store)
    recovered.record("3", 65, "gateway", "tick")
    assert recovered.room.dispatcher.incidents[0].stages == {"medical": 1}


def test_wearable_core(tmp_path):
    cc = shutil.which("gcc") or shutil.which("cc") or shutil.which("clang")
    if not cc:
        pytest.skip("C compiler unavailable")
    fw = Path(__file__).resolve().parents[1] / "firmware"
    binary = tmp_path / "band_test"
    subprocess.run([cc, "-std=c99", "-Wall", "-Wextra", "-Werror", "-pedantic",
                    fw / "wearable/test_band.c", fw / "wearable/band.c",
                    fw / "rakshasutra_pole/rs_core.c", "-lm", "-o", binary], check=True)
    frames = subprocess.check_output([str(binary)], text=True).splitlines()
    assert frames == [build_frame(bytes(16), 17, flags=F_SOS, emergency=k).hex() for k in (MEDICAL, FALL)]


def test_unconfirmed_arrival_requires_review_once():
    room, keys = fixture()
    room.on_uplink(0, 10, FPORT_SOS, alarm(keys))
    room.acknowledge(1, 5, "guard")
    room.tick(3600)
    room.tick(3601)
    assert [e.kind for e in room.events].count("OVERDUE") == 1
    room.arrive(1, 3602, "guard")
    assert not room.dispatcher.incidents[0].overdue


def test_location_index_is_updated_after_a_move():
    room, keys = fixture()
    room.on_uplink(1, 10, FPORT_SOS, alarm(keys))
    room.on_uplink(90, 14, FPORT_SOS, alarm(keys))
    room.tick(181)
    assert B not in room._at[10] and B in room._at[14]
    assert room.location_state(B, 181) == "uncertain"
    assert room.dispatcher.incidents[0].target_pole == 14
    assert any(e.kind == "RETARGET" for e in room.events)
