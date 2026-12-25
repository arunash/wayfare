"""The trip file: one JSON document that every phase reads and writes.

A trip lives in its own folder:  <trip>/trip.json  (+ history/, photos/, book/)
See docs/schema.md for every field.
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import math
import os
from zoneinfo import ZoneInfo

BLOCK_KINDS = {"meal", "activity", "transit", "rest", "lodging", "free"}
STATUSES = {"planned", "done", "skipped", "changed", "added"}


def trip_path(p: str) -> str:
    return os.path.join(p, "trip.json") if os.path.isdir(p) else p


def trip_dir(p: str) -> str:
    return p if os.path.isdir(p) else os.path.dirname(os.path.abspath(p))


def load(p: str) -> dict:
    with open(trip_path(p)) as f:
        return json.load(f)


def save(p: str, trip: dict) -> None:
    path = trip_path(p)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(trip, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def tz(trip: dict) -> ZoneInfo:
    return ZoneInfo(trip["trip"].get("tz", "UTC"))


def now(trip: dict) -> dt.datetime:
    return dt.datetime.now(tz(trip))


def parse_at(trip: dict, s: str | None) -> dt.datetime:
    """ISO time; a naive time is read in the destination's time zone."""
    if not s:
        return now(trip)
    t = dt.datetime.fromisoformat(s)
    return t if t.tzinfo else t.replace(tzinfo=tz(trip))


def block_times(trip: dict, day: dict, block: dict) -> tuple[dt.datetime, dt.datetime]:
    d = dt.date.fromisoformat(day["date"])
    z = tz(trip)
    s = dt.datetime.combine(d, dt.time.fromisoformat(block["start"]), z)
    e = dt.datetime.combine(d, dt.time.fromisoformat(block.get("end") or block["start"]), z)
    if e < s:  # runs past midnight
        e += dt.timedelta(days=1)
    return s, e


def iter_blocks(trip: dict):
    for day in trip.get("days", []):
        for b in day.get("blocks", []):
            yield day, b


def find_block(trip: dict, block_id: str):
    for day, b in iter_blocks(trip):
        if b.get("id") == block_id:
            return day, b
    raise KeyError(f"no block with id {block_id!r}")


def chosen(block: dict) -> dict | None:
    """The option the plan currently commits to (or the block's own place)."""
    ch = block.get("choices") or []
    name = block.get("chosen")
    for c in ch:
        if c.get("name") == name:
            return c
    if ch:
        return ch[0]
    return block.get("place")


def where(block: dict) -> tuple[float, float] | None:
    for src in (chosen(block), block.get("place")):
        if src and src.get("lat") is not None and src.get("lon") is not None:
            return float(src["lat"]), float(src["lon"])
    return None


def haversine_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def walk_min(km: float) -> int:
    """City walking with a stroller: ~4 km/h on the ground for a straight-line distance."""
    return round(km * 1.3 / 4.0 * 60)


def snapshot(p: str, trip: dict, label: str) -> str:
    hist = os.path.join(trip_dir(p), "history")
    os.makedirs(hist, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out = os.path.join(hist, f"{stamp}-{label}.json")
    with open(out, "w") as f:
        json.dump(trip, f, indent=2, ensure_ascii=False)
    return out


def latest_snapshot(p: str, label: str | None = None) -> str | None:
    hist = os.path.join(trip_dir(p), "history")
    if not os.path.isdir(hist):
        return None
    fs = sorted(f for f in os.listdir(hist) if f.endswith(".json") and (label is None or f.endswith(f"-{label}.json")))
    return os.path.join(hist, fs[-1]) if fs else None


def validate(trip: dict) -> list[str]:
    """Problems that would break a later phase. Empty list = good."""
    errs: list[str] = []
    t = trip.get("trip", {})
    for k in ("name", "destination", "start", "end", "tz"):
        if not t.get(k):
            errs.append(f"trip.{k} is missing")
    try:
        ZoneInfo(t.get("tz", "UTC"))
    except Exception:
        errs.append(f"trip.tz {t.get('tz')!r} is not an IANA time zone")
    ids = set()
    for day in trip.get("days", []):
        try:
            dt.date.fromisoformat(day["date"])
        except Exception:
            errs.append(f"day {day.get('date')!r}: date must be YYYY-MM-DD")
            continue
        last_end = None
        for b in day.get("blocks", []):
            bid = b.get("id")
            if not bid:
                errs.append(f"{day['date']}: a block has no id ({b.get('title')})")
            elif bid in ids:
                errs.append(f"duplicate block id {bid}")
            ids.add(bid)
            if b.get("kind") not in BLOCK_KINDS:
                errs.append(f"{bid}: kind must be one of {sorted(BLOCK_KINDS)}")
            if b.get("status", "planned") not in STATUSES:
                errs.append(f"{bid}: status must be one of {sorted(STATUSES)}")
            try:
                s, e = block_times(trip, day, b)
            except Exception:
                errs.append(f"{bid}: start/end must be HH:MM")
                continue
            if last_end and s < last_end and b.get("status") != "skipped":
                errs.append(f"{bid}: starts before the previous block ends")
            if b.get("status") != "skipped":
                last_end = e
            if b.get("choices") and b.get("chosen") and b["chosen"] not in {c.get("name") for c in b["choices"]}:
                errs.append(f"{bid}: chosen {b['chosen']!r} is not one of its choices")
    for f in trip.get("feedback", []):
        if f.get("block") and f["block"] not in ids:
            errs.append(f"feedback refers to unknown block {f['block']}")
        if not 1 <= int(f.get("rating", 3)) <= 5:
            errs.append("feedback rating must be 1-5")
    cards = {c["name"] for c in trip.get("wallet", {}).get("cards", [])}
    for item in trip.get("budget", []):
        if item.get("paid_with") and cards and item["paid_with"] not in cards:
            errs.append(f"budget {item.get('item')!r}: paid_with {item['paid_with']!r} is not a card in the wallet")
    return errs


def new_trip(name: str, destination: str, start: str, end: str, tzname: str) -> dict:
    d0, d1 = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    days = [{"date": (d0 + dt.timedelta(days=i)).isoformat(), "theme": "", "blocks": []} for i in range((d1 - d0).days + 1)]
    return {
        "trip": {"name": name, "destination": destination, "start": start, "end": end, "tz": tzname,
                 "home_tz": "America/Los_Angeles", "currency": "USD", "foreign": True},
        "party": [],
        "constraints": {"diet": [], "pace": "", "rest": [], "mobility": [], "must": [], "avoid": [], "budget_cap": None},
        "wallet": {"cards": [], "points": [], "memberships": []},
        "neighborhoods": [],
        "decisions": [],
        "bookings": [],
        "budget": [],
        "days": days,
        "log": [],
        "feedback": [],
        "replans": [],
        "photos": {"synced_at": None, "items": []},
    }


def deepcopy(x):
    return copy.deepcopy(x)
