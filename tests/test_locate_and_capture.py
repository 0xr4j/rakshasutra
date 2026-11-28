"""Location error, unseen streaks, separation delay, LoRa capture and the sealing bound (second review)."""
import math

import pytest

from rakshasutra import capture, locate, lora
from rakshasutra import protocol as pr
from rakshasutra.params import P


def test_capture_never_hurts_and_reduces_to_aloha_without_it():
    for loss in (0.01, 0.07, 0.2, 0.36):
        assert capture.loss_with_capture(loss) < loss
    # a threshold no frame can beat means no capture at all
    assert capture.loss_with_capture(0.07, threshold_db=1e6) == pytest.approx(0.07, rel=1e-9)
    assert capture.beat_probability(0.0) == pytest.approx(1 - 0.5 * (1 + math.erf(6 / (8 * math.sqrt(2)) / math.sqrt(2))))


def test_capture_closed_form_matches_brute_force():
    q_o, q_f = capture.beat_probability(0.0), capture.beat_probability(P["far_cell_offset_db"])
    for g, gf in ((0.038, 0.0), (0.038, 0.19)):
        closed = 1 - math.exp(-2 * g * (1 - q_o) - 2 * gf * (1 - q_f))
        mc = capture.monte_carlo(g, gf, seconds=6000, seed=3, timing=False)   # the optimistic model, no timing rule
        assert abs(closed - mc) < 0.02
        assert mc < lora.aloha_loss(g + gf)


def test_neighbouring_cells_still_raise_loss_with_capture():
    rows = capture.planned_table()
    with_capture = [row["capture_8db"] for row in rows]
    assert with_capture == sorted(with_capture)
    assert all(row["capture_8db"] < row["no_capture"] for row in rows)


def test_chunk_loss_scenarios_are_ordered():
    planned, surge, six = (locate.chunk_loss(s) for s in ("planned", "surge", "six-cells"))
    assert planned < surge < six
    assert locate.chunk_loss("six-cells", capture=True) < six
    with pytest.raises(ValueError):
        locate.chunk_loss("nowhere")


def test_location_error_and_unseen_streaks():
    perfect = locate.walks(0.0, n_walks=400, seed=1)
    assert perfect["unseen_share_per_pole"] == 0
    assert perfect["err_median_m"] < perfect["spacing_m"]        # without loss, the error comes from pole spacing
    lossy = locate.walks(0.2, n_walks=1500, seed=1)
    assert lossy["err_p95_m"] > perfect["err_p95_m"] and lossy["age_median_s"] > perfect["age_median_s"]
    assert lossy["unseen_streak"][1] == pytest.approx(0.2, abs=0.01)
    assert lossy["unseen_streak"][2] == pytest.approx(0.04, abs=0.006)  # independent losses: 0.2 squared


def test_separation_is_flagged_on_every_walk():
    d = locate.separation_delays(n=2, seed0=100)
    assert d["flagged"] == 1.0 and 60 < d["median_s"] < 240


def test_confirmation_delay_removes_a_short_false_alarm():
    """Walk 104 shows a short false separation while the family is still together; a 30 s confirmation removes it."""
    plain = locate.separation_delays(n=1, seed0=104, confirm_s=0.0)
    confirmed = locate.separation_delays(n=1, seed0=104, confirm_s=30.0)
    assert plain["false_alarms"] == 1 and confirmed["false_alarms"] == 0
    assert confirmed["flagged"] == 1.0 and confirmed["median_s"] >= plain["median_s"]


def test_nonce_collision_bound():
    assert pr.nonce_collision_bound(1) == 0
    assert pr.nonce_collision_bound(10) == pytest.approx(45 / 65536)
