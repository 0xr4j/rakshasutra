"""Regression tests for the defects found by the third review (review/third-review-full-audit.md)."""
import math

import numpy as np
import pytest

from rakshasutra import bloom, capture, kinematics, sensitivity, simulate
from rakshasutra import protocol as pr
from rakshasutra.bloom import BloomFilter
from rakshasutra.edge import FPORT_ARRIVALS, FPORT_HEARTBEAT
from rakshasutra.resolver import Registry
from rakshasutra.server import ControlRoom
from rakshasutra.trek import Trek

M, S = bytes(range(16)), b"salt"


def key(uid):
    return pr.derive_tag_key(M, uid.encode(), S)


def tuple_of(uid, c):
    f = pr.build_frame(key(uid), c)
    return f[3:7] + f[7:9] + bytes([f[9], 60])


def family(*members, c=0):
    reg = Registry()
    for uid, role in members:
        reg.register(uid, key(uid), c, 0.0, family="f", role=role)
    return ControlRoom(reg, Trek())


def test_c2_wake_tokens_reach_a_band_paired_part_way_through_its_slot():
    """The band is one slot ahead of Eq. 6 for part of every slot; the server now addresses its own slot."""
    rng = np.random.default_rng(1)
    k = key("b")
    for _ in range(300):
        phase, t = rng.uniform(0, 900), rng.uniform(0, 12 * 3600)
        reg = Registry()
        reg.register("b", k, 500, 0.0)
        band_slot = 500 + int((t + phase) // 900)
        tokens = [pr.wake_token(k, c) for c in reg.current_slots("b", t)]
        assert any(pr.verify_wake_token(k, band_slot, tok) for tok in tokens)


def test_c2_current_slot_follows_the_latest_report():
    reg = Registry()
    reg.register("b", key("b"), 100, 0.0)
    f = pr.build_frame(key("b"), 101)                  # the band is already one slot ahead of Eq. 6
    assert reg.resolve(1, f[3:7], -60, 10.0, nonce=f[7:9], sealed=f[9]).status == "OK"
    assert reg.current_slots("b", 20.0) == (101, 102)


def test_c3_a_member_never_seen_does_not_crash_the_control_room():
    room = family(("p", "parent"), ("b1", "band"), ("b2", "band"))
    t = room.trek
    room.on_uplink(10, t.first["old-track"], FPORT_ARRIVALS, tuple_of("p", 0))
    room.on_uplink(11, t.last["himkoti"], FPORT_ARRIVALS, tuple_of("b1", 0))
    assert [e.kind for e in room.events].count("SEPARATION") == 1
    assert {uid for _t, uid, *_ in room.wakes} == {"p", "b1"}


def test_m2_tuple_status_is_a_hint_and_frames_are_verified():
    reg = Registry()
    reg.register("x", key("x"), 5, 0.0)
    f = pr.build_frame(key("x"), 5)
    flipped = reg.resolve(1, f[3:7], -60, 1.0, nonce=f[7:9], sealed=f[9] ^ pr.F_TETHER_LOST)
    assert flipped.flags == pr.F_TETHER_LOST and not flipped.verified     # anyone can flip it: never trusted
    sos = reg.resolve_frame(1, pr.build_frame(key("x"), 5, flags=pr.F_SOS), -60, 2.0)
    assert sos.verified and sos.sos


def test_m11_a_child_beside_either_parent_is_not_separated():
    room = family(("mum", "parent"), ("dad", "parent"), ("child", "band"))
    t = room.trek
    near, far = t.first["old-track"], t.last["himkoti"]
    room.on_uplink(1, near, FPORT_ARRIVALS, tuple_of("mum", 0))
    room.on_uplink(2, far, FPORT_ARRIVALS, tuple_of("dad", 0))
    room.on_uplink(3, far, FPORT_ARRIVALS, tuple_of("child", 0))
    assert room.separation_m("f") == 0.0
    assert "SEPARATION" not in [e.kind for e in room.events]


def test_m5_a_stale_location_does_not_raise_a_separation():
    """The child's arrival at the far pole is not heard; the old pole's heartbeat no longer lists the child."""
    room = family(("p", "parent"), ("c", "band"))
    t = room.trek
    a, b = t.first["old-track"], t.last["himkoti"]
    room.on_uplink(1, a, FPORT_ARRIVALS, tuple_of("c", 0) + tuple_of("p", 0))
    room.on_uplink(60, a, FPORT_HEARTBEAT, bytes(BloomFilter()))          # nobody is at pole a any more
    room.on_uplink(61, b, FPORT_ARRIVALS, tuple_of("p", 0))
    assert "c" in room.registry.stale and room.separation_m("f") is None
    assert "SEPARATION" not in [e.kind for e in room.events]
    room.on_uplink(62, b, FPORT_ARRIVALS, tuple_of("c", 0))               # seen again: fresh
    assert "c" not in room.registry.stale


def test_bloom_probes_are_always_three_distinct_bits():
    rng = np.random.default_rng(0)
    for _ in range(20000):
        assert len(set(bloom.bit_indices(rng.bytes(4)))) == 3


def test_coded_scanning_costs_more_than_legacy_in_a_crowd():
    assert kinematics.crowd_clear(0) == 1.0
    for n in (50, 150, 300):
        primary_only = math.exp(-2 * n * kinematics.primary_packet_ms() / 1000 / 0.8)
        assert kinematics.crowd_clear(n) < primary_only                    # following AuxPtr is not free
        assert kinematics.crowd_clear(n, "1m") > kinematics.crowd_clear(n)


def test_simultaneous_sos_copies_collide_and_jitter_helps():
    independent = simulate.simulate_sos(forwarders=1, trials=20000)["first_try_loss_all"] ** 3
    together = simulate.simulate_sos(forwarders=3, jitter_s=0.0, trials=20000)["first_try_loss_all"]
    spread = simulate.simulate_sos(forwarders=3, trials=20000)["first_try_loss_all"]
    assert independent < spread < together


def test_capture_timing_halves_the_benefit_and_matches_brute_force():
    base = 0.0733
    optimistic = capture.loss_with_capture(base, timing=False)
    timed = capture.loss_with_capture(base)
    assert optimistic < timed < base
    q_o = capture.beat_probability(0.0) * (1 + capture.lock_s() / 0.1) / 2
    closed = 1 - math.exp(-2 * 0.038 * (1 - q_o))
    assert abs(closed - capture.monte_carlo(0.038, seconds=6000, seed=3)) < 0.01


def test_coverage_criteria():
    rows = {(r["exponent"], r["phy"]): r for r in sensitivity.coverage_table()}
    assert rows[(2.15, "1m")]["one_pole"] and not rows[(2.15, "1m")]["two_poles"]
    assert rows[(2.15, "coded")]["two_poles"]
    assert rows[(2.6, "coded")]["one_pole"] and not rows[(2.6, "coded")]["two_poles"]
    assert not rows[(2.6, "1m")]["one_pole"]
