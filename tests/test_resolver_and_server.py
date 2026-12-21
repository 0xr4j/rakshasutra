"""Server-side identity resolution (Algorithm 1) and the control room."""
from rakshasutra import simulate
from rakshasutra.edge import FPORT_ARRIVALS, FPORT_SOS
from rakshasutra.protocol import F_SOS, F_TETHER_LOST, HEADER_SOS, build_frame, parse_frame, rolling_id
from rakshasutra.resolver import DROP_AMBIGUOUS, DROP_FORGED_SOS, DROP_FRAME, OK, Registry, collision_probability
from rakshasutra.server import ControlRoom

KEY = bytes(range(16))


def registry():
    r = Registry()
    r.register("band-1", KEY, c_init=100, t_pair=0.0, family="f", role="band")
    return r


def test_expected_counter_follows_eq_6():
    r = registry()
    assert r.expected_counter("band-1", 0) == 100
    assert r.expected_counter("band-1", 899.9) == 100
    assert r.expected_counter("band-1", 900) == 101
    r.register("old", KEY, c_init=65535, t_pair=0.0)
    assert r.expected_counter("old", 900) == 0                 # wraps at 65536


def test_resolves_current_and_adjacent_slots_only():
    r = registry()
    t = 5 * 900 + 10                                           # slot 105
    for c, status in ((104, OK), (105, OK), (106, OK), (103, DROP_FRAME), (107, DROP_FRAME)):
        assert r.resolve(7, rolling_id(KEY, c), -60, t).status == status, c
    assert r.table_size() == 3
    assert r.stale_or_unknown[7] == 2


def test_replay_from_an_old_slot_is_dropped():
    r = registry()
    old = build_frame(KEY, 100)
    assert r.resolve_frame(1, old, -60, 10).status == OK
    assert r.resolve_frame(9, old, -60, 3 * 900 + 10).status == DROP_FRAME


def test_unknown_pseudonym_and_garbage_are_dropped():
    r = registry()
    assert r.resolve(1, b"\xde\xad\xbe\xef", 100, -60, 0, 0).status == DROP_FRAME
    assert r.resolve_frame(1, bytes(15), -60, 0).status == DROP_FRAME


def test_forged_sos_is_dropped_and_counted():
    r = registry()
    good = build_frame(KEY, 100, flags=F_SOS)
    assert r.resolve_frame(3, good, -60, 5).sos
    forged = bytearray(build_frame(KEY, 100))
    forged[2] |= HEADER_SOS                                    # set the SOS bit without the key
    res = r.resolve_frame(3, bytes(forged), -60, 5)
    assert res.status == DROP_FORGED_SOS and r.forged_sos[3] == 1


def test_location_arbitration_prefers_the_strongest_pole():
    r = registry()
    rid = rolling_id(KEY, 100)
    assert r.resolve(10, rid, -70, 1.0).location == 10
    assert r.resolve(11, rid, -55, 2.0).location == 11
    assert r.resolve(12, rid, -80, 3.0).location == 11          # weaker report inside the 15 s window
    assert r.resolve(12, rid, -80, 30.0).location == 12         # the strong one has expired


def test_pseudonym_clash_frames_are_separated_by_mic_and_tuples_dropped():
    r = Registry()
    r.register("a", KEY, 100, 0.0)
    r.register("b", bytes(16), 200, 0.0)
    r.refresh(0.0)
    rid = rolling_id(KEY, 100)
    r._table[rid].append(("b", 200))                           # force a clash
    assert r.resolve_frame(1, build_frame(KEY, 100, flags=F_SOS), -60, 0.0).uid == "a"
    assert r.resolve(1, rid, -60, 0.0).status == DROP_AMBIGUOUS
    assert r.ambiguous[1] == 1
    assert 0.05 < collision_probability(10000) < 0.2


def test_pairing_from_one_frame_finds_the_counter():
    r = Registry()
    tag = r.pair("band-9", KEY, build_frame(KEY, 4117), t_pair=0.0)
    assert tag.c_init == 4117
    assert r.pair("band-x", bytes(16), build_frame(KEY, 4117), t_pair=0.0) is None


def test_tuple_status_is_opened_at_the_server():
    r = registry()
    f = parse_frame(build_frame(KEY, 100, flags=F_TETHER_LOST))
    res = r.resolve(4, f.rolling_id, -60, 1.0, nonce=f.nonce, sealed=f.sealed[0])
    assert res.status == OK and res.flags == F_TETHER_LOST


def test_unregister_forgets_everything():
    r = registry()
    r.resolve(1, rolling_id(KEY, 100), -60, 0.0)
    r.unregister("band-1")
    assert r.table_size() == 0 and not r.location and not r.sightings
    assert r.resolve(1, rolling_id(KEY, 100), -60, 0.0).status == DROP_FRAME


def test_sos_bit_in_an_unsigned_arrival_tuple_raises_no_alarm():
    room = ControlRoom(registry())
    f = parse_frame(build_frame(KEY, 100, flags=F_SOS))
    tup = f.rolling_id + f.nonce + bytes([f.sealed[0], 60])     # an SOS frame's tuple, unsigned
    events = room.on_uplink(1.0, 20, FPORT_ARRIVALS, tup)
    assert [e.kind for e in events] == ["ARRIVED"]


def test_sos_uplink_raises_one_alarm_at_the_strongest_pole():
    room = ControlRoom(registry())
    sos = build_frame(KEY, 100, flags=F_SOS)
    room.on_uplink(1.0, 20, FPORT_SOS, sos + bytes([80]))
    room.on_uplink(1.1, 21, FPORT_SOS, sos + bytes([55]))
    room.on_uplink(1.2, 22, FPORT_SOS, sos + bytes([70]))
    alarms = [e for e in room.events if e.kind == "SOS"]
    assert len(alarms) == 1 and alarms[0].pole == 21


def test_family_walk_end_to_end():
    w = simulate.family_walk()
    room, kinds = w["room"], [e.kind for e in w["room"].events]
    assert "SEPARATION" in kinds and kinds.count("SOS") == 1
    early, sep = [e for e in room.events if e.kind == "SEPARATION"]
    assert early.time < next(e.time for e in room.events if e.kind == "REUNITED") < w["split_s"]
    sos = next(e for e in room.events if e.kind == "SOS")
    assert w["split_s"] < sep.time < w["split_s"] + 240        # flagged within four minutes of the split
    assert 0 <= sos.time - w["sos_s"] < 1.0                    # alarm within a second on this path
    child = room.trek.pole(room.registry.location["band-0421"][0])
    parent = room.trek.pole(room.registry.location["tag-0421"][0])
    assert child.segment == "sanjichhat" and parent.segment == "himkoti"
    assert not room.registry.forged_sos and not room.registry.stale_or_unknown
    assert all(len(toks) == 2 and all(len(t) == 8 for t in toks) for *_x, toks in room.wakes)
    # First a short false alert, then the real split and SOS.
    assert [(uid, toks[0][4]) for _t, uid, _p, toks in room.wakes] == 2 * [("band-0421", 2), ("tag-0421", 2)] + [("tag-0421", 3)]



def test_sos_far_from_the_last_sighting_is_raised_and_flagged():
    """A genuine SOS replayed at a distant pole passes the MIC; it must still alarm, but be marked suspect."""
    room = ControlRoom(registry())
    f = parse_frame(build_frame(KEY, 100))
    room.on_uplink(1.0, 20, FPORT_ARRIVALS, f.rolling_id + f.nonce + bytes([f.sealed[0], 60]))
    events = room.on_uplink(5.0, 200, FPORT_SOS, build_frame(KEY, 100, flags=F_SOS) + bytes([60]))
    kinds = [e.kind for e in events]
    assert "SOS" in kinds and "SUSPECT" in kinds
