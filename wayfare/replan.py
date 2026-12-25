"""Replanning mid-trip: snapshot, let Claude rewrite the rest of the plan, then
record exactly what changed and why, so plan-vs-actual stays honest."""
from __future__ import annotations

import datetime as dt
import json

from . import model


def remaining(trip: dict, at: dt.datetime) -> list[dict]:
    out = []
    for day, b in model.iter_blocks(trip):
        s, e = model.block_times(trip, day, b)
        if e > at and b.get("status", "planned") in ("planned", "changed", "added"):
            out.append({"date": day["date"], **{k: b.get(k) for k in ("id", "start", "end", "kind", "title", "chosen")}})
    return out


def brief(trip: dict, at: dt.datetime, trigger: str) -> dict:
    """Everything needed to replan well, in one object."""
    since = at - dt.timedelta(hours=36)
    log = [l for l in trip.get("log", []) if model.parse_at(trip, l["at"]) >= since]
    fb = trip.get("feedback", [])
    return {
        "trigger": trigger,
        "at": at.isoformat(timespec="minutes"),
        "party": trip.get("party", []),
        "constraints": trip.get("constraints", {}),
        "fixed": [b for b in trip.get("bookings", []) if not b.get("flexible", False)],
        "remaining": remaining(trip, at),
        "recent_log": log,
        "liked": [f for f in fb if int(f["rating"]) >= 4],
        "disliked": [f for f in fb if int(f["rating"]) <= 2],
        "must": trip.get("constraints", {}).get("must", []),
    }


def _index(trip: dict) -> dict:
    return {b["id"]: (d["date"], b) for d, b in model.iter_blocks(trip)}


def diff(before: dict, after: dict) -> list[dict]:
    a, b = _index(before), _index(after)
    out = []
    for bid in a.keys() - b.keys():
        out.append({"change": "removed", "id": bid, "title": a[bid][1].get("title"), "date": a[bid][0]})
    for bid in b.keys() - a.keys():
        out.append({"change": "added", "id": bid, "title": b[bid][1].get("title"), "date": b[bid][0],
                    "start": b[bid][1].get("start")})
    for bid in a.keys() & b.keys():
        (d0, x), (d1, y) = a[bid], b[bid]
        if (d0, x.get("start"), x.get("end")) != (d1, y.get("start"), y.get("end")):
            out.append({"change": "moved", "id": bid, "title": y.get("title"),
                        "from": f"{d0} {x.get('start')}", "to": f"{d1} {y.get('start')}"})
        if x.get("chosen") != y.get("chosen") and y.get("chosen"):
            out.append({"change": "switched", "id": bid, "title": y.get("title"), "from": x.get("chosen"),
                        "to": y.get("chosen")})
        if y.get("status") == "skipped" and x.get("status") != "skipped":
            out.append({"change": "dropped", "id": bid, "title": y.get("title"), "date": d1})
    order = {"removed": 0, "dropped": 1, "moved": 2, "switched": 3, "added": 4}
    return sorted(out, key=lambda c: (order[c["change"]], c.get("date", ""), c["id"]))


def begin(path: str, trigger: str, at: dt.datetime) -> tuple[str, dict]:
    trip = model.load(path)
    snap = model.snapshot(path, trip, "pre-replan")
    return snap, brief(trip, at, trigger)


def commit(path: str, why: str, trigger: str | None = None, at: dt.datetime | None = None) -> dict:
    snap = model.latest_snapshot(path, "pre-replan")
    if not snap:
        raise SystemExit("no pre-replan snapshot: run `wayfare replan <trip> --trigger ...` first")
    with open(snap) as f:
        before = json.load(f)
    trip = model.load(path)
    changes = diff(before, trip)
    errs = model.validate(trip)
    if errs:
        raise SystemExit("the edited plan has problems, fix them before committing:\n  " + "\n  ".join(errs))
    entry = {"at": (at or model.now(trip)).isoformat(timespec="minutes"), "trigger": trigger or "", "why": why,
             "changes": changes, "snapshot": snap.split("/history/")[-1]}
    trip.setdefault("replans", []).append(entry)
    model.save(path, trip)
    return entry
