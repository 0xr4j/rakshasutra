"""The control room: turns pole uplinks into locations and alerts."""
from __future__ import annotations

import heapq
from dataclasses import dataclass, field

from .bloom import BloomFilter
from .emergency import FALL, HELP, MEDICAL, NAMES, Dispatcher
from .edge import (FPORT_ARRIVALS, FPORT_DEPARTURES, FPORT_HEARTBEAT, FPORT_SIGNED, FPORT_SOS, decode_arrivals,
                   decode_signed)
from .params import P
from .protocol import CMD_HELP_COMING, CMD_NOTIFY_PARENT, CMD_SEPARATION, rolling_id, wake_token
from .resolver import DROP_AMBIGUOUS, DROP_FORGED_SOS, DROP_FRAME, OK, Registry
from .trek import Trek


@dataclass
class Event:
    time: float
    kind: str            # ARRIVED, SUSPECT, SOS, SEPARATION, REUNITED, DROPPED, FORGED_SOS, SOS_FLOOD,
    #                      DISPATCH, NOTIFY_PARENT, ESCALATE, ACK, CLOSED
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
    dispatcher: Dispatcher | None = None              # who is sent to an SOS; built from the route if not given
    returned: dict = field(default_factory=dict)      # uid -> time the band was handed back (see purge)

    location_ttl_s: float = 180.0  # provisional, three missed heartbeat periods
    pole_seen: dict = field(default_factory=dict)
    _at: dict = field(default_factory=dict, init=False)
    _indexed: dict = field(default_factory=dict, init=False)
    _expiry: list = field(default_factory=list, init=False)
    _dirty: set = field(default_factory=set, init=False)

    def __post_init__(self):
        for uid in self.registry.location:
            self._observe(uid)
        if self.dispatcher is None:
            self.dispatcher = Dispatcher(self.trek)

    def _observe(self, uid):
        pole, t = self.registry.location[uid]
        old = self._indexed.get(uid)
        if old is not None:
            self._at[old].discard(uid)
        self._indexed[uid] = pole
        self._at.setdefault(pole, set()).add(uid)
        heapq.heappush(self._expiry, (t + self.location_ttl_s, uid, t))
        self._changed(uid)

    def _changed(self, uid):
        family = self.registry.tags[uid].family
        if family:
            self._dirty.add(family)

    def location_state(self, uid, time):
        if uid not in self.registry.location:
            return "unknown"
        age = time - self.registry.location[uid][1]
        if uid in self.registry.stale or age >= self.location_ttl_s:
            return "stale"
        return "recent" if age <= 60 else "uncertain"

    def _log(self, *a, **k) -> Event:
        e = Event(*a, **k)
        self.events.append(e)
        return e

    def on_uplink(self, time: float, pole: int, fport: int, payload: bytes) -> list[Event]:
        """Process one LoRaWAN (or fibre) uplink from a pole."""
        before = len(self.events)
        self.tick(time, check_families=False)
        self.pole_seen[pole] = time
        if fport == FPORT_ARRIVALS:
            for a in decode_arrivals(payload):
                # tuples carry no MIC, so they never raise an alarm; a real SOS arrives on FPort 10
                r = self.registry.resolve(pole, a["rolling_id"], a["rssi_dbm"], time, nonce=a["nonce"],
                                          sealed=a["sealed"])
                self._after(r, time, pole)
        elif fport == FPORT_SIGNED:
            # signed sightings: each is verified like a whole frame; a forged or altered one is dropped, and a
            # sighting never raises an alarm even if its header says SOS (the alarm travels on FPort 10)
            for a in decode_signed(payload):
                r = self.registry.resolve_frame(pole, a["frame"], a["rssi_dbm"], time, alarm=False)
                if r.status == OK:
                    self._moved(r.uid, time, r.location)
                else:
                    self._log(time, "DROPPED", None, pole, "signed sighting does not verify; dropped")
        elif fport == FPORT_SOS:
            # the whole signed frame, plus one byte of RSSI so that several poles can be arbitrated
            rssi = -float(payload[15]) if len(payload) > 15 else P["rssi_gate_hub_dbm"]
            r = self.registry.resolve_frame(pole, payload[:15], rssi, time)
            if r.status == OK and r.sos:
                self._observe(r.uid)
                first = self.last_sos.get(r.uid)
                if first is None or time - first[0] > 60.0:
                    first = self.last_sos[r.uid] = [time, 1, self._log(time, "SOS", r.uid, r.location, ""), False]
                    self._check_sos_jump(r.uid, time, r.location)
                    self._open_incident(r.uid, r.emergency, r.location, time)
                else:
                    first[1] += 1
                    self._update_incident(r.uid, r.emergency, r.location, time)
                e = first[2]                          # later poles refine where the alarm is shown
                e.pole = r.location
                inc = self.dispatcher.open_for(r.uid)
                kind = inc.name if inc else NAMES[r.emergency]
                e.detail = f"{kind.upper()} priority alarm, MIC verified; heard by {first[1]} pole(s), strongest here"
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
            for uid in sorted(self._at.get(pole, ())):
                if any(rid in bloom for rid in self._window_ids(uid, time)):
                    self.registry.location[uid] = (pole, time)
                    self.registry.stale.discard(uid)
                    self._observe(uid)
                else:
                    self.registry.stale.add(uid)
                    self._changed(uid)
        elif fport == FPORT_DEPARTURES:
            # Optional (the paper recommends dropping departure lists): a listed pseudonym makes a location stale.
            gone = {bytes(payload[i:i + 4]) for i in range(0, len(payload) - len(payload) % 4, 4)}
            for uid in self._at.get(pole, ()):
                if gone & set(self._window_ids(uid, time)):
                    self._changed(uid)
                    self.registry.stale.add(uid)
        self._check_families(time)
        return self.events[before:]

    # ------------------------------------------------------------ emergencies
    def _wake(self, time, uid, command) -> bool:
        """Queue a signed command for the poles around a wearable: a buzz, a 'help is coming' light. False if the
        wearable has never been located, so there are no poles to reach it through."""
        if self.location_state(uid, time) in ("unknown", "stale"):
            return False
        poles = self.trek.neighbourhood(self.registry.location[uid][0])
        tokens = tuple(wake_token(self.registry.tags[uid].key, c, command)
                       for c in self.registry.current_slots(uid, time))
        self.wakes.append((time, uid, poles, tokens))
        return True

    def _family(self, uid, role):
        tag = self.registry.tags[uid]
        return [t for t in self.registry.members(tag.family) if t.role == role]

    def _dispatch(self, inc, time, exclude=(), kinds=None) -> None:
        roles = kinds or self.dispatcher.needs(inc)
        for role in roles:
            inc.deadlines.setdefault(role, time + self.dispatcher.escalate_s)
        chosen = self.dispatcher.choose(inc, exclude, roles)
        for role in roles:
            if not any(post.kind == role for _, post in chosen):
                self._log(time, "UNSTAFFED", inc.uid, inc.target_pole, f"incident {inc.iid}: no free {role} post")
        for d, post in chosen:
            inc.sent.append((time, post.name))
            self._log(time, "DISPATCH", inc.uid, post.pole, f"incident {inc.iid} ({inc.name}): {post.name} sent to "
                      f"pole {inc.target_pole}, {d:.0f} m along the track")

    def report_missing(self, uid, child, time):
        """Operator-confirmed search, separate from a caller's personal HELP."""
        tag = self.registry.tags[uid]
        if tag.role != "parent" or child not in {t.uid for t in self._family(uid, "band") if t.profile != "elder"}:
            raise ValueError("Select a child in this guardian's family")
        existing = next((i for i in self.dispatcher.incidents if i.lost_child == child and i.closed is None), None)
        if existing:
            return existing
        if self.location_state(child, time) != "recent":
            self._log(time, "SEARCH_REVIEW", uid, None, "Child location uncertain. Operator search required")
            return None
        target = self.registry.location[child][0]
        caller = self.registry.location.get(uid, (None,))[0]
        inc = self.dispatcher.open(uid, HELP, caller, time, target, child)
        self._wake(time, child, CMD_SEPARATION)
        self._dispatch(inc, time)
        return inc

    def _open_incident(self, uid, kind, pole, time) -> None:
        """A wearable HELP always goes to the caller, even during a family search."""
        if self.dispatcher.open_for(uid) is not None:
            self._update_incident(uid, kind, pole, time)
            return
        tag = self.registry.tags[uid]
        inc = self.dispatcher.open(uid, kind, pole, time)
        self._dispatch(inc, time)
        if tag.role != "parent":                             # tell the family's adult, wherever they are
            for p in self._family(uid, "parent"):
                where = self.registry.location.get(p.uid, (None,))[0]
                if self._wake(time, p.uid, CMD_NOTIFY_PARENT):
                    self._log(time, "NOTIFY_PARENT", p.uid, where, f"incident {inc.iid}: {NAMES[kind]} SOS from "
                              f"{uid} at pole {pole}; parent buzz queued")
                else:
                    self._log(time, "NOTIFY_PARENT", p.uid, None, f"incident {inc.iid}: parent location unknown or stale; "
                              "it cannot be reached, call the guardian's phone on file")

    def _update_incident(self, uid, kind, pole, time) -> None:
        """A later copy of the same SOS: a better pole, or a HELP upgraded to MEDICAL by a second hold."""
        inc = self.dispatcher.open_for(uid)
        if inc is None:
            self._open_incident(uid, kind, pole, time)
            return
        if inc.target_pole != pole:
            self._log(time, "RETARGET", uid, pole, f"incident {inc.iid}: updated response location")
            for role, (ack, name) in inc.acknowledgements.items():
                if role in inc.arrival_due:
                    post = next(p for p in self.dispatcher.posts if p.name == name)
                    travel = self.trek.distance(post.pole, pole) / P["responder_speed_mps"]
                    inc.arrival_due[role] = ack + travel + self.dispatcher.escalate_s
        inc.pole = inc.target_pole = pole
        if kind in (MEDICAL, FALL) and inc.kind == HELP:
            inc.kind = kind
            self._dispatch(inc, time, kinds=["medical"])

    def tick(self, time: float, check_families=True) -> None:
        """Advance even without uplinks. A live caller must run this on a timer."""
        while self._expiry and self._expiry[0][0] <= time:
            _, uid, observed = heapq.heappop(self._expiry)
            if self.registry.location.get(uid, (None, None))[1] == observed:
                self.registry.stale.add(uid)
                self._changed(uid)
        if check_families:
            self._check_families(time)
        while due := self.dispatcher.due(time):
            when, iid, role = due[0]
            inc = self.dispatcher.incidents[iid - 1]
            if not inc.stages.get(role):
                inc.stages[role] = 1
                inc.deadlines[role] = when + self.dispatcher.escalate_s
                self._log(when, "ESCALATE", inc.uid, inc.target_pole, f"incident {iid}: next {role} post requested")
                self._dispatch(inc, when, kinds=[role])
            else:
                inc.stages[role] = 2
                del inc.deadlines[role]
                self._log(when, "ESCALATE", inc.uid, inc.target_pole, f"incident {iid}: {role} supervisor alerted")

        for inc in self.dispatcher.incidents:
            if inc.closed is not None:
                continue
            for role, deadline in list(inc.arrival_due.items()):
                if time >= deadline:
                    del inc.arrival_due[role]
                    inc.overdue.add(role)
                    self._log(deadline, "OVERDUE", inc.uid, inc.target_pole,
                              f"incident {inc.iid}: {role} arrival unconfirmed, supervisor review required")

    def _incident(self, iid):
        if not 1 <= iid <= len(self.dispatcher.incidents):
            raise ValueError("Unknown incident")
        return self.dispatcher.incidents[iid - 1]

    def acknowledge(self, iid: int, time: float, by: str = "") -> None:
        """Accept one dispatched service, using its post name or an unambiguous role."""
        inc = self._incident(iid)
        if inc.closed is not None:
            raise ValueError("Closed incident")
        names = {n for t, n in inc.sent if t <= time}
        posts = [p for p in self.dispatcher.posts if p.name in names and by in (p.name, p.kind, "")]
        if len(posts) != 1:
            raise ValueError("Specify an assigned post")
        post = posts[0]
        if post.kind in inc.acknowledgements:
            return
        inc.acknowledgements[post.kind] = (time, post.name)
        inc.deadlines.pop(post.kind, None)
        # Modelled travel time plus one escalation period as a provisional grace period.
        distance = self.trek.distance(post.pole, inc.target_pole)
        inc.arrival_due[post.kind] = time + distance / P["responder_speed_mps"] + self.dispatcher.escalate_s
        queued = self._wake(time, inc.uid, CMD_HELP_COMING)
        status = "notification queued" if queued else "notification unavailable"
        self._log(time, "ACK", inc.uid, inc.target_pole, f"incident {iid}: {post.name} acknowledged, {status}")

    def arrive(self, iid, time, role):
        inc = self._incident(iid)
        if inc.closed is not None or role not in inc.acknowledgements or time < inc.acknowledgements[role][0]:
            raise ValueError("An active acknowledged assignment is required")
        if role not in inc.arrivals:
            inc.arrivals[role] = time
            inc.arrival_due.pop(role, None)
            inc.overdue.discard(role)
            self._log(time, "ON_SCENE", inc.uid, inc.target_pole, f"incident {iid}: {role} arrived")

    def close(self, iid: int, time: float, outcome: str = "resolved") -> None:
        inc = self._incident(iid)
        if inc.closed is None:
            inc.closed = (time, outcome)
            self._log(time, "CLOSED", inc.uid, inc.target_pole, f"incident {iid}: {outcome}")

    # ------------------------------------------------------------ data retention
    def end_journey(self, uid, time, reason="returned"):
        """End an expired or lost journey even when the wearable never comes back."""
        if reason not in {"returned", "lost", "expired"}:
            raise ValueError("Unknown journey outcome")
        if uid in self.registry.tags:
            self._log(time, "JOURNEY_END", uid, None, reason)
            self.return_band(uid, time)

    def return_band(self, uid: str, time: float) -> None:
        """The band is handed back at the exit: it stops resolving at once, and its trail is kept only until purge."""
        if uid not in self.registry.tags:
            return
        family = self.registry.tags[uid].family
        self._changed(uid)
        # Confirmation time belongs to this roster, not to its remaining subset.
        self.pending.pop(family, None)
        if uid in self._indexed:
            self._at[self._indexed.pop(uid)].discard(uid)
        self.returned[uid] = time
        self.registry.unregister(uid)
        self._expiry = [item for item in self._expiry if item[1] != uid]
        heapq.heapify(self._expiry)
        if family not in self.registry.families:
            self.pending.pop(family, None)
            self.separated.discard(family)
            self._dirty.discard(family)
            for event in self.events:
                if event.uid == family:
                    event.uid = None

    def purge(self, now: float, retention_s: float | None = None) -> int:
        """Delete everything about bands returned at least `retention_s` ago (72 h by default): their track, alarms and
        wake commands, and their identifier in the event log. Returns how many bands were forgotten."""
        keep = P["retention_s"] if retention_s is None else retention_s
        gone = {u for u, t in self.returned.items() if now - t >= keep}
        for u in gone:
            self.track.pop(u, None)
            self.last_sos.pop(u, None)
            self.returned.pop(u, None)
        self.wakes = [w for w in self.wakes if w[1] not in gone]
        for e in self.events:
            if e.uid in gone:
                e.uid = None
            for u in gone:
                if u in e.detail:
                    e.detail = e.detail.replace(u, "a returned band")
        for inc in self.dispatcher.incidents:
            if inc.uid in gone:
                inc.uid = "a returned band"
            if inc.closed:
                t, outcome = inc.closed
                for u in gone:
                    outcome = outcome.replace(u, "a returned band")
                inc.closed = t, outcome
            if inc.lost_child in gone:
                inc.lost_child = "a returned band"
        return len(gone)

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
        self._observe(uid)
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

        With an incomplete roster, return a bound only when it proves the relevant
        threshold comparison. A missing guardian can lower the score and a missing
        dependent can raise it. Otherwise return None and hold the alert state.
        """
        loc, stale = self.registry.location, self.registry.stale
        members = self.registry.members(family)
        fresh = [t for t in members if t.uid in loc and t.uid not in stale]
        parents = [t.uid for t in fresh if t.role == "parent"]
        bands = [t.uid for t in fresh if t.role != "parent"]
        if not parents or not bands:
            return None
        d = max(min(self.trek.distance(loc[b][0], loc[p][0]) for p in parents) for b in bands)
        if len(fresh) == len(members):
            return d
        missing_parent = any(t.role == "parent" and (t.uid not in loc or t.uid in stale) for t in members)
        missing_band = any(t.role != "parent" and (t.uid not in loc or t.uid in stale) for t in members)
        if d >= P["separation_alert_m"] and not missing_parent:
            return d
        if d < P["separation_alert_m"] / 2 and not missing_band:
            return d
        return None

    def _check_families(self, time: float) -> None:
        families = self._dirty.union(self.pending)
        self._dirty.clear()
        for family in sorted(families):
            if family not in self.registry.families:
                self.separated.discard(family)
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
                for t in self.registry.members(family):
                    self._wake(time, t.uid, CMD_SEPARATION)
                self._log(time, "SEPARATION", family, None,
                          f"observed gap {d:.0f} m along the track; wake commands queued")
            elif d < P["separation_alert_m"]:
                self.pending.pop(family, None)
            if d < P["separation_alert_m"] / 2 and family in self.separated:
                self.separated.discard(family)
                self._log(time, "REUNITED", family, None, f"observed gap {d:.0f} m along the track")
