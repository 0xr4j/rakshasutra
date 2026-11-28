"""Sensitivity, interference and SOS diversity, added after the external review of WP-01 revision 2."""
import pytest

from rakshasutra import linkbudget, sensitivity, simulate
from rakshasutra.params import P


def test_design_point_matches_the_link_budget():
    assert sensitivity.coded_range_m() == pytest.approx(linkbudget.ble_reliable_range_m(), rel=1e-12)


def test_tornado_moves_the_right_way_and_the_worst_case_is_below_the_pole_spacing():
    for row in sensitivity.range_tornado():
        design = sensitivity.coded_range_m()
        assert min(row["range_low_m"], row["range_high_m"]) <= design + 1e-9
        assert max(row["range_low_m"], row["range_high_m"]) >= design - 1e-9
    # every unmeasured value at its bad end at once: the 108 m spacing is no longer covered
    assert sensitivity.worst_case_range_m() < 108


def test_gate_distance_depends_strongly_on_body_loss():
    rows = sensitivity.gate_table()
    assert rows[0]["track_gate_m"] > 1.8 * rows[-1]["track_gate_m"]          # 8 dB versus 16 dB
    mid = next(r for r in rows if r["body_db"] == P["ble_body_db"])
    assert mid["track_gate_m"] == pytest.approx(21.9, abs=0.1)               # the paper's 22 m
    assert mid["tether_gate_m"] == pytest.approx(30, abs=0.5)


def test_interference_from_neighbouring_cells_raises_loss():
    rows = sensitivity.interference()
    losses = [r["loss"] for r in rows]
    assert losses == sorted(losses) and rows[0]["cells"] == 1
    assert rows[-1]["load"] == pytest.approx(rows[-1]["cells"] * rows[0]["load"])


def test_more_forwarding_poles_make_an_sos_faster():
    one = simulate.simulate_sos(trials=20000, seed=6, forwarders=1)
    three = simulate.simulate_sos(trials=20000, seed=6, forwarders=3)
    # copies from several poles are not independent (third review): they can collide with each other
    assert one["first_try_loss"] ** 3 < three["first_try_loss_all"] < one["first_try_loss"]
    assert three["within_4s"] > one["within_4s"]
    assert one["within_4s_ci95"] < 0.01
