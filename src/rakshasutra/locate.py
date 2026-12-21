"""What the control room knows about a person who is walking, and how wrong it is.

Added in response to the second pre-submission review, which asked for an operational metric rather than frame
loss alone. Three questions:

1. Location error: when a guard asks "where is this child now?", how far is the child from the pole the server
   names, and how old is that report?
2. Unseen streaks: how often does a walker pass k poles in a row without any of them getting a report through?
3. Separation: how long after two family members part does the server flag them (full-stack family walks)?

Model for 1 and 2 (simulated, vectorised): a walker moves at a constant speed drawn from WALK_SPEED_MPS along a
track with poles every `spacing_m`. A pole reports the walker when it enters the pole's core zone (the -75 dBm
gate, about 22 m), in the pole's next 15 s flush after a random 0.2-1.5 s delay. The report is lost with the
probability of an arrival chunk in the chosen cell load. Lost reports are not repeated; the walker is seen again at
the next pole. The Bluetooth side is assumed to always detect the walker in the core zone (at least five frames
pass through it), so the figures isolate what the LoRa side and the pole spacing cost.
"""
from __future__ import annotations

import math

import numpy as np

from . import capacity, lora
from .params import P

WALK_SPEED_MPS = (0.8, 1.5)      # ASSUMED: slow elder to brisk adult; the paper's 1.25 m/s lies inside


def core_zone_m() -> float:
    """Distance at which the median signal crosses the track gate (Eq. 2): about 22 m."""
    budget = P["ble_tx_dbm"] + P["ble_antenna_gain_db"] - P["ble_pl0_db"] - P["ble_body_db"] - P["rssi_gate_track_dbm"]
    return 10 ** (budget / (10 * P["ble_exponent"]))


def chunk_loss(scenario: str, capture: bool = False) -> float:
    """Loss of a 25-tag arrival chunk in a named load scenario.

    planned       deployed layout (32 LoRa poles per gateway, 5,000 wearables on the route), no departure lists
    surge         the 60-pole stress cell with 3,000 wearables, no departure lists
    six-cells     planned layout, but the gateway hears all six cells' poles

    With `capture`, the stronger of two colliding frames survives as modelled in capture.py.
    """
    dep = capacity.deployed_cell()
    if scenario == "surge":
        cell = capacity.cell_load("rakshasutra", 3000, departures=False)
        k = 1
    else:
        cell = capacity.cell_load("rakshasutra", dep.tags, poles=dep.poles, departures=False)
        k = 6 if scenario == "six-cells" else 1
    if scenario not in ("planned", "surge", "six-cells"):
        raise ValueError(f"unknown scenario {scenario!r}")
    names = [s.name for s in cell.streams]
    one = lora.mixed_aloha_loss([(s.frames_per_s, s.mean_toa) for s in cell.streams], int(P["lora_channels"]))
    single = float(one[names.index("arrival chunk")])
    if capture:
        from .capture import loss_with_capture
        return loss_with_capture(single, cells=k)
    return 1.0 - (1.0 - single) ** k            # k cells' traffic: k times the pure-ALOHA exponent


def walks(loss: float, n_walks: int = 4000, duration_s: float = 3600.0, spacing_m: float | None = None,
          seed: int = 0, queries_per_walk: int = 20) -> dict:
    """Monte Carlo of the control room's picture of `n_walks` independent walkers."""
    rng = np.random.default_rng(seed)
    if spacing_m is None:
        from .trek import Trek
        spacing_m = max(z["spacing_m"] for z in Trek().zone_summary())   # the LoRa tracks, about 108 m
    spacing = spacing_m
    zone = core_zone_m()
    v = rng.uniform(*WALK_SPEED_MPS, n_walks)
    x0 = rng.uniform(0, spacing, n_walks)                          # start somewhere between two poles
    n_poles = int(math.ceil(WALK_SPEED_MPS[1] * duration_s / spacing)) + 2
    k = np.arange(1, n_poles + 1)
    pole_x = k * spacing                                          # pole k sits at k * spacing
    enter = (pole_x[None, :] - zone - x0[:, None]) / v[:, None]   # time the walker enters each pole's core zone
    phase = rng.uniform(0, P["flush_seconds"], (n_walks, n_poles))
    flush = phase + np.ceil(np.maximum(enter - phase, 0) / P["flush_seconds"]) * P["flush_seconds"]
    arrive = flush + rng.uniform(0.2, 1.5, flush.shape) + lora.time_on_air(int(P["chunk_tags"] * P["arrival_tuple_bytes"]))
    delivered = (rng.random(flush.shape) >= loss) & (enter >= 0)

    # unseen streaks: consecutive poles whose report was lost
    lost = ~delivered & (enter >= 0) & (enter <= duration_s)
    longest = np.zeros(n_walks, int)
    run = np.zeros(n_walks, int)
    for j in range(n_poles):
        run = np.where(lost[:, j], run + 1, 0)
        longest = np.maximum(longest, run)
    passed = ((enter >= 0) & (enter <= duration_s)).sum()
    valid = (enter >= 0) & (enter <= duration_s)
    streak = {s: _streak_share(lost, valid, s) for s in (1, 2, 3)}

    # location queries at random times after the first delivered report
    t_first = np.where(delivered, arrive, np.inf).min(axis=1)
    errs, ages = [], []
    for _ in range(queries_per_walk):
        tq = rng.uniform(np.minimum(t_first, duration_s), duration_s)
        known = delivered & (arrive <= tq[:, None])
        idx = np.where(known.any(axis=1), np.where(known, k[None, :], 0).max(axis=1), 0)
        ok = idx > 0
        x_now = x0 + v * tq
        errs.append(np.abs(x_now - idx * spacing)[ok])
        ages.append((tq - enter[np.arange(n_walks), np.maximum(idx - 1, 0)])[ok])
    err, age = np.concatenate(errs), np.concatenate(ages)
    return dict(loss=loss, spacing_m=spacing, zone_m=zone, walks=n_walks, poles_passed=int(passed),
                err_median_m=float(np.median(err)), err_p95_m=float(np.percentile(err, 95)),
                age_median_s=float(np.median(age)), age_p95_s=float(np.percentile(age, 95)),
                unseen_share_per_pole=float(lost.sum() / max(passed, 1)),
                unseen_streak=streak, longest_streak_p99=float(np.percentile(longest, 99)))


def _streak_share(lost: np.ndarray, valid: np.ndarray, length: int) -> float:
    """Share of runs of `length` consecutive poles, all passed within the walk, at which every report was lost."""
    window = np.ones(length, int)
    hit = total = 0
    for row_lost, row_valid in zip(lost, valid):
        full = np.convolve(row_valid.astype(int), window, mode="valid") == length
        gone = np.convolve(row_lost.astype(int), window, mode="valid") == length
        hit += int((full & gone).sum())
        total += int(full.sum())
    return hit / max(total, 1)


def separation_delays(n: int = 100, seed0: int = 100, confirm_s: float = 0.0, traces=None) -> dict:
    """Over `n` full-stack family walks (real frames, real edge filters, real server):

    * the delay from the moment two family members take different branches to the first separation flag after it;
    * false alarms: separation flags raised while the two were still walking together, before the split.

    `confirm_s` makes the control room wait until a separation has lasted that long before flagging it.
    """
    from . import simulate
    delays, false_alarms, affected, together_s = [], 0, 0, 0.0
    from .server import ControlRoom
    if traces is None:
        traces = {}
    for s in range(seed0, seed0 + n):
        if s not in traces:
            w = simulate.family_walk(seed=s, confirm_s=confirm_s, sos_delay_s=None)
            traces[s] = dict(log=w["log"], split_s=w["split_s"])
            room = w["room"]
        else:
            w = traces[s]
            room = ControlRoom(simulate.demo_registry()[0], separation_confirm_s=confirm_s)
            for row in w["log"]:
                room.on_uplink(row["time_s"], row["pole"], row["fport"], bytes.fromhex(row["payload"]))
        seps = [e.time for e in room.events if e.kind == "SEPARATION"]
        affected += any(t < w["split_s"] for t in seps)
        false_alarms += sum(1 for t in seps if t < w["split_s"])
        together_s += w["split_s"]
        after = [t for t in seps if t >= w["split_s"]]
        delays.append(after[0] - w["split_s"] if after else math.inf)
    d = np.array(delays)
    fin = d[np.isfinite(d)]
    q = np.percentile(fin, [50, 95, 100]) if fin.size else [None] * 3
    return dict(walks=n, confirm_s=confirm_s, flagged=float(np.isfinite(d).mean()),
                median_s=q[0], p95_s=q[1], max_s=q[2],
                false_alarms=false_alarms, walks_with_false_alarm_share=affected / n,
                false_alarms_per_family_hour=false_alarms / (together_s / 3600.0))
