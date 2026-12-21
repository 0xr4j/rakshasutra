"""Monte Carlo checks of the formulas, and an end-to-end walk through the system.

Every function takes a seed and is deterministic for that seed. Results are simulation,
not measurement.
"""
from __future__ import annotations

import math

import numpy as np

from . import capacity, kinematics, linkbudget, lora
from .edge import FPORT_SOS, PoleEdgeFilter
from .params import P
from .protocol import F_SOS, ROLE_PARENT, build_frame
from .resolver import Registry
from .server import ControlRoom
from .trek import Trek


# ---------------------------------------------------------------- 1. one gateway cell on air
def _pole_reports(rng, poles, period, seconds, mean_items, sizes, jitter=(0.2, 1.5)):
    """Start times and payload sizes of a periodic per-pole report with a Poisson number of items."""
    starts, byts = [], []
    for _ in range(poles):
        t = rng.uniform(0, period)
        while t < seconds:
            at = t + rng.uniform(*jitter)
            for b in sizes(int(rng.poisson(mean_items))):
                starts.append(at)
                byts.append(b)
                at += lora.time_on_air(b) + 0.05          # a pole sends its own frames one after another
            t += period
    return starts, byts


def simulate_cell(architecture: str, tags: int, seconds: float = 1800.0, seed: int = 0,
                  poles: int | None = None, channels: int | None = None, departures: bool = True) -> dict:
    """Put every uplink of one gateway cell on air and count the frames that overlap on a channel.

    Poles run their real timers (15 s and 60 s periods with a random phase and the
    200-1500 ms jitter of Algorithm 2). A frame is lost if any other frame on the same
    channel overlaps it in time: no capture effect, as in the analytical model.
    """
    rng = np.random.default_rng(seed)
    poles = int(P["cell_poles"] if poles is None else poles)
    channels = int(P["lora_channels"] if channels is None else channels)
    limit, tb, db = P["lora_max_app_bytes"], P["arrival_tuple_bytes"], P["departure_bytes"]
    per_tag = capacity.arrival_rate_per_tag()               # a new pole, or a new pseudonym
    present, arrivals = tags / poles, tags * P["flush_seconds"] * per_tag / poles
    split = capacity._split
    streams = {}
    if architecture == "raw":
        n = rng.poisson(tags / P["raw_ping_seconds"] * seconds)
        streams["forwarded ping"] = (list(rng.uniform(0, seconds, n)), [P["raw_ping_bytes"]] * n)
    if architecture == "single":
        n = rng.poisson(tags * per_tag * seconds)
        streams["arrival"] = (list(rng.uniform(0, seconds, n)), [tb] * n)
    if architecture == "batch":
        streams["arrival batch"] = _pole_reports(rng, poles, P["flush_seconds"], seconds, arrivals,
                                                 lambda k: split(k, limit // tb, tb))
    if architecture in ("single", "batch"):
        streams["raw ID heartbeat"] = _pole_reports(rng, poles, P["heartbeat_seconds"], seconds, present,
                                                    lambda k: split(k, limit // db, db))
    if architecture == "rakshasutra":
        streams["arrival chunk"] = _pole_reports(rng, poles, P["flush_seconds"], seconds, arrivals,
                                                 lambda k: split(k, int(P["chunk_tags"]), tb))
        if departures:
            streams["departure list"] = _pole_reports(rng, poles, P["flush_seconds"], seconds, arrivals,
                                                      lambda k: split(k, int(P["departure_ids_per_frame"]), db))
        streams["Bloom heartbeat"] = _pole_reports(rng, poles, P["heartbeat_seconds"], seconds, present,
                                                   lambda k: [64] if k else [])
    names = list(streams)
    start = np.concatenate([np.asarray(streams[n][0], float) for n in names])
    size = np.concatenate([np.asarray(streams[n][1], float) for n in names])
    kind = np.concatenate([np.full(len(streams[n][0]), i) for i, n in enumerate(names)])
    toa_of = {b: lora.time_on_air(int(b)) for b in np.unique(size)}
    end = start + np.array([toa_of[b] for b in size])
    chan = rng.integers(0, channels, len(start))
    lost = np.zeros(len(start), bool)
    for c in range(channels):
        idx = np.where(chan == c)[0]
        idx = idx[np.argsort(start[idx], kind="stable")]
        s, e = start[idx], end[idx]
        prev_end = np.concatenate([[-np.inf], np.maximum.accumulate(e)[:-1]])
        next_start = np.concatenate([s[1:], [np.inf]])
        lost[idx] = (s < prev_end) | (next_start < e)
    keep = (start > 30) & (start < seconds - 30)                 # ignore edge effects
    out = dict(architecture=architecture, tags=tags, seconds=seconds, frames=int(keep.sum()),
               load=float((end - start)[keep].sum() / (seconds - 60) / channels),
               loss=float(lost[keep].mean()), by_stream={})
    for i, n in enumerate(names):
        m = keep & (kind == i)
        if m.any():
            out["by_stream"][n] = dict(frames=int(m.sum()), loss=float(lost[m].mean()))
    return out


# ---------------------------------------------------------------- 2. the band-to-band tether
def simulate_tether(window_s: float | None = None, phy: str = "coded", hours: float = 14.0, seed: int = 0,
                    distance_m: float = 2.0) -> dict:
    """A parent tag scanning for a child band that never leaves its side: how often does it cry wolf?"""
    rng = np.random.default_rng(seed)
    w = P["tether_scan_window_s"] if window_s is None else window_s
    pkt = kinematics.primary_packet_ms(phy) / 1000.0
    sens = P["ble_sens_1m_dbm"] if phy == "1m" else P["ble_sens_coded_dbm"]
    p_signal = linkbudget.delivery_probability(linkbudget.ble_margin_db(distance_m, sens))
    total = hours * 3600.0
    n_adv = int(total / P["adv_interval_s"]) + 2
    adv = np.cumsum(P["adv_interval_s"] + rng.uniform(0, P["adv_delay_max_s"], n_adv)) - rng.uniform(0, 0.8)
    scans = np.arange(0.0, total, P["tether_scan_period_s"]) + rng.uniform(0, P["tether_scan_period_s"])
    first = np.searchsorted(adv, scans)                          # first packet starting inside the window
    heard = np.zeros(len(scans), bool)
    for k in range(2):                                           # a long window can hold more than one packet
        j = np.minimum(first + k, n_adv - 1)
        heard |= (adv[j] >= scans) & (adv[j] + pkt <= scans + w) & (rng.random(len(scans)) < p_signal)
    misses, alarms, run, alarmed = int(P["tether_misses"]), 0, 0, 0
    for h in heard:
        run = 0 if h else run + 1
        alarms += run == misses                                  # the buzzer starts
        alarmed += run >= misses                                 # and stays on until the band is heard again
    return dict(window_ms=w * 1000.0, phy=phy, hours=hours, scans=len(scans), hit_rate=float(heard.mean()),
                false_alarms=alarms, false_alarms_per_hour=alarms / hours, time_in_alarm=alarmed / len(scans),
                scan_current_ua=kinematics.parent_tag_scan_ua(w))


# ---------------------------------------------------------------- 3. passengers in electric vehicles
def simulate_ev(hits_required: int = 1, adv_interval_s: float | None = None, crowd: int = 0, phy: str = "coded",
                passes: int = 20000, seed: int = 0, speed_mps: float | None = None) -> dict:
    """Drive a wearable past a pole many times and count how often the pole reports it."""
    rng = np.random.default_rng(seed)
    adv = P["adv_interval_s"] if adv_interval_s is None else adv_interval_s
    v = P["ev_mps"] if speed_mps is None else speed_mps
    half = P["core_zone_m"] / 2
    sens = P["ble_sens_1m_dbm"] if phy == "1m" else P["ble_sens_coded_dbm"]
    clear = kinematics.crowd_clear(crowd, phy, adv)
    captured = 0
    for _ in range(passes):
        t = rng.uniform(0, adv)
        hits = 0
        while t < 2 * half / v:
            d = max(abs(-half + v * t), 1.0)
            p = linkbudget.delivery_probability(linkbudget.ble_margin_db(math.hypot(d, 3.0), sens)) * clear
            hits += rng.random() < p
            t += adv + rng.uniform(0, P["adv_delay_max_s"])
        captured += hits >= hits_required
    return dict(hits_required=hits_required, adv_interval_s=adv, crowd=crowd, passes=passes,
                capture=captured / passes)


# ---------------------------------------------------------------- 4. how long an SOS takes
def simulate_sos(tags: int = 3000, crowd: int = 50, trials: int = 20000, seed: int = 0,
                 architecture: str = "rakshasutra", fiber: bool = False, forwarders: int = 1,
                 jitter_s: float | None = None, samples: bool = False, reserved: bool = False,
                 retry_jitter_s: float = 0.0) -> dict:
    """Seconds from pressing the button to the control-room alarm. With `samples`, also every delivered time.

    Button, next 200 ms advertisement, decode at the pole, confirmed LoRa uplink at SF7,
    and if no acknowledgement a repeat at SF9 after `lorawan_retry_s` (up to 7 repeats).
    Background traffic is the cell load for `tags` wearables; the repeat at SF9 is treated
    as colliding with SF7 traffic too, which is pessimistic. A fibre pole skips LoRa.

    `forwarders` is the number of poles that hear the SOS and forward it. They all hear the
    same advertisement at the same moment, so their copies are not independent: each pole,
    even a lone one, waits a random 0 to `jitter_s` (the pole's forwarding delay) and picks a random channel,
    and two copies on one channel that overlap in time destroy each other. Each copy must
    also survive the background traffic. The alarm is delivered by the first copy that
    survives; a pole whose copy is lost repeats it at SF9. With `jitter_s=0` all copies
    start together. The default of one pole is the case reported first in the paper; the
    end-to-end walk saw seven.

    Acknowledgements are not modelled: the server has the alarm as soon as one copy arrives,
    so a lost acknowledgement costs a redundant repeat, not delay.

    With `reserved`, SOS uplinks have `sos_reserved_channel` channels to themselves: no routine traffic collides with
    them (other alarms are rare enough to ignore), but every copy of one alarm is on that channel, so copies from
    several poles rely on the forwarding wait to stay apart. Routine traffic keeps the other channels.
    `retry_jitter_s` adds a fresh random wait to every repeat; without it, copies that collided once keep the same
    spacing and collide again on every repeat, which on one channel can lose an alarm altogether.
    """
    rng = np.random.default_rng(seed)
    cell = capacity.cell_load(architecture, tags)
    rate = sum(s.frames_per_s for s in cell.streams)
    air = sum(s.airtime_per_s for s in cell.streams)
    m = int(P["lora_channels"])
    jitter = P["sos_forward_jitter_s"] if jitter_s is None else jitter_s
    toa7, toa9 = lora.time_on_air(15, sf=7), lora.time_on_air(15, sf=9)
    loss7 = 1 - math.exp(-(rate * toa7 + air) / m)
    loss9 = 1 - math.exp(-(rate * toa9 + air) / m)
    if reserved:
        loss7 = loss9 = 0.0
        m = int(P["sos_reserved_channel"])
    p_ble = kinematics.ble_frame_success(10.0, crowd, adv_interval_s=P["adv_interval_s"])
    heard = rng.uniform(0, P["adv_interval_sos_s"], trials)
    heard += (rng.geometric(p_ble, trials) - 1) * P["adv_interval_sos_s"]
    k = max(1, int(forwarders))
    if fiber:
        t = heard.copy()
        first_all = 0.0
    else:
        # per trial and per copy: when it starts and whether it got through, attempt by attempt
        start = heard[:, None] + rng.uniform(0, jitter, (trials, k))   # every pole waits, also when it is alone
        arrival = np.full(trials, np.inf)
        pending = np.ones((trials, k), bool)
        first_all = None
        for attempt in range(8):
            toa, loss = (toa7, loss7) if attempt == 0 else (toa9, loss9)
            chan = rng.integers(0, m, (trials, k))
            ok = pending & (rng.random((trials, k)) >= loss)
            for i in range(k):                      # a copy is lost if another pending copy overlaps it on its channel
                for j in range(k):
                    if i != j:
                        clash = pending[:, j] & (chan[:, i] == chan[:, j]) & (np.abs(start[:, i] - start[:, j]) < toa)
                        ok[:, i] &= ~clash
            done = np.where(ok, start + toa, np.inf).min(axis=1)
            arrival = np.minimum(arrival, done)
            if first_all is None:
                first_all = float(np.isinf(done).mean())
            pending &= ~ok
            pending &= np.isinf(arrival)[:, None]   # once the server has it, nobody needs to repeat
            start = start + toa + P["lorawan_retry_s"]
            if retry_jitter_s > 0:                  # drawn only when used, so the default random stream is unchanged
                start = start + rng.uniform(0, retry_jitter_s, (trials, k))
        t = arrival
    delivered = np.isfinite(t)
    t = t[delivered] + P["backhaul_s"]
    def within(seconds):
        return float(np.count_nonzero(t <= seconds) / trials)

    w4 = within(4)
    quantiles = np.percentile(t, [50, 95, 99]) if t.size else [None] * 3
    extra = dict(samples=t) if samples else {}
    return dict(**extra, tags=tags, crowd=crowd, fiber=fiber, forwarders=forwarders, jitter_s=jitter,
                first_try_loss=0.0 if fiber else loss7, retry_loss=loss9,
                first_try_loss_all=0.0 if fiber else first_all,
                within_4s_ci95=1.96 * math.sqrt(w4 * (1 - w4) / trials),
                delivered=float(delivered.mean()), undelivered=float((~delivered).mean()),
                median_s=quantiles[0], p95_s=quantiles[1], p99_s=quantiles[2],
                within_1s=within(1), within_4s=w4, within_5s=within(5), within_10s=within(10),
                within_30s=within(30),
                toa_sf7_ms=toa7 * 1000, toa_sf9_ms=toa9 * 1000)


# ---------------------------------------------------------------- 5. a family, end to end
DEMO_MASTER = bytes.fromhex("000102030405060708090a0b0c0d0e0f")   # public demonstration key, never a real one
DEMO_SALT = b"rakshasutra-demo"


def demo_registry(t_pair: float = 0.0) -> tuple[Registry, dict]:
    """A registry with one demonstration family: a child's band and a parent's tag."""
    from .protocol import derive_tag_key
    reg, keys = Registry(), {}
    for uid, role, c0 in (("band-0421", "band", 17), ("tag-0421", "parent", 40)):
        keys[uid] = derive_tag_key(DEMO_MASTER, uid.encode(), DEMO_SALT)
        reg.register(uid, keys[uid], c0, t_pair, family="family-0421", role=role)
    return reg, keys


def family_walk(seed: int = 7, uplink_loss: float = 0.12, crowd: int = 30, confirm_s: float = 0.0,
                sos_delay_s: float | None = 150.0, outages=()) -> dict:
    """A parent and child reach the Adhkuwari junction together and leave by different branches.

    Both walk at 1.25 m/s. After the hub the parent continues on the Himkoti track and the
    child on the Sanjichhat track. The child presses SOS after sos_delay_s unless None. Outages are (pole, start, end). Every
    advertisement is a real signed frame; poles run the real edge filter; each LoRa
    unconfirmed uplink from a non-fibre pole is dropped with probability `uplink_loss`.

    Returns the uplink log the server received and the control room that processed it.
    """
    rng = np.random.default_rng(seed)
    trek = Trek()
    registry, keys = demo_registry()
    room = ControlRoom(registry, trek, separation_confirm_s=confirm_s)
    filters = {p.pid: PoleEdgeFilter(p.hits_required, p.rssi_gate_dbm) for p in trek.poles}
    v = P["walk_mps"]
    start = trek.last["old-track"] - 3
    shared = list(range(start, trek.last["old-track"] + 1)) + \
        list(range(trek.first["adhkuwari"], trek.last["adhkuwari"] + 1))
    routes = {"band-0421": shared + list(range(trek.first["sanjichhat"], trek.first["sanjichhat"] + 12)),
              "tag-0421": shared + list(range(trek.first["himkoti"], trek.first["himkoti"] + 12))}
    along = {}                                                # uid -> distance of each route pole from the start
    for uid, route in routes.items():
        cum = [0.0]
        for a, b in zip(route, route[1:]):
            cum.append(cum[-1] + trek.edges[a][b])
        along[uid] = cum
    split_m = along["band-0421"][len(shared) - 1]
    duration = split_m / v + 420.0
    sos_at = None if sos_delay_s is None else split_m / v + sos_delay_s
    nearby = sorted(set(routes["band-0421"]) | set(routes["tag-0421"]))
    crowd_ok = kinematics.crowd_clear(crowd)
    from_pole = {pid: trek.distances_from(pid) for pid in nearby}

    def track_distance(uid, t, pole):
        """Distance along the track from where `uid` is at time t to `pole`."""
        s, route, cum = v * t, routes[uid], along[uid]
        i = max(0, min(len(cum) - 2, int(np.searchsorted(cum, s)) - 1))
        return min(abs(s - cum[i]) + from_pole[route[i]][pole], abs(cum[i + 1] - s) + from_pole[route[i + 1]][pole])

    counters = {u: registry.tags[u].c_init for u in keys}
    log, next_adv = [], {u: rng.uniform(0, 0.8) for u in keys}
    next_flush = {pid: rng.uniform(0, 15) for pid in nearby}
    next_beat = {pid: rng.uniform(0, 60) for pid in nearby}

    # Independent streams prevent an extra radio delivery from changing the walk.
    radio, timing, loss, timers, wait = [np.random.default_rng(s)
                                        for s in np.random.SeedSequence(seed).spawn(5)]
    frames = {}  # repeated advertisements in this demo have identical inputs within a slot
    deliveries = []

    def send(t, pid, up):
        if any(pid == p and start <= t < end for p, start, end in outages):
            return
        if trek.pole(pid).fiber or up.confirmed or loss.random() >= uplink_loss:
            deliveries.append((t, pid, up))

    t = 0.0
    while t < duration:
        uid = min(next_adv, key=next_adv.get)
        t = next_adv[uid]
        for pid in nearby:                                    # poles run their timers up to now
            while next_flush[pid] <= t:
                for up in filters[pid].flush(next_flush[pid]):
                    send(next_flush[pid] + timers.uniform(0.2, 1.5), pid, up)
                next_flush[pid] += 15.0
            while next_beat[pid] <= t:
                up = filters[pid].heartbeat()
                if up:
                    send(next_beat[pid], pid, up)
                next_beat[pid] += 60.0
        sos = sos_at is not None and uid == "band-0421" and sos_at <= t < sos_at + 20
        c = (counters[uid] + int(t // 900)) & 0xFFFF
        cache_key = (uid, c, sos)
        if cache_key not in frames:
            frames[cache_key] = build_frame(keys[uid], c, flags=F_SOS if sos else 0,
                                            battery_volts=2.98, role=ROLE_PARENT if uid.startswith("tag") else 0)
        frame = frames[cache_key]
        for pid in nearby:
            d = math.hypot(track_distance(uid, t, pid), 3.0)
            if d > 250:
                continue
            rssi = linkbudget.ble_rx_dbm(d) + radio.normal(0, P["ble_sigma_db"])
            if rssi < P["ble_sens_coded_dbm"] or radio.random() > crowd_ok:
                continue
            up = filters[pid].on_advertisement(frame, rssi, t)
            if up is not None and up.fport == FPORT_SOS:
                send(t + wait.uniform(0, P["sos_forward_jitter_s"]) + lora.time_on_air(15), pid, up)
        next_adv[uid] = t + (0.2 if sos else 0.8) + timing.uniform(0, 0.01)
    # No server feedback to the walk. A stable, sorted delivery queue suffices.
    for t, pid, up in sorted(deliveries, key=lambda delivery: delivery[0]):
        t = round(t, 6)
        log.append(dict(time_s=t, pole=pid, fport=up.fport, payload=up.payload.hex()))
        room.on_uplink(t, pid, up.fport, up.payload)
    return dict(log=log, room=room, registry=registry, keys=keys, trek=trek, split_s=split_m / v, sos_s=sos_at,
                routes=routes, along=along, duration_s=duration)
