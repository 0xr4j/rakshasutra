"""The control room: turns pole uplinks into locations and alerts."""
from __future__ import annotations

from dataclasses import dataclass, field

from .bloom import BloomFilter
from .edge import FPORT_ARRIVALS, FPORT_DEPARTURES, FPORT_HEARTBEAT, FPORT_SOS, decode_arrivals
from .params import P
from .protocol import CMD_SEPARATION, rolling_id, wake_token
from .resolver import DROP_AMBIGUOUS, DROP_FORGED_SOS, DROP_FRAME, OK, Registry
from .trek import Trek


@dataclass
class Event:
    time: float
    kind: str            # ARRIVED, SUSPECT, SOS, SEPARATION, REUNITED, DROPPED, FORGED_SOS, SOS_FLOOD
    uid: str | None
    pole: int | None
    detail: str = ""


@dataclass
class ControlRoom:
    registry: Registry
    trek: Trek = field(default_factory=Trek)
    events: list = field(default_factory=list)
    track: dict = field(default_factory=dict)        # uid -> [(time, pole)]
    separated: set = field(default_factory=set)      # families currently flagged
    wakes: list = field(default_factory=list)        # (time, uid, poles, tokens): a token for each slot the band may be in
    last_sos: dict = field(default_factory=dict)     # uid -> [time, poles that heard it, event, track point added]
    # A separation is flagged only once it has lasted this long. 0 is the paper's design; a short wait removes most
    # false alarms caused by one family member's report being lost while the other's arrives (locate.py).
    separation_confirm_s: float = 0.0
    pending: dict = field(default_factory=dict)      # family -> time the separation was first seen
    forged_at: dict = field(default_factory=dict)    # pole -> times of forged SOS frames in the last minute
    flood_logged: dict = field(default_factory=dict)  # pole -> time an SOS_FLOOD event was last raised

    def _log(self, *a, **k) -> Event:
        e = Event(*a, **k)
        self.events.append(e)
        return e

    def on_uplink(self, time: float, pole: int, fport: int, payload: bytes) -> list[Event]:
        """Process one LoRaWAN (or fibre) uplink from a pole."""
        before = len(self.events)
        if fport == FPORT_ARRIVALS:
            for a in decode_arrivals(payload):
                # tuples carry no MIC, so they never raise an alarm; a real SOS arrives on FPort 10
                r = self.registry.resolve(pole, a["rolling_id"], a["rssi_dbm"], time, nonce=a["nonce"],
                                          sealed=a["sealed"])
                self._after(r, time, pole)
        elif fport == FPORT_SOS:
            # the whole signed frame, plus one byte of RSSI so that several poles can be arbitrated
            rssi = -float(payload[15]) if len(payload) > 15 else P["rssi_gate_hub_dbm"]
            r = self.registry.resolve_frame(pole, payload[:15], rssi, time)
            if r.status == OK and r.sos:
                first = self.last_sos.get(r.uid)
                if first is None or time - first[0] > 60.0:
                    first = self.last_sos[r.uid] = [time, 1, self._log(time, "SOS", r.uid, r.location, ""), False]
                    self._check_sos_jump(r.uid, time, r.location)
                else:
                    first[1] += 1
                e = first[2]                          # later poles refine where the alarm is shown
                e.pole = r.location
                e.detail = f"priority alarm, MIC verified; heard by {first[1]} pole(s), strongest here"
                tr = self.track.setdefault(r.uid, [])
                if first[3]:
                    tr[-1] = (tr[-1][0], r.location)      # same alarm, better pole: correct the point
                elif not tr or tr[-1][1] != r.location:
                    tr.append((time, r.location))
                    first[3] = True
            elif r.status == DROP_FORGED_SOS:
                self._log(time, "FORGED_SOS", r.uid, pole, "MIC does not match; dropped")
                self._check_flood(time, pole)
            else:
                self._log(time, "DROPPED", None, pole, "unknown or stale pseudonym")
        elif fport == FPORT_HEARTBEAT:
            # The heartbeat says who is still at the pole. A band placed here that the filter no longer lists has left
            # without its next arrival getting through: its location is stale, and no separation is flagged on it.
            # (Without this, one lost arrival kept a walker at the old pole and raised false separations.)
            bloom = BloomFilter(payload)
            self.registry.refresh(time)
            for uid, (where, _t) in list(self.registry.location.items()):
                if where == pole:
                    if any(rid in bloom for rid in self._window_ids(uid, time)):
                        self.registry.location[uid] = (pole, time)
                        self.registry.stale.discard(uid)
                    else:
                        self.registry.stale.add(uid)
        elif fport == FPORT_DEPARTURES:
            # Optional (the paper recommends dropping departure lists): a listed pseudonym makes a location stale.
            gone = {bytes(payload[i:i + 4]) for i in range(0, len(payload) - len(payload) % 4, 4)}
            for uid, (where, _t) in list(self.registry.location.items()):
                if where == pole and gone & set(self._window_ids(uid, time)):
                    self.registry.stale.add(uid)
        self._check_families(time)
        return self.events[before:]

    def _window_ids(self, uid, time) -> list[bytes]:
        """The pseudonyms a band can be using now: Eq. 6's window, one slot wider ahead (pairing phase)."""
        c = self.registry.expected_counter(uid, time)
        key = self.registry.tags[uid].key
        return [rolling_id(key, (c + d) & 0xFFFF) for d in (-1, 0, 1, 2)]

    def _check_flood(self, time, pole) -> None:
        """A pole holds no key and forwards forged SOS frames; five in a minute means someone is trying to use up its
        alarm budget. Raise one SOS_FLOOD event for that pole (at most every five minutes) so a guard is sent."""
        recent = [x for x in self.forged_at.get(pole, []) if time - x < 60.0] + [time]
        self.forged_at[pole] = recent
        if len(recent) >= 5 and time - self.flood_logged.get(pole, -1e18) >= 300.0:
            self.flood_logged[pole] = time
            self._log(time, "SOS_FLOOD", None, pole, f"{len(recent)} forged SOS frames in a minute: the pole's alarm "
                      "budget may be exhausted; check the pole")

    def _after(self, r, time, pole) -> None:
        if r.status == DROP_FRAME:
            self._log(time, "DROPPED", None, pole, "unknown or stale pseudonym")
        elif r.status == DROP_AMBIGUOUS:
            self._log(time, "DROPPED", None, pole, "pseudonym shared by two bands at this moment; tuple is unsigned")
        elif r.status == OK:
            self._moved(r.uid, time, r.location)

    def _moved(self, uid, time, pole) -> None:
        tr = self.track.setdefault(uid, [])
        if not tr or tr[-1][1] != pole:
            detail, suspect = "", False
            if tr:
                dt = time - tr[-1][0]
                d = self.trek.distance(tr[-1][1], pole)
                if dt > 0:
                    detail = f"{d:.0f} m in {dt:.0f} s, {d / dt:.1f} m/s"
                    suspect = d > P["suspect_min_m"] and d / dt > P["suspect_speed_mps"]
            tr.append((time, pole))
            self._log(time, "ARRIVED", uid, pole, detail)
            if suspect:                               # nobody on this track moves that fast: likely a replayed frame
                self._log(time, "SUSPECT", uid, pole, "faster than any vehicle on the track; possible replay")

    def _check_sos_jump(self, uid, time, pole) -> None:
        """A genuine SOS replayed far away passes the MIC. It is still raised (an alarm is never suppressed), but
        flagged when it implies a speed no one on the track can reach since the band was last placed."""
        tr = self.track.get(uid)
        if not tr:
            return
        dt, d = time - tr[-1][0], self.trek.distance(tr[-1][1], pole)
        if d > P["suspect_min_m"] and (dt <= 0 or d / dt > P["suspect_speed_mps"]):
            self._log(time, "SUSPECT", uid, pole, f"SOS {d:.0f} m from the last sighting {max(dt, 0):.0f} s earlier; "
                      "possible replay; alarm raised anyway")

    def separation_m(self, family: str) -> float | None:
        """How far the most distant band of a family is from its nearest parent tag, along the track.

        Only fresh locations count: a member never located, or whose pole no longer lists them, is unknown, not
        far away. A child beside either of two parents is not separated.
        """
        loc, stale = self.registry.location, self.registry.stale
        fresh = [t for t in self.registry.tags.values() if t.family == family and t.uid in loc and t.uid not in stale]
        parents = [t.uid for t in fresh if t.role == "parent"]
        bands = [t.uid for t in fresh if t.role != "parent"]
        if not parents or not bands:
            return None
        return max(min(self.trek.distance(loc[b][0], loc[p][0]) for p in parents) for b in bands)

    def _check_families(self, time: float) -> None:
        for family in {t.family for t in self.registry.tags.values() if t.family}:
            d = self.separation_m(family)
            if d is None:                             # someone's position is unknown: a separation cannot be confirmed
                self.pending.pop(family, None)
                continue
            if d >= P["separation_alert_m"] and family not in self.separated:
                first = self.pending.setdefault(family, time)
                if time - first < self.separation_confirm_s:
                    continue
                self.pending.pop(family, None)
                self.separated.add(family)
                for t in self.registry.tags.values():
                    if t.family != family or t.uid not in self.registry.location:
                        continue                      # a member never located has no poles to reach it through
                    poles = self.trek.neighbourhood(self.registry.location[t.uid][0])
                    tokens = tuple(wake_token(t.key, c, CMD_SEPARATION)
                                   for c in self.registry.current_slots(t.uid, time))
                    self.wakes.append((time, t.uid, poles, tokens))
                self._log(time, "SEPARATION", family, None, f"{d:.0f} m apart along the track; wake tokens multicast")
            elif d < P["separation_alert_m"]:
                self.pending.pop(family, None)
            if d < P["separation_alert_m"] / 2 and family in self.separated:
                self.separated.discard(family)
                self._log(time, "REUNITED", family, None, f"{d:.0f} m apart")
