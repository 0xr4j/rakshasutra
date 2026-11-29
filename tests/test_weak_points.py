"""The weak points closed in revision 4.2: listening in step, the SOS channel study, signed sightings, deletion."""
from rakshasutra import capacity, kinematics, simulate, sync
from rakshasutra.edge import FPORT_SIGNED, PoleEdgeFilter, decode_signed
from rakshasutra.params import P
from rakshasutra.protocol import F_SOS, build_frame
from rakshasutra.server import ControlRoom


# ---------------------------------------------------------------- listening in step
def test_synchronised_tether_is_cheap_and_quiet_where_the_blind_one_was_neither():
    assert kinematics.tether_false_alarm() > 0.9                     # the blind 5 ms scan: almost always in alarm
    assert sync.tether_tag_ua() < 2.0                                # vs hundreds of microamps for a window that cannot miss
    assert sync.tether_false_alarm_per_hour(2.0, 150) < 0.01
    mc = sync.simulate_tether_sync(hours=300, crowd=150, seed=1)
    assert mc["alarms_per_hour"] < 0.02 and abs(mc["tag_ua"] - sync.tether_tag_ua()) < 0.2
    assert sync.tether_alarm_delay_s() == P["sync_interval_s"] * P["tether_misses"]


def test_window_widens_with_time_since_the_last_packet():
    assert sync.sync_window_ms(missed=3) > sync.sync_window_ms(missed=0) > sync.sync_packet_ms()


def test_commands_by_connection_reach_the_band_in_seconds_at_no_battery_cost():
    r = sync.simulate_command(trials=8000, seed=2)
    assert r["median_s"] < 3.0 and r["within_5s"] > 0.95
    b = sync.band_active_ua()
    assert sync.band_listen_ua() < sync.blind_scan_ua()              # listening after adverts replaces the blind scan
    assert abs(b["warm_after"] - b["warm_before"]) / b["warm_before"] < 0.02


# ---------------------------------------------------------------- the SOS channel
def test_one_reserved_channel_helps_a_lone_pole_but_traps_several():
    lone = simulate.simulate_sos(trials=6000, seed=6, forwarders=1, reserved=True, retry_jitter_s=1.0)
    assert lone["within_4s"] == 1.0
    trapped = simulate.simulate_sos(trials=6000, seed=6, forwarders=7, reserved=True)
    assert trapped["delivered"] < 0.5                                # same channel, same spacing: copies collide forever


def test_two_reserved_channels_with_a_longer_wait_keep_multi_pole_alarms_fast():
    old = P["sos_reserved_channel"]
    try:
        P["sos_reserved_channel"] = 2
        for k in (1, 3, 7):
            r = simulate.simulate_sos(trials=6000, seed=6, forwarders=k, reserved=True, jitter_s=0.5,
                                      retry_jitter_s=1.0, samples=True)
            assert (r["samples"] <= 4.0).sum() / 6000 > 0.96
    finally:
        P["sos_reserved_channel"] = old
    shared = capacity.cell_load("rakshasutra", 3000, departures=False).loss
    assert capacity.cell_load("rakshasutra", 3000, channels=6, departures=False).loss > shared   # the price


# ---------------------------------------------------------------- signed sightings
def _room():
    reg, keys = simulate.demo_registry()
    return ControlRoom(reg), keys


def test_signed_sightings_verify_and_a_flipped_bit_is_dropped():
    room, keys = _room()
    f = PoleEdgeFilter(1, -75.0, signed=True)
    f.on_advertisement(build_frame(keys["band-0421"], 17), -60.0, 1.0)
    up = f.flush(15.0)[0]
    assert up.fport == FPORT_SIGNED and len(up.payload) == P["signed_tuple_bytes"]
    assert decode_signed(up.payload)[0]["frame"] == build_frame(keys["band-0421"], 17)
    assert [e.kind for e in room.on_uplink(16.0, 130, up.fport, up.payload)] == ["ARRIVED"]
    bad = bytearray(up.payload)
    bad[8] ^= 0x01                                                   # one sealed bit flipped on air
    assert [e.kind for e in room.on_uplink(17.0, 131, FPORT_SIGNED, bytes(bad))] == ["DROPPED"]


def test_a_signed_sighting_never_raises_an_alarm():
    room, keys = _room()
    f = PoleEdgeFilter(1, -75.0, signed=True)
    f.on_advertisement(build_frame(keys["band-0421"], 17, flags=F_SOS), -60.0, 1.0)
    sighting = f.flush(15.0)[0]
    kinds = [e.kind for e in room.on_uplink(16.0, 130, sighting.fport, sighting.payload)]
    assert "SOS" not in kinds and "FORGED_SOS" not in kinds and "ARRIVED" in kinds


def test_signed_sightings_cost_capacity():
    assert capacity.cell_load("rakshasutra-signed", 3000, departures=False).loss > \
        capacity.cell_load("rakshasutra", 3000, departures=False).loss


# ---------------------------------------------------------------- deletion
def test_a_returned_band_is_forgotten_after_the_retention_period():
    room, keys = _room()
    from rakshasutra.edge import FPORT_SOS
    room.on_uplink(1.0, 160, FPORT_SOS, build_frame(keys["band-0421"], 17, flags=F_SOS) + bytes([60]))
    assert "band-0421" in room.track
    room.return_band("band-0421", 100.0)
    assert room.purge(100.0 + 3600.0) == 0 and "band-0421" in room.track     # kept within 72 h
    assert room.purge(100.0 + P["retention_s"]) == 1
    assert "band-0421" not in room.track and "band-0421" not in room.last_sos
    assert all(e.uid != "band-0421" and "band-0421" not in e.detail for e in room.events)
    assert "band-0421" not in room.registry.tags
