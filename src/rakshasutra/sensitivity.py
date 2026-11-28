"""How far the headline results move when the unmeasured values move.

Added in response to the external review of WP-01 revision 2, which asked which conclusions
survive across the plausible range of the propagation parameters, how much a neighbouring
cell's traffic costs, and how several poles forwarding one SOS change its delay.

Every range below is an assumption chosen to bracket plausible values, not a measurement.
The low and high values are listed in SPREAD so that a reader can disagree with them.
"""
from __future__ import annotations

import math
from statistics import NormalDist

from . import capacity, lora
from .params import P

_N = NormalDist()

# Plausible low and high values for each unmeasured Bluetooth parameter (ASSUMED, see module note).
SPREAD = {
    "ble_exponent": (1.8, 2.6, "path-loss exponent under the roof"),
    "ble_body_db": (8.0, 16.0, "body loss, dB (the paper's own 8 to 16 dB)"),
    "ble_sigma_db": (3.0, 6.0, "shadowing standard deviation, dB"),
    "ble_tx_dbm": (4.0, 8.0, "wearable transmit power, dBm (+4 if the nRF52811 is kept)"),
    "ble_sens_coded_dbm": (-100.0, -106.0, "Coded PHY sensitivity, dBm"),
}


def coded_range_m(**over) -> float:
    """Coded PHY distance at which 98% of frames clear the sensitivity (Eq. 2), with any parameter overridden."""
    v = {k: over.get(k, P[k]) for k in ("ble_exponent", "ble_body_db", "ble_sigma_db", "ble_tx_dbm",
                                         "ble_sens_coded_dbm")}
    fade = _N.inv_cdf(P["pdr_target"]) * v["ble_sigma_db"]
    budget = (v["ble_tx_dbm"] + P["ble_antenna_gain_db"] - P["ble_pl0_db"] - v["ble_body_db"]
              - v["ble_sens_coded_dbm"] - fade)
    return 10 ** (budget / (10 * v["ble_exponent"]))


def range_tornado() -> list[dict]:
    """One row per parameter: the 98% Coded PHY range at its low and high value, all others at the design value."""
    rows = []
    for key, (lo, hi, label) in SPREAD.items():
        rows.append(dict(parameter=key, label=label, design=P[key], low=lo, high=hi,
                         range_low_m=coded_range_m(**{key: lo}), range_high_m=coded_range_m(**{key: hi})))
    return sorted(rows, key=lambda r: -abs(r["range_high_m"] - r["range_low_m"]))


def worst_case_range_m() -> float:
    """Every Bluetooth parameter at its unfavourable end at once."""
    worst = {}
    for key, (lo, hi, _label) in SPREAD.items():
        worst[key] = min((lo, hi), key=lambda x: coded_range_m(**{key: x}))
    return coded_range_m(**worst)


def gate_distance_m(gate_dbm: float, body_db: float) -> float:
    """Median distance at which the received power falls to an RSSI gate, for a given body loss."""
    budget = P["ble_tx_dbm"] + P["ble_antenna_gain_db"] - P["ble_pl0_db"] - body_db - gate_dbm
    return 10 ** (budget / (10 * P["ble_exponent"]))


def gate_table(body_values=(8.0, 11.0, 14.0, 16.0)) -> list[dict]:
    """The 'here' gate of a track pole and the tether's 30 m gate, against body loss."""
    tether_gate = round(P["ble_tx_dbm"] - P["ble_pl0_db"] - P["ble_body_db"]
                        - 10 * P["ble_exponent"] * math.log10(30.0))
    return [dict(body_db=b, track_gate_m=gate_distance_m(P["rssi_gate_track_dbm"], b),
                 tether_gate_m=gate_distance_m(tether_gate, b), tether_gate_dbm=tether_gate) for b in body_values]


def interference(cells=(1, 2, 3, 4, 6), tags: int | None = None) -> list[dict]:
    """Loss when the poles of several gateway cells share the same 8 channels.

    The capacity model of Section 5 treats one gateway's poles as the only traffic it hears. LoRaWAN
    has no cells: a hilltop gateway may hear poles that another gateway serves. If k cells' traffic
    reaches one gateway, its per-channel load is k times larger. Capture, by which the stronger of two
    colliding frames often survives, is not modelled, so these losses are an upper bound.
    """
    dep = capacity.deployed_cell()
    base = capacity.cell_load("rakshasutra", dep.tags if tags is None else tags, poles=dep.poles, departures=False)
    return [dict(cells=k, load=k * base.load, loss=lora.aloha_loss(k * base.load)) for k in cells]


def phy_range_m(phy: str = "coded", **over) -> float:
    """98% range of either PHY, with any Bluetooth parameter overridden."""
    sens = P["ble_sens_1m_dbm"] if phy == "1m" else P["ble_sens_coded_dbm"]
    return coded_range_m(**{"ble_sens_coded_dbm": sens, **over})


def coverage_table(exponents=(1.8, 2.15, 2.6)) -> list[dict]:
    """Which PHY covers the track, under the two criteria that matter (third review).

    Arrivals do not need range: a pole reports a wearable inside its -75 dBm gate, about 22 m, and everyone walks
    under every pole. Range matters for an SOS, which must reach a pole from anywhere on the track:
    * one pole from anywhere needs half the pole spacing;
    * two poles from anywhere, so that one failed pole or one lost uplink does not lose the alarm, needs the full
      spacing.
    """
    from .trek import Trek
    spacing = max(z["spacing_m"] for z in Trek().zone_summary())
    rows = []
    for n in exponents:
        for phy in ("1m", "coded"):
            rng = phy_range_m(phy, ble_exponent=n)
            rows.append(dict(exponent=n, phy=phy, range_m=rng, one_pole=rng >= spacing / 2, two_poles=rng >= spacing))
    return rows


def summary() -> dict:
    from .trek import Trek
    t = range_tornado()
    spacing = max(z["spacing_m"] for z in Trek().zone_summary())
    return dict(spacing_m=spacing, design_range_m=coded_range_m(), worst_range_m=worst_case_range_m(),
                tornado=t, gates=gate_table(), interference=interference(), coverage=coverage_table())
