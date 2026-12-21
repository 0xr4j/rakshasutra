"""Listening in step: the fix for the tether and for every command sent to a band.

The weakness. A band and a parent tag that listen blind, for 5 ms every few seconds, almost never catch a packet
whose timing they do not know: the tether is in false alarm most of the time, and a wake token (a buzz, "help is
coming") waits a median of about 16 s (`generated/make_numbers.wake`).

Two Bluetooth 5 mechanisms remove the blindness. Neither needs a new radio standard.

1. **Tether by periodic advertising.** The child's band adds a periodic advertising train: one short AUX_SYNC_IND
   every `sync_interval_s`, at a fixed interval with no random delay (periodic advertising has none). At pairing,
   with band and tag side by side, the tag synchronises to the train once. From then on it wakes only for each
   packet, for a window that is the packet plus the two clocks' possible drift since the last packet it heard.
   A missed packet widens the next window; `tether_misses` in a row raise the tag's own alarm, with no network.

2. **Commands by connection.** The band's advertising becomes connectable. After each advertising event it listens
   briefly for a connection request, which is how every Bluetooth peripheral works. A pole that holds a command
   for the band (the server tells the poles around it which Rolling_ID to answer) connects as soon as it hears the
   band and writes the 8-byte signed token. The band's blind 5 ms scan every 4 s is no longer needed.
   Privacy: a listener could see a pole connect to a band and learn that this band is being paged. Poles therefore
   also connect to randomly chosen bands at a low rate and write dummy tokens, which the band rejects by their MIC.
   A stranger can also connect; the band drops any connection that does not deliver a valid token in its first
   event, and accepts at most one connection per `conn_rate_limit_s`.

What is assumed: how long the band's receiver stays on after an advertising event when nobody connects
(`conn_listen_ms`), the delay before a pole has the command (`command_downlink_s`), and that the chosen radio chip
and its stack support periodic advertising and connectable extended advertising on the Coded PHY (to be confirmed).
"""
from __future__ import annotations

import math

import numpy as np

from . import kinematics, linkbudget, power
from .params import P


# ---------------------------------------------------------------- packet lengths on the LE Coded PHY, S=8
def coded_packet_ms(pdu_bytes: int) -> float:
    """Preamble 80 us, access address 256, CI 16, TERM1 24, then (PDU, CRC, TERM2) at 8 us per bit."""
    return (376 + (pdu_bytes * 8 + 24 + 3) * 8) / 1000.0


def sync_packet_ms() -> float:
    """An AUX_SYNC_IND with no data: header (2), extended-header length and flags (2)."""
    return coded_packet_ms(4)


# ---------------------------------------------------------------- 1. the tether
def sync_window_ms(interval_s: float | None = None, missed: int = 0) -> float:
    """Listening window for the next periodic packet: the packet plus both clocks' drift since the last one heard."""
    t = (P["sync_interval_s"] if interval_s is None else interval_s) * (missed + 1)
    widening = 2 * (2 * P["crystal_ppm"] * 1e-6 * t * 1000.0 + P["sync_jitter_us"] / 1000.0)   # both sides
    return sync_packet_ms() + widening


def tether_tag_ua(interval_s: float | None = None) -> float:
    """Mean current of the parent tag's synchronised listening, with every packet heard."""
    t = P["sync_interval_s"] if interval_s is None else interval_s
    return P["i_rx_ma"] * 1000.0 * sync_window_ms(t) / (t * 1000.0)


def tether_band_ua(interval_s: float | None = None) -> float:
    """What the periodic train costs the child's band: one short transmission per interval."""
    t = P["sync_interval_s"] if interval_s is None else interval_s
    return P["i_tx_ma"] * 1000.0 * sync_packet_ms() / (t * 1000.0)


def sync_packet_success(distance_m: float = 2.0, crowd: int = 150) -> float:
    """Chance the tag decodes one periodic packet: signal at that distance, and no other wearable's secondary-channel
    packet overlapping it (the AUX_SYNC_IND travels on one of 37 secondary channels, like an AUX_ADV_IND)."""
    signal = linkbudget.delivery_probability(linkbudget.ble_margin_db(distance_m, P["ble_sens_coded_dbm"]))
    rate = crowd / P["adv_interval_s"]
    busy = kinematics.aux_packet_ms() + sync_packet_ms()
    return signal * math.exp(-2.0 * rate * busy / 1000.0 / P["ble_secondary_channels"])


def tether_false_alarm_per_hour(distance_m: float = 2.0, crowd: int = 150, interval_s: float | None = None) -> float:
    """Expected false alarms per hour with the child beside the parent: `tether_misses` packets missed in a row."""
    t = P["sync_interval_s"] if interval_s is None else interval_s
    q = 1.0 - sync_packet_success(distance_m, crowd)
    return (3600.0 / t) * (1.0 - q) * q ** P["tether_misses"]


def tether_alarm_delay_s(interval_s: float | None = None) -> float:
    """From the last packet heard (the child out of range) to the tag's alarm."""
    return (P["sync_interval_s"] if interval_s is None else interval_s) * P["tether_misses"]


def burst_alarm_rate(repeat_miss: float, distance_m=2.0, crowd=150):
    """Stationary two-state loss process. Keep marginal misses fixed, vary P(miss | miss)."""
    q = 1 - sync_packet_success(distance_m, crowd)
    if not 0 <= repeat_miss < 1 or q * (1 - repeat_miss) > 1 - q:
        raise ValueError("Infeasible transition probability")
    return 3600 / P["sync_interval_s"] * q * (1 - repeat_miss) * repeat_miss ** (P["tether_misses"] - 1)


def simulate_tether_sync(hours: float = 200.0, crowd: int = 150, seed: int = 0, interval_s: float | None = None) -> dict:
    """Monte Carlo of the synchronised tether with the child beside the parent: false alarms and current, counting the
    wider windows after misses."""
    rng = np.random.default_rng(seed)
    t = P["sync_interval_s"] if interval_s is None else interval_s
    n = int(hours * 3600 / t)
    heard = rng.random(n) < sync_packet_success(2.0, crowd)
    missed, run, alarms, on_ms = 0, 0, 0, 0.0
    for h in heard:
        on_ms += sync_window_ms(t, missed)
        if h:
            missed = run = 0
        else:
            missed += 1
            run += 1
            if run == P["tether_misses"]:
                alarms += 1
    return dict(hours=hours, alarms=alarms, alarms_per_hour=alarms / hours,
                tag_ua=P["i_rx_ma"] * 1000.0 * on_ms / (n * t * 1000.0), interval_s=t)


# ---------------------------------------------------------------- 2. commands by connection
def band_listen_ua() -> float:
    """What listening for a connection after every advertising event costs the band."""
    return P["i_rx_ma"] * 1000.0 * P["conn_listen_ms"] / (P["adv_interval_s"] * 1000.0)


def blind_scan_ua() -> float:
    """The blind scan it replaces: 5 ms every 4 s."""
    return P["i_rx_ma"] * 1000.0 * P["t_scan_ms"] / P["scan_period_ms"]


def connect_success(distance_m: float = 20.0, crowd: int = 150) -> float:
    """Chance one advertising event gives the pole a connection: it decodes the advertisement, and its connection
    request (an AUX_CONNECT_REQ, about 34 bytes, on the secondary channel) is not overlapped by the crowd."""
    rate = crowd / P["adv_interval_s"]
    vulnerable_ms = coded_packet_ms(34) + kinematics.aux_packet_ms()     # unequal packets: either may start first
    return kinematics.ble_frame_success(distance_m, crowd) * math.exp(
        -rate * vulnerable_ms / 1000.0 / P["ble_secondary_channels"])


def simulate_command(trials: int = 20000, crowd: int = 150, distance_m: float = 20.0, poles: int = 2,
                     seed: int = 0) -> dict:
    """Seconds from the server's decision to the band holding the token.

    The command reaches the poles after `command_downlink_s`; from then each advertising event of the band (every
    0.8 s plus up to 10 ms) is a chance for each of `poles` poles that hear it to connect; the connection and the
    write take one more connection interval."""
    rng = np.random.default_rng(seed)
    p_event = 1.0 - (1.0 - connect_success(distance_m, crowd)) ** poles
    first = rng.uniform(0, P["adv_interval_s"], trials)                    # phase of the band's next event
    k = rng.geometric(p_event, trials) - 1                                  # events missed before one succeeds
    gaps = k * P["adv_interval_s"] + rng.uniform(0, P["adv_delay_max_s"], trials) * (k + 1)
    t = P["command_downlink_s"] + first + gaps + P["conn_interval_ms"] / 1000.0 * 2
    return dict(p_event=p_event, median_s=float(np.median(t)), p95_s=float(np.percentile(t, 95)),
                within_5s=float((t <= 5.0).mean()))


def band_active_ua(phy: str = "coded") -> dict:
    """The band's mean current on the trek before and after the change, and battery life at 25 C and -5 C."""
    tx = power.adv_event_ms(phy)
    before = power.active_current_ua(tx_ms=tx)
    after = before - blind_scan_ua() + band_listen_ua() + tether_band_ua()

    def months(ua, cold):
        hours = P["active_hours"]
        cap = P["battery_mah"] * (1 - P["battery_cold_derate"] if cold else 1.0)
        return cap * 1000.0 / (hours * ua + (24 - hours) * P["i_rack_ua"]) / power.DAYS_PER_MONTH
    return dict(before_ua=before, after_ua=after, warm_before=months(before, False), warm_after=months(after, False),
                cold_before=months(before, True), cold_after=months(after, True))
