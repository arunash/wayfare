"""Photos as a second source of truth: when and where photos were taken tells us
which plan blocks really happened, how late we ran, and where we went off-plan.

Sources:
  * macOS Photos library (reads a *copy* of Photos.sqlite; nothing leaves the machine)
  * a CSV of  at,lat,lon[,id]   (any phone export, or for testing)
  * a folder of JPEGs with EXIF time/GPS (needs Pillow)
"""
from __future__ import annotations

import csv
import datetime as dt
import glob
import os
import shutil
import sqlite3
import tempfile

from . import model

APPLE_EPOCH = 978307200
SLACK = dt.timedelta(minutes=30)
NEAR_KM = 0.8


def from_photos_library(trip: dict, library: str | None = None) -> list[dict]:
    lib = os.path.expanduser(library or "~/Pictures/Photos Library.photoslibrary")
    src = glob.glob(os.path.join(lib, "database", "Photos.sqlite*"))
    if not src:
        raise FileNotFoundError(f"no Photos database under {lib}")
    work = tempfile.mkdtemp(prefix="wayfare-photos-")
    for f in src:
        shutil.copy(f, work)
    z = model.tz(trip)
    d0 = dt.datetime.combine(dt.date.fromisoformat(trip["trip"]["start"]), dt.time(0), z)
    d1 = dt.datetime.combine(dt.date.fromisoformat(trip["trip"]["end"]), dt.time(23, 59), z)
    db = sqlite3.connect(os.path.join(work, "Photos.sqlite"))
    q = """select ZUUID, ZDATECREATED, ZLATITUDE, ZLONGITUDE, ZKIND from ZASSET
           where ZTRASHEDSTATE=0 and ZHIDDEN=0 and ZDATECREATED between ? and ? order by ZDATECREATED"""
    out = []
    for uuid, t, la, lo, kind in db.execute(q, (d0.timestamp() - APPLE_EPOCH, d1.timestamp() - APPLE_EPOCH)):
        at = dt.datetime.fromtimestamp(t + APPLE_EPOCH, z)
        item = {"id": uuid, "at": at.isoformat(timespec="minutes"), "video": kind == 1}
        if la is not None and la > -180 and not (la == 0 and lo == 0):
            item["lat"], item["lon"] = round(la, 5), round(lo, 5)
        out.append(item)
    db.close()
    shutil.rmtree(work, ignore_errors=True)
    return out


def from_csv(trip: dict, path: str) -> list[dict]:
    out = []
    with open(path) as f:
        for i, r in enumerate(csv.DictReader(f)):
            at = model.parse_at(trip, r["at"])
            item = {"id": r.get("id") or f"csv-{i}", "at": at.isoformat(timespec="minutes")}
            if r.get("lat") and r.get("lon"):
                item["lat"], item["lon"] = float(r["lat"]), float(r["lon"])
            out.append(item)
    return out


def from_folder(trip: dict, folder: str) -> list[dict]:
    try:
        from PIL import Image
        from PIL.ExifTags import GPSTAGS
    except ImportError as e:  # pragma: no cover
        raise SystemExit("reading a folder needs Pillow: pip install pillow") from e

    def deg(v, ref):
        d = float(v[0]) + float(v[1]) / 60 + float(v[2]) / 3600
        return -d if ref in ("S", "W") else d

    out = []
    for p in sorted(glob.glob(os.path.join(folder, "*"))):
        if not p.lower().endswith((".jpg", ".jpeg", ".heic", ".png")):
            continue
        try:
            ex = Image.open(p).getexif()
        except Exception:
            continue
        stamp = ex.get_ifd(0x8769).get(36867) or ex.get(306)
        if not stamp:
            continue
        at = model.parse_at(trip, dt.datetime.strptime(stamp, "%Y:%m:%d %H:%M:%S").isoformat())
        item = {"id": os.path.basename(p), "at": at.isoformat(timespec="minutes")}
        gps = {GPSTAGS.get(k, k): v for k, v in ex.get_ifd(0x8825).items()}
        if "GPSLatitude" in gps:
            item["lat"] = round(deg(gps["GPSLatitude"], gps.get("GPSLatitudeRef")), 5)
            item["lon"] = round(deg(gps["GPSLongitude"], gps.get("GPSLongitudeRef")), 5)
        out.append(item)
    return out


def match(trip: dict, photos: list[dict], now: dt.datetime | None = None, apply: bool = True) -> dict:
    """Assign each photo to the plan block it most likely belongs to, then update blocks:
    planned -> done with actual start/end from photo times. Returns a drift report."""
    now = now or model.now(trip)
    spans = []
    for day, b in model.iter_blocks(trip):
        if b.get("status") == "skipped":
            continue
        s, e = model.block_times(trip, day, b)
        spans.append((day, b, s, e))
    hits: dict[str, list[dict]] = {}
    off_plan = []
    for ph in photos:
        at = model.parse_at(trip, ph["at"])
        loc = (ph["lat"], ph["lon"]) if "lat" in ph else None
        best, best_score = None, None
        for day, b, s, e in spans:
            if not (s - SLACK <= at <= e + SLACK):
                continue
            gap = 0 if s <= at <= e else min(abs((at - s).total_seconds()), abs((at - e).total_seconds())) / 60
            w = model.where(b)
            km = model.haversine_km(loc, w) if (loc and w) else None
            if km is not None and km > NEAR_KM and b.get("kind") not in ("transit",):
                continue
            score = gap + (km or 0) * 10
            if best_score is None or score < best_score:
                best, best_score = (b, km), score
        if best:
            hits.setdefault(best[0]["id"], []).append({**ph, "km": None if best[1] is None else round(best[1], 2)})
            ph["block"] = best[0]["id"]
        else:
            off_plan.append(ph)
    report = {"photos": len(photos), "matched": sum(len(v) for v in hits.values()), "blocks": [], "unconfirmed": [],
              "off_plan": _cluster(trip, off_plan)}
    for day, b, s, e in spans:
        ph = hits.get(b["id"])
        if ph:
            times = sorted(model.parse_at(trip, p["at"]) for p in ph)
            first, last = times[0], times[-1]
            drift = 0 if b.get("kind") == "transit" else round((first - s).total_seconds() / 60)
            report["blocks"].append({"id": b["id"], "title": b.get("title"), "photos": len(ph),
                                     "first": first.strftime("%H:%M"), "last": last.strftime("%H:%M"),
                                     "drift_min": drift})
            if apply and b.get("status", "planned") == "planned":
                b["status"] = "done"
                a = b.setdefault("actual", {})
                a.setdefault("start", first.strftime("%H:%M"))
                a["end"] = max(last, first).strftime("%H:%M")
                a["source"] = "photos"
        elif e < now and b.get("status", "planned") == "planned" and b.get("choices") and b.get("kind") in ("activity", "meal"):
            report["unconfirmed"].append({"id": b["id"], "title": b.get("title"), "date": day["date"],
                                          "start": s.strftime("%H:%M")})
    if apply:
        known = {p["id"] for p in trip.setdefault("photos", {}).setdefault("items", [])}
        trip["photos"]["items"] += [p for p in photos if p["id"] not in known]
        trip["photos"]["synced_at"] = now.isoformat(timespec="minutes")
    return report


def _cluster(trip: dict, photos: list[dict]) -> list[dict]:
    """Group off-plan photos that are close in time and place: likely unplanned stops."""
    groups: list[dict] = []
    for ph in sorted(photos, key=lambda p: p["at"]):
        at = model.parse_at(trip, ph["at"])
        loc = (ph["lat"], ph["lon"]) if "lat" in ph else None
        g = groups[-1] if groups else None
        if g and (at - g["_last"]) <= dt.timedelta(minutes=45) and (
                not loc or not g["_loc"] or model.haversine_km(loc, g["_loc"]) < 0.8):
            g["count"] += 1
            g["_last"] = at
            g["last"] = at.strftime("%H:%M")
        else:
            groups.append({"date": at.date().isoformat(), "first": at.strftime("%H:%M"), "last": at.strftime("%H:%M"),
                           "count": 1, "lat": loc and loc[0], "lon": loc and loc[1], "_last": at, "_loc": loc})
    for g in groups:
        g.pop("_last"), g.pop("_loc")
    return [g for g in groups if g["count"] >= 2]
