"""Server-side identity resolution and location arbitration (white paper, Section 4.4, Algorithm 1).

A Python dictionary stands in for the Redis hash map of the deployed design: the lookup
is the same single hash probe per uplink event.

Since protocol version 5 the slot counter is not on air. The server finds the slot from its
own window: each pseudonym in the table is stored with the slot it belongs to. If two bands
share a pseudonym at the same moment (about a 10% chance somewhere among 10,000 bands), a
whole frame is separated by its MIC, and an unsigned arrival tuple is dropped as ambiguous.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .params import P
from .protocol import F_SOS, SLOT_SECONDS, find_counter, open_frame, open_status, parse_frame, rolling_id

OK, DROP_FRAME, DROP_FORGED_SOS, DROP_AMBIGUOUS = "OK", "DROP_FRAME", "DROP_FORGED_SOS", "DROP_AMBIGUOUS"


@dataclass
class Tag:
    uid: str
    key: bytes
    c_init: int
    t_pair: float
    family: str = ""
    role: str = "band"
    profile: str = ""                # what registration recorded: "child", "elder" or "" (nothing more is kept)


@dataclass
class Sighting:
    time: float
    pole: int
    rssi_dbm: float
    flags: int


@dataclass
class Result:
    status: str
    uid: str | None = None
    sos: bool = False
    location: int | None = None
    flags: int = 0
    emergency: int = 0                                # kind of SOS, from the sealed status of a verified frame
    # True only for a whole frame whose MIC and sealed bytes verified. The status of an arrival tuple is opened but
    # not authenticated: anyone can flip its bits on air (XOR), so it is a hint and is never acted on.
    verified: bool = False


@dataclass
class Registry:
    """Paired wearables and the sliding-window lookup table H[Rolling_ID] -> (tag, slot)."""
    tags: dict = field(default_factory=dict)
    _table: dict = field(default_factory=dict)
    _built: dict = field(default_factory=dict)        # uid -> centre slot of the window in the table
    sightings: dict = field(default_factory=dict)     # uid -> recent sightings
    location: dict = field(default_factory=dict)      # uid -> (pole, time)
    last_slot: dict = field(default_factory=dict)     # uid -> (slot of its latest report, time): the band's own clock
    stale: set = field(default_factory=set)           # uids whose pole no longer lists them (heartbeat or departure)
    stale_or_unknown: dict = field(default_factory=dict)
    forged_sos: dict = field(default_factory=dict)
    ambiguous: dict = field(default_factory=dict)

    families: dict = field(default_factory=dict, init=False)
    _ids: dict = field(default_factory=dict, init=False)
    _refresh_at: float = field(default=0, init=False)
    _last_refresh: float = field(default=-float("inf"), init=False)

    def __post_init__(self):
        for tag in self.tags.values():
            if tag.family:
                self.families.setdefault(tag.family, set()).add(tag.uid)

    def members(self, family):
        return [self.tags[u] for u in sorted(self.families.get(family, ()))]

    def register(self, uid: str, key: bytes, c_init: int, t_pair: float, family: str = "",
                 role: str = "band", profile: str = "") -> Tag:
        """Pairing at the registration counter: record the counter seen on the pad and the time."""
        if uid in self.tags:
            self.unregister(uid)
        if family:
            self.families.setdefault(family, set()).add(uid)
        self._refresh_at = -float("inf")
        tag = self.tags[uid] = Tag(uid, key, c_init & 0xFFFF, t_pair, family, role, profile)
        return tag

    def pair(self, uid: str, key: bytes, frame: bytes, t_pair: float, family: str = "",
             role: str = "band") -> Tag | None:
        """Pairing from one frame heard by the registration pad. The counter is not on air,
        so the server recovers it by trying every slot with this band's key."""
        c = find_counter(key, frame)
        return None if c is None else self.register(uid, key, c, t_pair, family, role)

    def unregister(self, uid: str) -> None:
        """Exit unpairing: forget the tag and everything recorded about it."""
        tag = self.tags.pop(uid, None)
        if tag and tag.family:
            members = self.families[tag.family]
            members.discard(uid)
            if not members:
                del self.families[tag.family]
        self._built.pop(uid, None)
        self.sightings.pop(uid, None)
        self.location.pop(uid, None)
        self.last_slot.pop(uid, None)
        self.stale.discard(uid)
        self._remove_ids(uid)

    def _remove_ids(self, uid):
        for rid in self._ids.pop(uid, set()):
            self._table[rid] = [entry for entry in self._table[rid] if entry[0] != uid]
            if not self._table[rid]:
                del self._table[rid]

    def expected_counter(self, uid: str, t: float) -> int:
        """Eq. 6."""
        tag = self.tags[uid]
        return (tag.c_init + int((t - tag.t_pair) // SLOT_SECONDS)) & 0xFFFF

    def current_slots(self, uid: str, t: float) -> tuple[int, int]:
        """The two slots the band itself can be in at time t, for addressing a wake token.

        Eq. 6 can lag the band by up to one slot, because pairing happens part-way through a slot. Receiving
        tolerates that through the three-slot window; a token, which the band accepts only for its current slot,
        does not. So the server starts from the slot its latest report resolved under, which is the band's own
        counter, and a token is sent for that slot and the next.
        """
        if uid in self.last_slot:
            k, t0 = self.last_slot[uid]
            base = k + int((t - t0) // SLOT_SECONDS)
        else:
            base = self.expected_counter(uid, t)
        return base & 0xFFFF, (base + 1) & 0xFFFF

    def refresh(self, t: float) -> None:
        """Keep the three-slot window {c-1, c, c+1} of every tag in the table."""
        if self._last_refresh <= t < self._refresh_at:
            return
        self._last_refresh, self._refresh_at = t, float("inf")
        for uid, tag in self.tags.items():
            next_slot = tag.t_pair + ((t - tag.t_pair) // SLOT_SECONDS + 1) * SLOT_SECONDS
            self._refresh_at = min(self._refresh_at, next_slot)
            c = self.expected_counter(uid, t)
            if self._built.get(uid) == c:
                continue
            self._remove_ids(uid)
            for k in (c - 1, c, c + 1):
                k &= 0xFFFF
                rid = rolling_id(tag.key, k)
                self._ids.setdefault(uid, set()).add(rid)
                self._table.setdefault(rid, []).append((uid, k))
            self._built[uid] = c

    def table_size(self) -> int:
        return sum(len(v) for v in self._table.values())

    def resolve(self, pole: int, rid: bytes, rssi_dbm: float, t: float, frame: bytes | None = None,
                nonce: bytes | None = None, sealed: int | None = None, alarm: bool = True) -> Result:
        """Algorithm 1 for one uplink event.

        An arrival tuple carries no MIC, so it is accepted on its pseudonym alone; its sealed
        status byte is opened with the slot the pseudonym belongs to. An SOS is forwarded as
        the whole 15-byte frame, and its MIC and sealed bytes are checked here.
        """
        self.refresh(t)
        candidates = self._table.get(bytes(rid), [])
        if not candidates:
            self.stale_or_unknown[pole] = self.stale_or_unknown.get(pole, 0) + 1
            return Result(DROP_FRAME)
        if frame is not None:
            opened = next(((uid, o) for uid, k in candidates
                           if (o := open_frame(self.tags[uid].key, frame, k)) is not None), None)
            if opened is None:
                if frame[2] & 0x10 and alarm:         # the header claims an SOS that no key signed
                    self.forged_sos[pole] = self.forged_sos.get(pole, 0) + 1
                    return Result(DROP_FORGED_SOS, candidates[0][0])
                self.stale_or_unknown[pole] = self.stale_or_unknown.get(pole, 0) + 1
                return Result(DROP_FRAME)
            uid, flags, k, verified = opened[0], opened[1].flags, opened[1].counter, True
            emergency = opened[1].emergency
            if not alarm:                             # a signed sighting: verified, but never an alarm
                flags &= ~F_SOS
        else:
            if len(candidates) > 1:                   # two bands share this pseudonym now; a tuple cannot tell them apart
                self.ambiguous[pole] = self.ambiguous.get(pole, 0) + 1
                return Result(DROP_AMBIGUOUS)
            uid, k = candidates[0]
            flags = open_status(self.tags[uid].key, k, nonce, sealed) & 0x0F if nonce is not None else 0
            flags &= ~F_SOS                           # an unsigned tuple never raises an alarm
            verified, emergency = False, 0
        tag = self.tags[uid]
        recent = [s for s in self.sightings.get(tag.uid, []) if t - s.time <= P["arbitration_s"]]
        recent.append(Sighting(t, pole, rssi_dbm, flags))
        self.sightings[tag.uid] = recent
        best = max(recent, key=lambda s: (s.rssi_dbm, s.time))
        self.location[tag.uid] = (best.pole, t)
        prev = self.last_slot.get(tag.uid)
        if prev is None or 0 <= (k - prev[0]) % 65536 < 32768:   # never backwards (a replay of an older slot)
            self.last_slot[tag.uid] = (k, t)
        self.stale.discard(tag.uid)
        return Result(OK, tag.uid, bool(flags & F_SOS), best.pole, flags, emergency, verified)

    def resolve_frame(self, pole: int, frame: bytes, rssi_dbm: float, t: float, alarm: bool = True) -> Result:
        """Resolve a complete 15-byte frame: an SOS (FPort 10), or with `alarm` False a signed sighting (FPort 4)."""
        try:
            f = parse_frame(frame)
        except ValueError:
            self.stale_or_unknown[pole] = self.stale_or_unknown.get(pole, 0) + 1
            return Result(DROP_FRAME)
        return self.resolve(pole, f.rolling_id, rssi_dbm, t, frame=frame, alarm=alarm)


def collision_probability(tags: int, window: int | None = None) -> float:
    """Chance that at least two table entries share a 32-bit pseudonym (birthday bound)."""
    import math
    n = tags * (P["window_slots"] if window is None else window)
    return 1.0 - math.exp(-n * (n - 1) / 2.0 / 2 ** 32)
