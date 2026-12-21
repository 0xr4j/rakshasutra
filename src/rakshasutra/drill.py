"""Restartable **synthetic** control-room drills. No real registry, network or wearable keys."""
from __future__ import annotations

import json
import math
import sqlite3
from contextlib import closing

from .server import ControlRoom
from .simulate import demo_registry

ACTIONS = {
    "gateway": {"uplink", "tick"},
    "operator": {"search", "close", "end"},
    "guard": {"ack", "arrive"},
    "medical": {"ack", "arrive"},
}


class Drill:
    """Single-writer rehearsal log. Roles are input labels, not user authentication."""

    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db:
            db.execute("CREATE TABLE IF NOT EXISTS journal (id TEXT PRIMARY KEY, body TEXT NOT NULL)")
        self.restore()

    def restore(self):
        self.room = ControlRoom(demo_registry()[0], separation_confirm_s=30)
        self.time = 0
        with closing(sqlite3.connect(self.path)) as db:
            for body, in db.execute("SELECT body FROM journal ORDER BY rowid"):
                self._apply(*json.loads(body))

    def record(self, event_id, time, role, action, **args):
        """Replaying an identical gateway event is harmless. Conflicting IDs are errors."""
        if action not in ACTIONS.get(role, set()):
            raise PermissionError(action)
        body = json.dumps([float(time), role, action, args], sort_keys=True, allow_nan=False)
        try:
            with closing(sqlite3.connect(self.path)) as db, db:
                old = db.execute("SELECT body FROM journal WHERE id=?", (event_id,)).fetchone()
                if old:
                    if old[0] != body:
                        raise ValueError("Conflicting event ID")
                    return False
                db.execute("INSERT INTO journal VALUES (?, ?)", (event_id, body))
                self._apply(*json.loads(body))
        except Exception:
            self.restore()
            raise
        return True

    def _apply(self, time, role, action, args):
        if not math.isfinite(time) or time < self.time:
            raise ValueError("Supply monotonic arrival times")
        room = self.room
        if action == "uplink":
            room.on_uplink(time, args["pole"], args["fport"], bytes.fromhex(args["payload"]))
        else:
            room.tick(time)
            if action == "search":
                room.report_missing(args["parent"], args["child"], time)
            elif action == "ack":
                if not any(p.name == args["post"] and p.kind == role for p in room.dispatcher.posts):
                    raise PermissionError("Wrong service")
                room.acknowledge(args["iid"], time, args["post"])
            elif action == "arrive":
                room.arrive(args["iid"], time, role)
            elif action == "close":
                room.close(args["iid"], time, args["outcome"])
            elif action == "end":
                room.end_journey(args["uid"], time, args["reason"])
        room.purge(time)
        self.time = time
