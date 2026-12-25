"""Build a self-contained training replay. Only the public demonstration pair is used."""
import json
from pathlib import Path

from rakshasutra.cli import read_log
from rakshasutra.server import ControlRoom
from rakshasutra.simulate import demo_registry

ROOT = Path(__file__).resolve().parents[1]


def snapshots(confirm):
    room = ControlRoom(demo_registry()[0], separation_confirm_s=confirm)
    result = []
    for row in read_log(ROOT / "examples/adhkuwari_separation.csv"):
        t = row["time_s"]
        events = room.on_uplink(t, row["pole"], row["fport"], row["payload"])
        positions = []
        for uid in ("band-0421", "tag-0421"):
            pole, seen = room.registry.location.get(uid, (None, t))
            positions.append([pole, room.trek.pole(pole).segment if pole else "",
                              round(t - seen), room.location_state(uid, t)])
        result.append(dict(t=round(t, 2), positions=positions, poles=len(room.pole_seen),
                           state="Separated" if room.separated else "Confirming" if room.pending else
                           "Unknown" if room.separation_m("family-0421") is None else "Within threshold",
                           events=[[e.kind, e.detail, round(e.time, 1)] for e in events if e.kind != "ARRIVED"]))
    return result


def build(nav, reuse=False):
    target = ROOT / "docs/drill.html"
    if reuse:
        old = target.read_text(encoding="utf-8")
        data = old.split("const streams=", 1)[1].split(";\n", 1)[0]
        json.loads(data)
    else:
        data = json.dumps([snapshots(0), snapshots(30)], separators=(",", ":")).replace("</", "<\\/")
    page = (ROOT / "demo/drill.html").read_text(encoding="utf-8")
    target.write_bytes(page.replace("{{NAV}}", nav).replace("/*DATA*/", data).encode())


if __name__ == "__main__":
    from build_web import navigation
    build(navigation("drill"))
