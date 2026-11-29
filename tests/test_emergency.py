"""Emergencies: kinds sealed in the frame, the button patterns, the fall detector, dispatch and escalation."""
from rakshasutra import emergency as em
from rakshasutra import simulate
from rakshasutra.edge import FPORT_ARRIVALS, FPORT_SOS
from rakshasutra.protocol import (CMD_HELP_COMING, CMD_NOTIFY_PARENT, CMD_SEPARATION, F_SOS, ROLE_PARENT, build_frame,
                                  open_frame, parse_frame, verify_wake_token)
from rakshasutra.server import ControlRoom


def _room():
    reg, keys = simulate.demo_registry()
    return ControlRoom(reg), keys


def _seen(room, key, counter, pole, t, role=0):
    f = parse_frame(build_frame(key, counter, role=role))
    room.on_uplink(t, pole, FPORT_ARRIVALS, f.rolling_id + f.nonce + bytes([f.sealed[0], 60]))


def test_kind_is_sealed_and_old_frames_read_as_help():
    k = bytes(range(16))
    plain = build_frame(k, 9, flags=F_SOS)
    medical = build_frame(k, 9, flags=F_SOS, emergency=em.MEDICAL)
    assert plain == build_frame(k, 9, flags=F_SOS, emergency=em.HELP)          # version 5 frames are unchanged
    assert plain[2] == medical[2]                                               # the header says only "SOS"
    assert plain[9:11] != medical[9:11]                                         # the kind is inside the seal
    assert open_frame(k, plain, 9).emergency == em.HELP
    assert open_frame(k, medical, 9).emergency == em.MEDICAL
    assert open_frame(k, build_frame(k, 9, flags=F_SOS, emergency=em.FALL), 9).emergency == em.FALL
    assert open_frame(k, build_frame(k, 9, flags=F_SOS, emergency=3), 9) is None   # never sent by a band


def test_press_patterns():
    d = em.PressDecoder()
    assert d.decode([(0.0, 0.4), (1.0, 1.9)]) == []                             # taps and a short hold: nothing
    assert d.decode([(0.0, 2.5)]) == [(2.0, em.HELP)]
    assert d.decode([(0.0, 2.5), (4.0, 6.5)]) == [(2.0, em.HELP), (6.0, em.MEDICAL)]
    assert d.decode([(0.0, 2.5), (9.0, 11.5)]) == [(2.0, em.HELP), (11.0, em.HELP)]   # too late: a new HELP


def test_fall_detector_warns_then_raises_unless_cancelled_or_moving():
    still = [(5.0 + i * 0.1, 1.02) for i in range(1, 400)]
    fall = [(i * 0.1, 1.0) for i in range(50)] + [(5.0, 3.1)] + still
    fd = em.FallDetector()
    assert [w for _t, w in fd.run(fall)] == ["IMPACT", "WARN", "FALL_SOS"]
    assert fd.run(fall)[-1][0] - 5.0 >= fd.delay_s() - 0.11
    assert [w for _t, w in fd.run(fall, presses=[20.0])] == ["IMPACT", "WARN", "CANCELLED"]
    got_up = [(i * 0.1, 1.0) for i in range(50)] + [(5.0, 3.1)] + [(5.0 + i * 0.1, 1.6) for i in range(1, 100)]
    assert [w for _t, w in fd.run(got_up)] == ["IMPACT", "MOVED"]


def test_child_help_sends_the_nearest_guard_and_buzzes_the_parent_tag():
    room, keys = _room()
    _seen(room, keys["tag-0421"], 40, 150, 1.0, role=ROLE_PARENT)
    _seen(room, keys["band-0421"], 17, 160, 1.0)
    ev = room.on_uplink(10.0, 160, FPORT_SOS, build_frame(keys["band-0421"], 17, flags=F_SOS) + bytes([60]))
    kinds = [e.kind for e in ev]
    assert kinds[:3] == ["SOS", "DISPATCH", "NOTIFY_PARENT"]
    guard = room.dispatcher.posts[[p.name for p in room.dispatcher.posts].index(room.dispatcher.incidents[0].sent[0][1])]
    assert guard.kind == "guard"
    nearest = room.dispatcher.nearest(160, "guard")[0][1]
    assert guard == nearest
    notify = [w for w in room.wakes if w[1] == "tag-0421"]
    assert notify and all(tok[4] == CMD_NOTIFY_PARENT for tok in notify[-1][3])


def test_second_hold_upgrades_to_medical_and_adds_only_a_medical_team():
    room, keys = _room()
    _seen(room, keys["band-0421"], 17, 160, 1.0)
    k = keys["band-0421"]
    room.on_uplink(10.0, 160, FPORT_SOS, build_frame(k, 17, flags=F_SOS) + bytes([60]))
    room.on_uplink(14.0, 160, FPORT_SOS, build_frame(k, 17, flags=F_SOS, emergency=em.MEDICAL) + bytes([60]))
    inc = room.dispatcher.incidents[0]
    assert inc.kind == em.MEDICAL and len(room.dispatcher.incidents) == 1
    kinds = [p.kind for p in room.dispatcher.posts if p.name in {n for _t, n in inc.sent}]
    assert sorted(kinds) == ["guard", "medical"]


def test_parent_help_means_a_lost_child_and_guards_go_to_the_child():
    room, keys = _room()
    _seen(room, keys["band-0421"], 17, 160, 1.0)
    _seen(room, keys["tag-0421"], 40, 140, 1.0, role=ROLE_PARENT)
    room.on_uplink(20.0, 140, FPORT_SOS, build_frame(keys["tag-0421"], 40, flags=F_SOS, role=ROLE_PARENT) + bytes([60]))
    inc = room.dispatcher.incidents[0]
    assert inc.lost_child == "band-0421" and inc.target_pole == 160 and inc.name == "lost child"
    child_wakes = [w for w in room.wakes if w[1] == "band-0421" and w[3][0][4] == CMD_SEPARATION]
    assert child_wakes, "the child's band should be told to buzz"
    assert not [e for e in room.events if e.kind == "NOTIFY_PARENT"]          # the caller is the parent


def test_unanswered_incident_escalates_twice_then_stops_and_ack_tells_the_band():
    room, keys = _room()
    _seen(room, keys["band-0421"], 17, 160, 1.0)
    room.on_uplink(10.0, 160, FPORT_SOS, build_frame(keys["band-0421"], 17, flags=F_SOS) + bytes([60]))
    room.tick(69.0)
    assert not [e for e in room.events if e.kind == "ESCALATE"]
    room.tick(71.0)
    room.tick(131.0)
    room.tick(500.0)
    esc = [e for e in room.events if e.kind == "ESCALATE"]
    assert [round(e.time) for e in esc] == [70, 130] and "supervisor" in esc[1].detail
    inc = room.dispatcher.incidents[0]
    assert len(inc.sent) == 2                              # the first guard, then the next one
    room.acknowledge(inc.iid, 140.0, "guard sanjichhat 2")
    tokens = room.wakes[-1][3]
    k = keys["band-0421"]
    assert any(verify_wake_token(k, c, tok) for c in range(17, 19) for tok in tokens)
    assert tokens[0][4] == CMD_HELP_COMING
    room.close(inc.iid, 400.0, "reunited")
    assert room.events[-1].kind == "CLOSED"


def test_acknowledged_incident_does_not_escalate():
    room, keys = _room()
    _seen(room, keys["band-0421"], 17, 160, 1.0)
    room.on_uplink(10.0, 160, FPORT_SOS, build_frame(keys["band-0421"], 17, flags=F_SOS) + bytes([60]))
    room.acknowledge(1, 25.0, "guard")
    room.tick(400.0)
    assert not [e for e in room.events if e.kind == "ESCALATE"]


def test_response_time_is_mostly_walking_and_falls_with_post_spacing():
    r = em.simulate_response(trials=3000, seed=3)
    assert r["radio_median_s"] < 2.0
    assert r["guard"]["walk_share"] > 0.7                  # the radio is not where the time goes
    rows = em.spacing_sweep((500.0, 2000.0), trials=3000, seed=3)
    assert rows[0]["median_s"] < rows[1]["median_s"] and rows[0]["within_5min"] > rows[1]["within_5min"]
    assert r["fall_median_s"] - r["medical"]["median_s"] == em.FallDetector().delay_s()


def test_default_posts_cover_every_segment():
    from rakshasutra.trek import Trek
    t = Trek()
    posts = em.default_posts(t)
    segs = {t.pole(p.pole).segment for p in posts if p.kind == "guard"}
    assert segs == set(t.first)
    assert sum(p.kind == "medical" for p in posts) == 6


# ---------------------------------------------------------------- fifth review
def test_parent_beside_the_child_is_helped_themself_not_sent_to_the_child():
    room, keys = _room()
    _seen(room, keys["band-0421"], 17, 160, 1.0)
    _seen(room, keys["tag-0421"], 40, 160, 1.0, role=ROLE_PARENT)
    room.on_uplink(20.0, 160, FPORT_SOS, build_frame(keys["tag-0421"], 40, flags=F_SOS, role=ROLE_PARENT) + bytes([60]))
    inc = room.dispatcher.incidents[0]
    assert inc.lost_child is None and inc.target_pole == 160 and inc.name == "help"


def test_parent_who_reported_a_lost_child_and_then_needs_medical_gets_a_medical_team():
    room, keys = _room()
    _seen(room, keys["band-0421"], 17, 160, 1.0)
    _seen(room, keys["tag-0421"], 40, 140, 1.0, role=ROLE_PARENT)
    k = keys["tag-0421"]
    room.on_uplink(20.0, 140, FPORT_SOS, build_frame(k, 40, flags=F_SOS, role=ROLE_PARENT) + bytes([60]))
    room.on_uplink(24.0, 140, FPORT_SOS, build_frame(k, 40, flags=F_SOS, role=ROLE_PARENT, emergency=em.MEDICAL)
                   + bytes([60]))
    lost, med = room.dispatcher.incidents
    assert lost.lost_child == "band-0421" and lost.target_pole == 160
    assert med.kind == em.MEDICAL and med.target_pole == 140 and med.lost_child is None
    kinds = {p.kind for p in room.dispatcher.posts if p.name in {n for _t, n in med.sent}}
    assert kinds == {"guard", "medical"}


def test_a_repeated_sos_joins_the_open_incident():
    room, keys = _room()
    _seen(room, keys["band-0421"], 17, 160, 1.0)
    k = keys["band-0421"]
    room.on_uplink(10.0, 160, FPORT_SOS, build_frame(k, 17, flags=F_SOS) + bytes([60]))
    room.acknowledge(1, 20.0, "guard")
    room.on_uplink(200.0, 160, FPORT_SOS, build_frame(k, 17, flags=F_SOS) + bytes([60]))
    assert len(room.dispatcher.incidents) == 1
    assert [e.kind for e in room.events].count("DISPATCH") == 1


def test_parent_tag_never_located_is_reported_as_unreachable():
    room, keys = _room()
    _seen(room, keys["band-0421"], 17, 160, 1.0)
    room.on_uplink(10.0, 160, FPORT_SOS, build_frame(keys["band-0421"], 17, flags=F_SOS) + bytes([60]))
    note = next(e for e in room.events if e.kind == "NOTIFY_PARENT")
    assert "cannot be reached" in note.detail and not [w for w in room.wakes if w[1] == "tag-0421"]


def test_cli_builds_a_medical_frame_and_runs_the_response_study(capsys):
    import json
    from rakshasutra.cli import main
    assert main(["frame", "--key", "00" * 16, "--counter", "5", "--sos", "--kind", "medical", "--json"]) == 0
    f = json.loads(capsys.readouterr().out)
    assert f["kind"] == "medical" and f["sos"]
    assert main(["respond", "--trials", "500", "--guard-spacing", "500", "--json"]) == 0
    r = json.loads(capsys.readouterr().out)
    assert r["guard_spacing_m"] == 500 and r["guard"]["median_s"] > r["radio_median_s"]
