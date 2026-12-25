"""Fixed registry inputs for partial family reports."""
import pytest

from rakshasutra.resolver import Registry
from rakshasutra.server import ControlRoom


def room_with(*, missing, stale=False, flagged=False):
    reg = Registry()
    for i, (uid, pole) in enumerate([("p", 1), ("q", 4), ("x", 4), ("y", 1)]):
        reg.register(uid, bytes([i]) * 16, 0, 0, "f", "parent" if i < 2 else "band")
        if uid not in missing or stale:
            reg.location[uid] = (pole, 0)
        if uid in missing and stale:
            reg.stale.add(uid)
    room = ControlRoom(reg)
    if flagged:
        room.separated.add("f")
    return room


@pytest.mark.parametrize("stale", [False, True])
def test_unseen_guardian_blocks_opening_and_cancels_pending(stale):
    room = room_with(missing={"q"}, stale=stale)
    room.pending["f"] = 0
    room.tick(30)
    assert not room.pending and not room.separated


@pytest.mark.parametrize("stale", [False, True])
def test_near_sibling_cannot_clear_for_unseen_band(stale):
    room = room_with(missing={"x"}, stale=stale, flagged=True)
    room.tick(1)
    assert "f" in room.separated
    assert not room.events


def test_one_proven_split_is_enough_even_if_sibling_unknown():
    room = room_with(missing={"y"})
    room.registry.location["q"] = (1, 0)
    room.tick(1)
    assert "f" in room.separated


def test_every_band_has_near_guardian_even_if_other_parent_unknown():
    room = room_with(missing={"q"}, flagged=True)
    room.registry.location["x"] = (1, 0)
    room.tick(1)
    assert not room.separated
    assert room.events[-1].kind == "REUNITED"


def test_checkout_restarts_confirmation_for_changed_roster():
    room = room_with(missing=set())
    room.separation_confirm_s = 30
    room.registry.location["q"] = (1, 0)
    room.tick(1)
    room.return_band("y", 29)
    room.tick(31)
    assert room.pending["f"] == 31 and not room.separated
    room.tick(61)
    assert "f" in room.separated
