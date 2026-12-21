"""Emergencies: what kind, who is sent, and how long until someone is there.

The wristband has always had an SOS button. This module adds what happens around it:

* **Kind.** Two bits of the sealed status byte say what the emergency is: HELP (lost or unsafe), MEDICAL, or FALL
  (raised by the band itself). They are sealed, so a listener on the route learns that someone is calling SOS (the
  header bit, which poles need) but not that it is medical. Old frames have the bits at zero and read as HELP.
* **Pressing.** `PressDecoder`: a hold of 2 s raises HELP; a second 2 s hold within 3 s of letting go upgrades it to
  MEDICAL. Short taps do nothing, so a child playing with the band does not raise an alarm. HELP is never delayed
  to wait for a possible second hold: it goes at once and is upgraded.
* **Falling.** `FallDetector`: a hard impact followed by 10 s of lying still starts a 20 s warning (the band buzzes);
  a press cancels it, otherwise the band raises FALL. Thresholds are assumed; nothing here is measured.
* **Sending someone.** `Posts` places guard posts along the route and medical posts at a few points.
  `Dispatcher` turns a verified SOS into an incident: HELP goes to the nearest guard post, MEDICAL and FALL to the
  nearest available medical post and guard. A guardian's HELP always routes to that caller.
  A separate operator-confirmed report opens a child search. Each requested service escalates independently.
* **How long.** `simulate_response` adds the radio (the SOS simulation), the wait for a responder to acknowledge,
  and the walk along the route.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from .params import P
from .trek import Trek

HELP, MEDICAL, FALL = 0, 1, 2
NAMES = {HELP: "help", MEDICAL: "medical", FALL: "fall"}
EMERGENCY_SHIFT = 5                       # status bits 5-6; bit 7 stays zero


# ---------------------------------------------------------------- the band: pressing and falling
@dataclass
class PressDecoder:
    """Turns button holds into emergency events. Feed it (press, release) times in seconds."""
    hold_s: float = P["sos_hold_s"]
    second_within_s: float = P["sos_second_within_s"]

    def decode(self, presses: list[tuple[float, float]]) -> list[tuple[float, int]]:
        """[(time, kind)]: HELP at the end of the first long hold, MEDICAL if a second long hold follows in time."""
        out, last_long_release = [], None
        for down, up in sorted(presses):
            if up - down < self.hold_s:
                continue                                      # a tap: ignored
            t = down + self.hold_s
            if last_long_release is not None and down - last_long_release <= self.second_within_s:
                out.append((t, MEDICAL))
                last_long_release = None
                continue
            out.append((t, HELP))
            last_long_release = up
        return out


@dataclass
class FallDetector:
    """Impact, then stillness, then a warning the wearer can cancel. Feed it accelerometer magnitudes in g."""
    impact_g: float = P["fall_impact_g"]
    still_s: float = P["fall_still_s"]
    still_tol_g: float = P["fall_still_tol_g"]
    cancel_s: float = P["fall_cancel_s"]

    def run(self, samples: list[tuple[float, float]], presses: list[float] = ()) -> list[tuple[float, str]]:
        """[(time, what)] with what in IMPACT, WARN, CANCELLED, MOVED, FALL_SOS."""
        out, state, t_mark = [], "idle", 0.0
        for t, g in samples:
            if state == "idle":
                if g >= self.impact_g:
                    state, t_mark = "impact", t
                    out.append((t, "IMPACT"))
            elif state == "impact":
                if t - t_mark < 0.5:
                    continue                                  # the impact itself rings for a moment
                if abs(g - 1.0) > self.still_tol_g:
                    state = "idle"
                    out.append((t, "MOVED"))                  # got up: no alarm
                elif t - t_mark >= 0.5 + self.still_s:
                    state, t_mark = "warn", t
                    out.append((t, "WARN"))
            elif state == "warn":
                if any(t_mark <= p <= t for p in presses):
                    state = "idle"
                    out.append((t, "CANCELLED"))
                elif t - t_mark >= self.cancel_s:
                    state = "idle"
                    out.append((t, "FALL_SOS"))
        return out

    def delay_s(self) -> float:
        """From impact to the band starting its FALL SOS, if nobody cancels."""
        return 0.5 + self.still_s + self.cancel_s


# ---------------------------------------------------------------- the route: where help waits
@dataclass(frozen=True)
class Post:
    name: str
    kind: str        # "guard" or "medical"
    pole: int


def _spread(trek: Trek, spacing: float, kind: str) -> list[Post]:
    posts = []
    for seg in trek.first:
        ids = list(range(trek.first[seg], trek.last[seg] + 1))
        length = trek.pole(ids[-1]).along_m + trek.pole(ids[0]).along_m
        n = max(1, round(length / spacing))
        for k in range(n):
            target = (k + 0.5) * length / n
            pid = min(ids, key=lambda i: abs(trek.pole(i).along_m - target))
            posts.append(Post(f"{kind} {seg} {k + 1}", kind, pid))
    return posts


def default_posts(trek: Trek, guard_spacing_m: float | None = None, medical_spacing_m: float | None = None) -> list[Post]:
    """Guard posts every `guard_spacing_m` along each segment (at least one per segment). Medical posts at the base,
    the two hubs, the middle of each upper branch and the top, or, with `medical_spacing_m`, spread like the guards.
    Schematic: not the real route's posts."""
    posts = _spread(trek, P["guard_post_spacing_m"] if guard_spacing_m is None else guard_spacing_m, "guard")
    if medical_spacing_m:
        return posts + _spread(trek, medical_spacing_m, "medical")

    def mid(seg):
        return (trek.first[seg] + trek.last[seg]) // 2
    for name, pid in (("medical Banganga", trek.first["old-track"]), ("medical Adhkuwari", mid("adhkuwari")),
                      ("medical Himkoti", mid("himkoti")), ("medical Sanjichhat", mid("sanjichhat")),
                      ("medical Bhawan", mid("bhawan")), ("medical Bhairon Ghati", trek.last["bhairon"])):
        posts.append(Post(name, "medical", pid))
    return posts


# ---------------------------------------------------------------- the control room: incidents
@dataclass
class Incident:
    iid: int
    uid: str
    kind: int
    pole: int | None
    raised: float
    target_pole: int                      # where responders go: the caller, or the lost child
    lost_child: str | None = None
    sent: list = field(default_factory=list)          # [(time, post name)]
    acknowledgements: dict = field(default_factory=dict)  # role -> (time, responder)
    deadlines: dict = field(default_factory=dict)         # role -> next escalation
    stages: dict = field(default_factory=dict)
    arrivals: dict = field(default_factory=dict)
    arrival_due: dict = field(default_factory=dict)
    overdue: set = field(default_factory=set)
    closed: tuple | None = None                       # (time, outcome)

    @property
    def name(self) -> str:
        return "lost child" if self.lost_child else NAMES[self.kind]


@dataclass
class Dispatcher:
    """Chooses responders for an incident and escalates when nobody answers."""
    trek: Trek
    posts: list = None
    escalate_s: float = P["escalate_s"]
    incidents: list = field(default_factory=list)
    unavailable: set = field(default_factory=set)

    def __post_init__(self):
        if self.posts is None:
            self.posts = default_posts(self.trek)

    def nearest(self, pole: int, kind: str, exclude=()) -> list[tuple[float, Post]]:
        d = self.trek.distances_from(pole)
        choices = ((d[p.pole], p) for p in self.posts if p.kind == kind
                   and p.name not in exclude and p.name not in self.unavailable)
        return sorted(choices, key=lambda item: (item[0], item[1].name))

    def needs(self, inc: Incident) -> list[str]:
        return ["medical", "guard"] if inc.kind in (MEDICAL, FALL) else ["guard"]

    def choose(self, inc: Incident, exclude=(), kinds=None) -> list[tuple[float, Post]]:
        out = []
        for kind in kinds or self.needs(inc):
            candidates = {p.name for p in self.posts if p.kind == kind}
            busy = {name for i in self.incidents if i.closed is None for _, name in i.sent
                    if name in candidates
                    and (kind not in i.acknowledgements or i.acknowledgements[kind][1] == name)}
            near = self.nearest(inc.target_pole, kind, busy.union(exclude))
            if near:
                out.append(near[0])
        return out

    def open(self, uid: str, kind: int, pole: int | None, t: float, target_pole: int | None = None,
             lost_child: str | None = None) -> Incident:
        inc = Incident(len(self.incidents) + 1, uid, kind, pole, t, pole if target_pole is None else target_pole,
                       lost_child)
        self.incidents.append(inc)
        return inc

    def open_for(self, uid: str) -> Incident | None:
        return next((i for i in reversed(self.incidents) if i.uid == uid and i.closed is None and not i.lost_child), None)

    def due(self, t: float):
        """One timer per requested service, including when no post was available."""
        return sorted((deadline, i.iid, role) for i in self.incidents if i.closed is None
                      for role, deadline in i.deadlines.items() if deadline <= t)


# ---------------------------------------------------------------- how long until someone is there
def simulate_response(trials: int = 20000, seed: int = 0, guard_spacing_m: float | None = None,
                      medical_spacing_m: float | None = None, ack_mean_s: float | None = None, p_no_ack: float | None = None,
                      speed_mps: float | None = None, tags: int = 3000, samples: bool = False) -> dict:
    """Seconds from the button (or the impact) until a responder is beside the caller.

    For each trial: the caller stands at a random pole; the SOS takes a time drawn from the SOS simulation (one
    forwarding pole, the 3,000-wearable surge); the nearest suitable post acknowledges after an exponential wait;
    with probability `p_no_ack` it does not, and after `escalate_s` the next post is sent and acknowledges in the
    same way; the responder then walks the track distance. Everything after the radio is an assumption, so the
    result is a design tool: it shows which term dominates, not how fast a real team is.
    """
    from .simulate import simulate_sos
    rng = np.random.default_rng(seed)
    trek = Trek()
    disp = Dispatcher(trek, default_posts(trek, guard_spacing_m, medical_spacing_m))
    ack = P["responder_ack_mean_s"] if ack_mean_s is None else ack_mean_s
    miss = P["responder_no_ack_p"] if p_no_ack is None else p_no_ack
    v = P["responder_speed_mps"] if speed_mps is None else speed_mps
    radio = simulate_sos(tags=tags, trials=trials, seed=seed, samples=True)["samples"]
    # Undelivered alarms cannot meet an end-to-end deadline.
    if not radio.size:
        raise ValueError("No delivered alarms to estimate conditional latency")
    delivered = radio.size / trials
    radio = rng.choice(radio, trials)
    poles = rng.integers(1, len(trek.poles) + 1, trials)
    near = {}                                              # pole -> {kind: [first, second] distances}
    for pid in set(poles.tolist()):
        d = trek.distances_from(pid)
        near[pid] = {k: sorted(d[p.pole] for p in disp.posts if p.kind == k)[:2] for k in ("guard", "medical")}
    out = {}
    for kind in ("guard", "medical"):
        d1 = np.array([near[p][kind][0] for p in poles])
        d2 = np.array([near[p][kind][1] for p in poles])
        missed = rng.random(trials) < miss
        wait = rng.exponential(ack, trials)
        wait = np.where(missed, disp.escalate_s + rng.exponential(ack, trials), wait)
        dist = np.where(missed, d2, d1)
        total = radio + wait + dist / v
        if samples:
            out.setdefault("samples", {})[kind] = total
        out[kind] = dict(median_s=float(np.median(total)), p95_s=float(np.percentile(total, 95)),
                         within_5min=delivered * float((total <= 300).mean()),
                         within_10min=delivered * float((total <= 600).mean()), delivered=delivered,
                         walk_median_m=float(np.median(dist)), walk_share=float(np.median((dist / v) / total)),
                         radio_share=float(np.median(radio / total)), escalated=float(missed.mean()))
    fall = FallDetector().delay_s()
    out["fall_median_s"] = out["medical"]["median_s"] + fall
    out["fall_delay_s"] = fall
    out["radio_median_s"] = float(np.median(radio))
    out["posts"] = dict(guard=sum(p.kind == "guard" for p in disp.posts),
                        medical=sum(p.kind == "medical" for p in disp.posts))
    out["guard_spacing_m"] = P["guard_post_spacing_m"] if guard_spacing_m is None else guard_spacing_m
    out["medical_spacing_m"] = medical_spacing_m
    return out


def spacing_sweep(spacings=(500.0, 1000.0, 2000.0), trials: int = 20000, seed: int = 0,
                  kind: str = "guard") -> list[dict]:
    """Median and 95th-percentile time to a responder for several post spacings (guard or medical posts)."""
    rows = []
    for s in spacings:
        r = simulate_response(trials=trials, seed=seed, **{f"{kind}_spacing_m": s})
        rows.append(dict(spacing_m=s, posts=r["posts"][kind], median_s=r[kind]["median_s"],
                         p95_s=r[kind]["p95_s"], within_5min=r[kind]["within_5min"],
                         within_10min=r[kind]["within_10min"]))
    return rows


def as_minutes(s: float) -> str:
    return f"{math.floor(s / 60)} min {round(s % 60):02d} s"
