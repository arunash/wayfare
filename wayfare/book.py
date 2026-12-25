"""The memory book: photos + the trip log -> a day-by-day photo book web page.

  wayfare book prep  <trip>   copy Photos.sqlite, list the trip's photos, make contact sheets
                              (--folder DIR instead reads JPEG/PNG photos you uploaded, anywhere)
  wayfare book draft <trip>   first draft of book/content.json: chapters, intros from the log, auto-picks
  wayfare book fetch <trip>   download full-size picks from iCloud through PhotoKit (macOS)
  wayfare book build <trip>   render book/site/ (--family hides the review tools; --single also writes one self-contained .html)

Photos never leave the machine; the site folder is what you choose to publish.
"""
from __future__ import annotations

import csv
import datetime as dt
import glob
import html
import json
import os
import plistlib
import shutil
import sqlite3
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from . import model

HERE = os.path.dirname(os.path.abspath(__file__))
APPLE_EPOCH = 978307200
LIB = "~/Pictures/Photos Library.photoslibrary"


def _dirs(path):
    b = os.path.join(model.trip_dir(path), "book")
    w = os.path.join(b, "work")
    for d in (w, w + "/thumbs", w + "/sheets", w + "/export"):
        os.makedirs(d, exist_ok=True)
    return b, w


def _folder_rows(trip, folder, w):
    """Photos from a plain folder (EXIF time + GPS). Full-size copies go straight into work/export,
    so there is nothing to fetch. Detail (bytes per pixel) stands in for Photos' aesthetic score."""
    from PIL import Image, ImageOps
    from .photos import from_folder

    exp = os.path.join(w, "export")
    rows, skipped = [], []
    t0, t1 = trip["trip"]["start"], trip["trip"]["end"]
    dirs = [folder] + [r for r, _, _ in os.walk(folder) if r != folder and "/." not in r and "__MACOSX" not in r]
    seen = set()
    for d in dirs:
        for it in from_folder(trip, d):
            src = os.path.join(d, it["id"])
            if not (t0 <= it["at"][:10] <= t1):
                continue
            stem = "".join(ch for ch in os.path.splitext(it["id"])[0] if ch.isalnum())[-8:] or "p"
            pid = stem
            n = 1
            while pid in seen:
                n += 1
                pid = f"{stem}{n}"
            seen.add(pid)
            try:
                im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
            except Exception:
                skipped.append(it["id"])
                continue
            wd, ht = im.size
            im.thumbnail((2400, 2400), Image.LANCZOS)
            im.save(os.path.join(exp, pid + ".jpg"), "JPEG", quality=88)
            aes = min(1.0, os.path.getsize(src) / max(1, wd * ht) / 0.6)
            rows.append({"id": pid, "uuid": pid, "at": it["at"], "kind": 0, "lat": it.get("lat", ""), "lon": it.get("lon", ""),
                         "w": wd, "h": ht, "aes": round(aes, 3), "path": src, "dur": 0, "place": ""})
    if skipped:
        print(f"could not open {len(skipped)} files (HEIC? export them as JPEG): {', '.join(skipped[:10])}", file=sys.stderr)
    rows.sort(key=lambda r: r["at"])
    return rows


def prep(path: str, library: str | None = None, per_sheet: int = 36, folder: str | None = None) -> dict:
    from PIL import Image, ImageDraw, ImageFont, ImageOps

    trip = model.load(path)
    b, w = _dirs(path)
    if folder:
        rows = _folder_rows(trip, folder, w)
        if not rows:
            raise SystemExit("no photos with EXIF dates inside the trip dates in that folder")
        with open(os.path.join(w, "assets.tsv"), "w") as f:
            wr = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t")
            wr.writeheader()
            wr.writerows(rows)
        open(os.path.join(w, "source.txt"), "w").write("folder\n")
        for r in rows:
            im = Image.open(os.path.join(w, "export", r["id"] + ".jpg"))
            im.thumbnail((360, 360))
            im.save(f"{w}/thumbs/{r['id']}.jpg", quality=70)
        return _sheets(rows, w, per_sheet)
    lib = os.path.expanduser(library or LIB)
    for f in glob.glob(os.path.join(lib, "database", "Photos.sqlite*")):
        shutil.copy(f, w)
    z = model.tz(trip)
    d0 = dt.datetime.combine(dt.date.fromisoformat(trip["trip"]["start"]), dt.time(0), z).timestamp() - APPLE_EPOCH
    d1 = dt.datetime.combine(dt.date.fromisoformat(trip["trip"]["end"]), dt.time(23, 59), z).timestamp() - APPLE_EPOCH
    db = sqlite3.connect(os.path.join(w, "Photos.sqlite"))
    q = """select a.ZUUID, a.ZDATECREATED, a.ZKIND, a.ZLATITUDE, a.ZLONGITUDE, a.ZWIDTH, a.ZHEIGHT,
           coalesce(a.ZOVERALLAESTHETICSCORE,0), a.ZDIRECTORY||'/'||a.ZFILENAME, coalesce(a.ZDURATION,0), b.ZREVERSELOCATIONDATA
           from ZASSET a left join ZADDITIONALASSETATTRIBUTES b on b.ZASSET=a.Z_PK
           where a.ZTRASHEDSTATE=0 and a.ZHIDDEN=0 and a.ZDATECREATED between ? and ? order by a.ZDATECREATED"""
    rows = []
    for uuid, t, kind, la, lo, wd, ht, aes, rel, dur, blob in db.execute(q, (d0, d1)):
        place = ""
        if blob:
            try:
                objs = plistlib.loads(blob).get("$objects", [])
                s = [o for o in objs if isinstance(o, str) and len(o) > 2 and not o.startswith(("NS", "$"))]
                place = " | ".join(list(dict.fromkeys(s))[:3])
            except Exception:
                pass
        rows.append({"id": uuid[:8], "uuid": uuid, "at": dt.datetime.fromtimestamp(t + APPLE_EPOCH, z).isoformat(timespec="minutes"),
                     "kind": kind, "lat": la, "lon": lo, "w": wd, "h": ht, "aes": round(aes, 3), "path": rel,
                     "dur": round(dur, 1), "place": place})
    db.close()
    if not rows:
        raise SystemExit("no photos in the trip dates")
    with open(os.path.join(w, "assets.tsv"), "w") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t")
        wr.writeheader()
        wr.writerows(rows)

    def best(r):
        u = r["uuid"]
        c = [os.path.join(lib, "originals", r["path"])]
        for pat in (f"resources/renders/{u[0]}/{u}_1_201_a.*", f"resources/derivatives/{u[0]}/{u}_1_105_c.*",
                    f"resources/derivatives/masters/{u[0]}/{u}_*"):
            c += sorted(glob.glob(os.path.join(lib, pat)))
        return next((x for x in c if os.path.exists(x)), None)

    def thumb(r):
        out = f"{w}/thumbs/{r['id']}.jpg"
        if os.path.exists(out):
            return
        s = best(r)
        if s:
            subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "70", "-Z", "360", s, "--out", out],
                           capture_output=True, stdin=subprocess.DEVNULL)

    with ThreadPoolExecutor(8) as ex:
        list(ex.map(thumb, rows))
    return _sheets(rows, w, per_sheet)


def _sheets(rows, w, per_sheet):
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 19)
    except Exception:
        font = ImageFont.load_default()
    by = defaultdict(list)
    for r in rows:
        by[r["at"][:10]].append(r)
    C, T = 6, 240
    for day, rs in by.items():
        for part in range(0, len(rs), per_sheet):
            ch = rs[part:part + per_sheet]
            sh = Image.new("RGB", (C * T, ((len(ch) + C - 1) // C) * (T + 26)), "white")
            dr = ImageDraw.Draw(sh)
            for i, r in enumerate(ch):
                x, y = (i % C) * T, (i // C) * (T + 26)
                try:
                    im = ImageOps.exif_transpose(Image.open(f"{w}/thumbs/{r['id']}.jpg"))
                    im.thumbnail((T - 4, T - 4))
                    sh.paste(im, (x + (T - im.width) // 2, y + (T - im.height) // 2))
                except Exception:
                    pass
                dr.text((x + 4, y + T + 2), f"{r['id']} {r['at'][11:16]}{' V' if r['kind'] == 1 else ''}", fill="black", font=font)
            sh.save(f"{w}/sheets/{day}_{part // per_sheet}.jpg", quality=72)
    return {"photos": len(rows), "by_day": {d: len(v) for d, v in by.items()},
            "sheets": sorted(os.listdir(os.path.join(w, "sheets")))}


def _assets(path):
    _, w = _dirs(path)
    p = os.path.join(w, "assets.tsv")
    if not os.path.exists(p):
        raise SystemExit("run `wayfare book prep` first")
    with open(p) as f:
        return {r["id"]: r for r in csv.DictReader(f, delimiter="\t")}


def draft(path: str, per_day: int = 12) -> str:
    """content.json: one chapter per day. Picks favour one strong photo per plan block,
    then the best of the rest, skipping near-duplicates (< 90 s apart)."""
    trip = model.load(path)
    assets = _assets(path)
    b, _ = _dirs(path)
    block_of = {p["id"][:8]: p.get("block") for p in trip.get("photos", {}).get("items", []) if p.get("block")}
    titles = {bl["id"]: bl.get("title") for _, bl in model.iter_blocks(trip)}
    by_day = defaultdict(list)
    for a in assets.values():
        by_day[a["at"][:10]].append(a)
    days = []
    for day in trip.get("days", []):
        cand = sorted(by_day.get(day["date"], []), key=lambda a: a["at"])
        if not cand:
            continue
        picks, last_t = [], {}
        groups = defaultdict(list)
        for a in cand:
            groups[block_of.get(a["id"]) or a["at"][11:13]].append(a)
        for g in groups.values():
            picks.append(max(g, key=lambda a: float(a["aes"])))
        rest = sorted((a for a in cand if a not in picks), key=lambda a: -float(a["aes"]))
        for a in rest:
            if len(picks) >= per_day:
                break
            picks.append(a)
        picks = sorted(picks, key=lambda a: a["at"])[:per_day]
        dedup = []
        for a in picks:
            t = dt.datetime.fromisoformat(a["at"])
            if dedup and (t - last_t["t"]).total_seconds() < 90 and a["kind"] == dedup[-1]["kind"]:
                if float(a["aes"]) > float(dedup[-1]["aes"]):
                    dedup[-1] = a
                    last_t["t"] = t
                continue
            dedup.append(a)
            last_t["t"] = t
        done = [bl for bl in day.get("blocks", []) if bl.get("status") in ("done", "changed", "added")]
        logs = [l["text"] for l in trip.get("log", []) if l["at"][:10] == day["date"]]
        places = [model.chosen(bl).get("name") for bl in done if model.chosen(bl)]
        items = [[a["id"], titles.get(block_of.get(a["id"]), "") or ""] for a in dedup]
        days.append({"id": day["date"], "date": dt.date.fromisoformat(day["date"]).strftime("%A, %b %-d"),
                     "title": day.get("theme") or "", "where": " · ".join(dict.fromkeys(p for p in places if p)),
                     "intro": " ".join(logs)[:600], "items": items})
    t = trip["trip"]
    hero = max(assets.values(), key=lambda a: float(a["aes"]))["id"]
    content = {"meta": {
        "title": t["name"], "who": ", ".join(p["name"] for p in trip.get("party", [])) + f" · {t['start']} to {t['end']}",
        "blurb": "", "heroalt": "", "hero": hero, "heropos": "50% 50%", "herofit": "cover",
        "foot": "Tap any photo to see it full screen; use the arrow keys or swipe to step through.",
        "key": "wf-" + "".join(ch for ch in t["name"].lower() if ch.isalnum())[:10],
        "colors": {"hero": "#1f3fb4", "acc": "#e5007e", "lab1": "light-dark(#c2006b,#ff7ab8)", "lab2": "light-dark(#1f3fb4,#9fb0ff)"},
        "search": "A family photo memory book from a trip, told day by day with captioned photos and short videos."},
        "days": days}
    out = os.path.join(b, "content.json")
    if os.path.exists(out):
        out = os.path.join(b, "content.draft.json")
    with open(out, "w") as f:
        json.dump(content, f, indent=2, ensure_ascii=False)
    return out


def _content(path):
    b, _ = _dirs(path)
    with open(os.path.join(b, "content.json")) as f:
        return json.load(f)


def fetch(path: str) -> int:
    """Full-size copies of every pick (and the hero) via PhotoKit; iCloud originals download as needed."""
    assets = _assets(path)
    c = _content(path)
    _, w = _dirs(path)
    if os.path.exists(os.path.join(w, "source.txt")):
        print("photos came from a folder: full-size copies are already in place, nothing to fetch")
        return 0
    ids = {c["meta"]["hero"]} | {i[0] for d in c["days"] for i in d["items"]}
    lst = os.path.join(w, "pick_uuids.txt")
    with open(lst, "w") as f:
        f.write("\n".join(assets[i]["uuid"] for i in sorted(ids) if i in assets))
    rc = subprocess.run(["swift", os.path.join(HERE, "dl.swift"), lst, os.path.join(w, "export")]).returncode
    exp = os.path.join(w, "export")
    gone = [i for i in sorted(ids) if i in assets and not any(
        os.path.exists(os.path.join(exp, assets[i]["uuid"] + x)) for x in (".jpg", ".mov"))]
    if gone:
        print(f"PhotoKit could not supply {len(gone)} picks (shared-library or deleted items?): {', '.join(gone)}; "
              "swap them in content.json", file=sys.stderr)
    return rc


FAMILY_CSS = ("<style>#mark,#tray{display:none!important}figure.out{opacity:1!important}"
              "figure.out figcaption::before{content:none!important}</style>")


def build(path: str, family: bool = False, single: bool = False) -> str:
    from PIL import Image, ImageOps

    assets = _assets(path)
    c = _content(path)
    b, w = _dirs(path)
    out = os.path.join(b, "site-family" if family else "site")
    os.makedirs(out + "/img", exist_ok=True)
    os.makedirs(out + "/vid", exist_ok=True)
    exp = os.path.join(w, "export")

    def img(src, dst, size, q=80):
        im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
        im.thumbnail((size, size), Image.LANCZOS)
        im.save(dst, "JPEG", quality=q, optimize=True, progressive=True)
        return im.size

    days, missing = [], []
    for d in c["days"]:
        items = []
        for pid, cap in d["items"]:
            a = assets[pid]
            u = a["uuid"]
            if not os.path.exists(f"{exp}/{u}.{'mov' if str(a['kind']) == '1' else 'jpg'}"):
                missing.append(pid)
                continue
            if str(a["kind"]) == "1" and not shutil.which("ffmpeg"):
                missing.append(pid)
                continue
            if str(a["kind"]) == "1":
                mp4, poster = f"vid/{pid}.mp4", f"vid/{pid}.jpg"
                if not os.path.exists(f"{out}/{mp4}"):
                    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{exp}/{u}.mov", "-vf",
                                    "fps=30,scale='if(gt(iw,ih),-2,720)':'if(gt(iw,ih),720,-2)',format=yuv420p",
                                    "-c:v", "libx264", "-crf", "28", "-preset", "slow", "-c:a", "aac", "-b:a", "96k",
                                    "-movflags", "+faststart", f"{out}/{mp4}"], check=True)
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "1", "-i", f"{out}/{mp4}", "-frames:v", "1",
                                "-q:v", "3", f"{out}/{poster}"], check=True)
                wd, ht = Image.open(f"{out}/{poster}").size
                items.append({"pk": pid, "c": cap, "v": 1, "src": mp4, "poster": poster, "w": wd, "h": ht})
            else:
                wd, ht = img(f"{exp}/{u}.jpg", f"{out}/img/{pid}.jpg", 1600)
                items.append({"pk": pid, "c": cap, "src": f"img/{pid}.jpg", "w": wd, "h": ht})
        days.append({k: d[k] for k in ("id", "date", "title", "where", "intro")} | {"items": items})
    m = c["meta"]
    img(f"{exp}/{assets[m['hero']]['uuid']}.jpg", f"{out}/img/hero.jpg", 2000, 82)
    with open(f"{out}/data.js", "w") as f:
        f.write("window.BOOK=" + json.dumps({"days": days, "hero": "img/hero.jpg"}, ensure_ascii=False, indent=1) + ";\n")
    with open(os.path.join(HERE, "book_template.html")) as f:
        t = f.read()
    col = m["colors"]
    esc = lambda x: html.escape(x, quote=True)  # noqa: E731
    for k, v in {"TITLE": esc(m["title"]), "SEARCH": esc(m["search"]), "WHO": esc(m["who"]), "BLURB": esc(m["blurb"]),
                 "HEROALT": esc(m["heroalt"]), "FOOT": esc(m["foot"]), "KEY": m["key"], "HEROPOS": m["heropos"],
                 "HEROFIT": m.get("herofit", "cover"), "HERO": col["hero"], "ACC": col["acc"], "LAB1": col["lab1"],
                 "LAB2": col["lab2"], "ACCINK": col.get("accink", "#fff"), "FAMILYCSS": FAMILY_CSS if family else ""}.items():
        t = t.replace("{{" + k + "}}", v)
    if family:
        t = t.replace(f"out=new Set(JSON.parse(localStorage.getItem('{m['key']}-out')||'[]'))", "out=new Set()")
    with open(f"{out}/index.html", "w") as f:
        f.write(t)
    if single:
        import base64

        def uri(rel, mime):
            with open(os.path.join(out, rel), "rb") as fh:
                return f"data:{mime};base64," + base64.b64encode(fh.read()).decode()
        for d in days:
            for it in d["items"]:
                if it.get("v"):
                    it["src"], it["poster"] = uri(it["src"], "video/mp4"), uri(it["poster"], "image/jpeg")
                else:
                    it["src"] = uri(it["src"], "image/jpeg")
        data = "window.BOOK=" + json.dumps({"days": days, "hero": uri("img/hero.jpg", "image/jpeg")}, ensure_ascii=False) + ";"
        one = os.path.join(b, ("memory-book-family" if family else "memory-book") + ".html")
        with open(one, "w") as f:
            f.write(t.replace('<script src="data.js"></script>', "<script>" + data + "</script>"))
        print(f"single file: {one}", file=sys.stderr)
    if missing:
        print(f"skipped {len(missing)} picks with no full-size copy (run `wayfare book fetch`, or swap them): "
              + ", ".join(missing), file=sys.stderr)
    return out
