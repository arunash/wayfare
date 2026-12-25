"""During the trip: where are we in the plan, what's nearby, plan vs actual."""
from __future__ import annotations

import datetime as dt

from . import model


def status_at(trip: dict, at: dt.datetime, here: tuple[float, float] | None = None) -> dict:
    """The current block, the next ones today, and nearby alternatives for each."""
    cur, upcoming = None, []
    for day, b in model.iter_blocks(trip):
        if b.get("status") == "skipped":
            continue
        s, e = model.block_times(trip, day, b)
        if s <= at < e:
            cur = (day, b, s, e)
        elif s >= at and s.date() == at.date():
            upcoming.append((day, b, s, e))
    upcoming.sort(key=lambda x: x[2])
    if here is None and cur:
        here = model.where(cur[1])

    def opts(b):
        res = []
        for c in b.get("choices", []):
            r = {"name": c.get("name"), "why": c.get("why", ""), "tags": c.get("tags", []), "price": c.get("price", ""),
                 "chosen": c.get("name") == (b.get("chosen") or (b.get("choices") or [{}])[0].get("name"))}
            if here and c.get("lat") is not None:
                km = model.haversine_km(here, (c["lat"], c["lon"]))
                r["km"], r["walk_min"] = round(km, 2), model.walk_min(km)
            res.append(r)
        return sorted(res, key=lambda r: (not r["chosen"], r.get("km", 99)))

    def pack(x):
        if not x:
            return None
        day, b, s, e = x
        return {"id": b["id"], "title": b.get("title"), "kind": b.get("kind"), "start": s.strftime("%H:%M"),
                "end": e.strftime("%H:%M"), "status": b.get("status", "planned"), "choices": opts(b),
                "minutes_left" if x is cur else "starts_in": round(((e - at) if x is cur else (s - at)).total_seconds() / 60)}

    return {"at": at.isoformat(timespec="minutes"), "here": here, "current": pack(cur), "next": [pack(u) for u in upcoming[:3]]}


def scorecard(trip: dict, upto: dt.datetime | None = None) -> dict:
    """Plan vs actual, per day and overall, plus how recommendations were rated."""
    days = []
    tot = {"planned": 0, "done": 0, "skipped": 0, "changed": 0, "added": 0, "drift": []}
    for day in trip.get("days", []):
        c = {"date": day["date"], "planned": 0, "done": 0, "skipped": 0, "changed": 0, "added": 0, "drift": []}
        for b in day.get("blocks", []):
            s, _ = model.block_times(trip, day, b)
            if upto and s > upto:
                continue
            st = b.get("status", "planned")
            if st != "added":
                c["planned"] += 1
            c[st] = c.get(st, 0) + (0 if st == "planned" else 1)
            a = b.get("actual") or {}
            if a.get("start"):
                c["drift"].append(round((model.parse_at(trip, f"{day['date']}T{a['start']}") - s).total_seconds() / 60))
        for k in ("planned", "done", "skipped", "changed", "added"):
            tot[k] += c[k]
        tot["drift"] += c["drift"]
        c["avg_drift_min"] = round(sum(c["drift"]) / len(c["drift"])) if c["drift"] else None
        days.append(c)
    fb = trip.get("feedback", [])
    by_kind: dict[str, list[int]] = {}
    kinds = {b["id"]: b.get("kind") for _, b in model.iter_blocks(trip)}
    for f in fb:
        by_kind.setdefault(kinds.get(f.get("block"), "other"), []).append(int(f["rating"]))
    ratings = {k: round(sum(v) / len(v), 1) for k, v in by_kind.items()}
    loved = [f for f in fb if int(f["rating"]) >= 5]
    missed = [f for f in fb if int(f["rating"]) <= 2]
    done_share = (tot["done"] + tot["changed"]) / tot["planned"] if tot["planned"] else 0
    return {"days": days, "total": {k: v for k, v in tot.items() if k != "drift"},
            "avg_drift_min": round(sum(tot["drift"]) / len(tot["drift"])) if tot["drift"] else None,
            "kept_share": round(done_share, 2), "ratings_by_kind": ratings, "loved": loved, "missed": missed,
            "replans": len(trip.get("replans", []))}


def add_log(trip: dict, text: str, source: str = "chat", at: dt.datetime | None = None, **extra) -> dict:
    entry = {"at": (at or model.now(trip)).isoformat(timespec="minutes"), "source": source, "text": text}
    entry.update({k: v for k, v in extra.items() if v is not None})
    trip.setdefault("log", []).append(entry)
    return entry


def add_feedback(trip: dict, block_id: str, rating: int, note: str = "", choice: str | None = None,
                 at: dt.datetime | None = None) -> dict:
    model.find_block(trip, block_id)
    if not 1 <= rating <= 5:
        raise ValueError("rating must be 1-5")
    f = {"at": (at or model.now(trip)).isoformat(timespec="minutes"), "block": block_id, "rating": rating, "note": note}
    if choice:
        f["choice"] = choice
    trip.setdefault("feedback", []).append(f)
    return f


def set_status(trip: dict, block_id: str, status: str, start: str | None = None, end: str | None = None,
               note: str | None = None) -> dict:
    if status not in model.STATUSES:
        raise ValueError(f"status must be one of {sorted(model.STATUSES)}")
    _, b = model.find_block(trip, block_id)
    b["status"] = status
    if start or end or note:
        a = b.setdefault("actual", {})
        if start:
            a["start"] = start
        if end:
            a["end"] = end
        if note:
            a["note"] = note
    return b
