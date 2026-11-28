"""LoRa capture: the stronger of two colliding frames often survives.

Added in response to the second pre-submission review. The capacity model of Section 5 counts every overlap as a
loss (pure ALOHA). Real LoRa receivers decode a frame that is about 6 dB stronger than what overlaps it, at the same
spreading factor. This module adds that effect, so that the loss of the planned layout can be bracketed from both
sides: without capture (pessimistic) and with neighbouring cells (optimistic otherwise).

Model. A frame's received power at the gateway, in dB, is normal with standard deviation `rx_spread_db` around a mean
that is the same for all poles of the gateway's own cell and `far_cell_offset_db` lower for poles of other cells.
A frame survives an overlap with one interferer if it is at least `capture_threshold_db` stronger. Treating the
overlapping interferers as independent (each must be beaten on its own), a frame of length T_i survives with

    exp(-E_own (1 - q_own) - E_far (1 - q_far)),    q = P(own - interferer >= threshold),

where E is the pure-ALOHA exponent of Section 5 for the own and the neighbouring traffic. `monte_carlo` checks this
against the stricter rule that the frame must beat the *sum* of everything overlapping it.

Timing (`timing=True`, the default since the third review). Power is not enough: a receiver that has locked on a
weaker frame keeps it, so a stronger frame that starts more than `capture_lock_symbols` symbols after the weaker one
has begun is lost too. Half of the overlaps of an equal-length frame come from frames that started before it, and
for those the chance of capture shrinks by lock / T, which for frames of 66 to 338 ms is almost nothing. Capture then
rescues about half as much. `timing=False` is the optimistic model of the second review.
All four parameters are assumptions (see params.py).
"""
from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np

from . import capacity, lora
from .params import P

_N = NormalDist()


def beat_probability(offset_db: float = 0.0, spread_db: float | None = None, threshold_db: float | None = None) -> float:
    """Chance a frame is at least `threshold_db` stronger than one interferer whose mean is `offset_db` lower."""
    s = P["rx_spread_db"] if spread_db is None else spread_db
    thr = P["capture_threshold_db"] if threshold_db is None else threshold_db
    return 1.0 - _N.cdf((thr - offset_db) / (s * math.sqrt(2.0)))


def lock_s() -> float:
    """How late a stronger frame may start, after a weaker one has begun, and still be captured."""
    return P["capture_lock_symbols"] * lora.symbol_time(7)


def loss_with_capture(loss_no_capture: float, cells: int = 1, spread_db: float | None = None,
                      threshold_db: float | None = None, far_offset_db: float | None = None,
                      timing: bool = True, frame_s: float | None = None) -> float:
    """Loss of a frame whose pure-ALOHA loss in one isolated cell is `loss_no_capture`, when `cells` cells' traffic
    reaches the gateway and capture is allowed. `frame_s` is the length of the frames overlapping it (default: a
    25-tag arrival chunk)."""
    far = P["far_cell_offset_db"] if far_offset_db is None else far_offset_db
    q_own = beat_probability(0.0, spread_db, threshold_db)
    q_far = beat_probability(far, spread_db, threshold_db)
    if timing:
        t = lora.time_on_air(int(P["chunk_tags"] * P["arrival_tuple_bytes"])) if frame_s is None else frame_s
        late = min(1.0, lock_s() / t)                    # share of earlier-starting overlaps that can still be captured
        q_own, q_far = q_own * (1 + late) / 2, q_far * (1 + late) / 2
    exponent = -math.log(1.0 - loss_no_capture)            # E for one cell
    return 1.0 - math.exp(-exponent * ((1 - q_own) + (cells - 1) * (1 - q_far)))


def planned_table(cells=(1, 2, 6), spreads=(4.0, 8.0, 12.0)) -> list[dict]:
    """Loss of the planned layout (no departure lists) with and without capture, against neighbouring cells."""
    dep = capacity.deployed_cell()
    base = capacity.cell_load("rakshasutra", dep.tags, poles=dep.poles, departures=False)
    rows = []
    for k in cells:
        row = dict(cells=k, no_capture=lora.aloha_loss(k * base.load))
        for s in spreads:
            row[f"capture_{s:g}db"] = loss_with_capture(base.loss, cells=k, spread_db=s)
        row["optimistic_8db"] = loss_with_capture(base.loss, cells=k, timing=False)
        rows.append(row)
    return rows


def monte_carlo(load_own: float, load_far: float = 0.0, frame_s: float = 0.1, seconds: float = 20000.0,
                seed: int = 0, spread_db: float | None = None, threshold_db: float | None = None,
                far_offset_db: float | None = None, summed: bool = True, timing: bool = True) -> float:
    """Loss on one channel by brute force: frames of equal length start at random; a frame is lost unless it is
    `threshold_db` stronger than each overlapping frame (summed=False) or than their sum (summed=True). With
    `timing`, it is also lost if any overlapping frame started more than the lock time before it."""
    rng = np.random.default_rng(seed)
    s = P["rx_spread_db"] if spread_db is None else spread_db
    thr = P["capture_threshold_db"] if threshold_db is None else threshold_db
    far = P["far_cell_offset_db"] if far_offset_db is None else far_offset_db
    n_own = rng.poisson(load_own * seconds / frame_s)
    n_far = rng.poisson(load_far * seconds / frame_s)
    t = np.concatenate([rng.uniform(0, seconds, n_own), rng.uniform(0, seconds, n_far)])
    pw = np.concatenate([rng.normal(0, s, n_own), rng.normal(-far, s, n_far)])
    own = np.arange(t.size) < n_own
    order = np.argsort(t)
    t, pw, own = t[order], pw[order], own[order]
    lost = 0
    idx = np.flatnonzero(own)
    for i in idx:
        lo = np.searchsorted(t, t[i] - frame_s, side="right")
        hi = np.searchsorted(t, t[i] + frame_s, side="left")
        others = np.concatenate([pw[lo:i], pw[i + 1:hi]])
        if others.size == 0:
            continue
        if timing and np.any(t[lo:i] < t[i] - lock_s()):
            lost += 1
            continue
        if summed:
            interference = 10 * np.log10(np.sum(10 ** (others / 10)))
            lost += pw[i] - interference < thr
        else:
            lost += np.any(pw[i] - others < thr)
    return lost / max(idx.size, 1)
