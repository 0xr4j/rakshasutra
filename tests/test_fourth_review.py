"""Regression tests for the fourth review (review/fourth-review.md)."""
from rakshasutra import protocol as pr
from rakshasutra import simulate
from rakshasutra.edge import FPORT_SOS
from rakshasutra.resolver import Registry
from rakshasutra.server import ControlRoom
from rakshasutra.trek import Trek

K = bytes(range(16))


def test_f1_a_lone_pole_also_pays_its_forwarding_wait():
    waited = simulate.simulate_sos(forwarders=1, trials=20000)
    at_once = simulate.simulate_sos(forwarders=1, jitter_s=0.0, trials=20000)
    assert 0.05 < waited["median_s"] - at_once["median_s"] < 0.2        # about half of the 0-200 ms wait


def test_f2_a_replayed_older_frame_does_not_move_the_slot_back():
    reg = Registry()
    reg.register("b", K, 100, 0.0)
    new, old = pr.build_frame(K, 101), pr.build_frame(K, 100)
    reg.resolve(1, new[3:7], -60, 1000.0, nonce=new[7:9], sealed=new[9])
    reg.resolve(2, old[3:7], -60, 1001.0, nonce=old[7:9], sealed=old[9])
    assert reg.current_slots("b", 1700.0) == (101, 102)


def test_f2_the_slot_still_moves_forward_across_the_counter_wrap():
    reg = Registry()
    reg.register("b", K, 65535, 0.0)
    for c, t in ((65535, 10.0), (0, 920.0)):
        f = pr.build_frame(K, c)
        reg.resolve(1, f[3:7], -60, t, nonce=f[7:9], sealed=f[9])
    assert reg.current_slots("b", 930.0) == (0, 1)


def test_f3_a_flood_of_forged_sos_raises_one_alert_per_pole():
    reg = Registry()
    reg.register("b", K, 5, 0.0)
    room = ControlRoom(reg, Trek())
    forged = pr.build_frame(K, 5, flags=pr.F_SOS)[:11] + b"\0\0\0\0"
    for i in range(12):
        room.on_uplink(10.0 + i, 7, FPORT_SOS, forged + bytes([60]))
    kinds = [e.kind for e in room.events]
    assert kinds.count("FORGED_SOS") == 12 and kinds.count("SOS_FLOOD") == 1
    assert next(e for e in room.events if e.kind == "SOS_FLOOD").pole == 7
