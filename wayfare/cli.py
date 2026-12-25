"""wayfare: the command line the skills drive. Every command takes the trip folder (or trip.json)."""
from __future__ import annotations

import argparse
import json
import os
import sys

from . import book, live, model, money, photos, render, replan


def _out(obj, as_json):
    if as_json:
        print(json.dumps(obj, indent=2, ensure_ascii=False, default=str))
        return True
    return False


def cmd_new(a):
    os.makedirs(a.dir, exist_ok=True)
    p = os.path.join(a.dir, "trip.json")
    if os.path.exists(p):
        sys.exit(f"{p} already exists")
    model.save(p, model.new_trip(a.name, a.destination, a.start, a.end, a.tz))
    print(f"created {p}")


def cmd_validate(a):
    errs = model.validate(model.load(a.trip))
    if _out({"ok": not errs, "problems": errs}, a.json):
        return
    print("ok" if not errs else "\n".join("- " + e for e in errs))
    sys.exit(1 if errs else 0)


def cmd_costs(a):
    c = money.costs(model.load(a.trip))
    if _out(c, a.json):
        return
    u = money.fmt_usd
    for cat, v in sorted(c["by_category"].items(), key=lambda x: -x[1]["all_in"]):
        print(f"{cat:<14}{u(v['cash']):>10} cash  -{u(v['credit_usd']):>7} credits  {u(v['points_usd']):>8} pts   = {u(v['all_in']):>9}")
    t = c["total"]
    print(f"{'TOTAL':<14}{u(t.get('cash', 0)):>10} cash  -{u(t.get('credit_usd', 0)):>7} credits  {u(t.get('points_usd', 0)):>8} pts   = {u(t.get('all_in', 0)):>9}")
    print(f"cash after credits {u(t.get('net_cash', 0))} · per night {u(c['per_night'])} · per person {u(c['per_person'])}")
    if c["points_by_program"]:
        print("points: " + ", ".join(f"{v:,} {k}" for k, v in c["points_by_program"].items()))
    if c["cap"]:
        print(f"budget cap {u(c['cap'])}: {'under' if t.get('all_in', 0) <= c['cap'] else 'OVER'} by {u(abs(c['cap'] - t.get('all_in', 0)))}")


def cmd_benefits(a):
    b = money.benefits(model.load(a.trip))
    if _out(b, a.json):
        return
    u = money.fmt_usd
    for c in b["credits"]:
        print(f"[{c['state']:<19}] {c['card']}: {c['credit']} {u(c['amount'])}" + (f" (exp {c['expires']})" if c["expires"] else "")
              + (f" <- {', '.join(c['used_by'])}" if c["used_by"] else ""))
    print(f"captured {u(b['captured'])} · still open {u(b['left'])}")
    for g in b["spend_guide"]:
        print(f"  {g['category']:<12} -> {g['card']} ({g['why']})")


def cmd_render(a):
    trip = model.load(a.trip)
    out = a.out or os.path.join(model.trip_dir(a.trip), "plan.html")
    with open(out, "w") as f:
        f.write(render.render(trip, model.parse_at(trip, a.at) if a.at else None))
    print(out)


def cmd_now(a):
    trip = model.load(a.trip)
    here = (a.lat, a.lon) if a.lat is not None else None
    s = live.status_at(trip, model.parse_at(trip, a.at), here)
    if _out(s, a.json):
        return
    c = s["current"]
    print(f"now {s['at']}: " + (f"{c['title']} ({c['start']}–{c['end']}, {c['minutes_left']} min left)" if c else "between blocks"))
    for n in s["next"]:
        opts = "; ".join(f"{o['name']}{' *' if o['chosen'] else ''}" + (f" {o['walk_min']}m walk" if 'walk_min' in o else "")
                         for o in n["choices"])
        print(f"  next {n['start']} {n['title']} (in {n['starts_in']} min){': ' + opts if opts else ''}")


def cmd_log(a):
    trip = model.load(a.trip)
    e = live.add_log(trip, a.text, a.source, model.parse_at(trip, a.at) if a.at else None, mood=a.mood, energy=a.energy)
    model.save(a.trip, trip)
    _out(e, True)


def cmd_feedback(a):
    trip = model.load(a.trip)
    f = live.add_feedback(trip, a.block, a.rating, a.note or "", a.choice, model.parse_at(trip, a.at) if a.at else None)
    model.save(a.trip, trip)
    _out(f, True)


def cmd_status(a):
    trip = model.load(a.trip)
    b = live.set_status(trip, a.block, a.status, a.start, a.end, a.note)
    model.save(a.trip, trip)
    print(f"{b['id']}: {b['status']}")


def cmd_photos(a):
    trip = model.load(a.trip)
    if a.csv:
        items = photos.from_csv(trip, a.csv)
    elif a.folder:
        items = photos.from_folder(trip, a.folder)
    else:
        items = photos.from_photos_library(trip, a.library)
    rep = photos.match(trip, items, model.parse_at(trip, a.at), apply=not a.dry_run)
    if not a.dry_run:
        model.save(a.trip, trip)
    if _out(rep, a.json):
        return
    print(f"{rep['photos']} photos, {rep['matched']} matched to the plan")
    for b in rep["blocks"]:
        late = f"{b['drift_min']:+d} min" if b["drift_min"] else "on time"
        print(f"  ✓ {b['title']}: {b['photos']} photos {b['first']}–{b['last']} ({late})")
    for u in rep["unconfirmed"]:
        print(f"  ? {u['date']} {u['start']} {u['title']}: no photos, ask how it went")
    for g in rep["off_plan"]:
        print(f"  + off-plan stop {g['date']} {g['first']}–{g['last']}: {g['count']} photos near {g['lat']},{g['lon']}")


def cmd_replan(a):
    if a.commit:
        trip = model.load(a.trip)
        e = replan.commit(a.trip, a.why or "", a.trigger, model.parse_at(trip, a.at) if a.at else None)
        _out(e, True)
        return
    trip = model.load(a.trip)
    snap, br = replan.begin(a.trip, a.trigger or "", model.parse_at(trip, a.at))
    print(f"# snapshot: {snap}", file=sys.stderr)
    _out(br, True)


def cmd_review(a):
    trip = model.load(a.trip)
    sc = live.scorecard(trip, model.parse_at(trip, a.at))
    if _out(sc, a.json):
        return
    t = sc["total"]
    print(f"kept {round(sc['kept_share'] * 100)}% · done {t['done']} · changed {t['changed']} · skipped {t['skipped']} · added {t['added']}"
          f" · avg drift {sc['avg_drift_min']} min · {sc['replans']} replans")
    for k, v in sc["ratings_by_kind"].items():
        print(f"  {k}: {v}/5")
    for f in sc["loved"]:
        print(f"  ♥ {f['block']} {f.get('choice', '')}: {f.get('note', '')}")
    for f in sc["missed"]:
        print(f"  ✗ {f['block']} {f.get('choice', '')}: {f.get('note', '')}")


def cmd_book(a):
    if a.step == "prep":
        _out(book.prep(a.trip, a.library, folder=a.folder), True)
    elif a.step == "draft":
        print(book.draft(a.trip, a.per_day))
    elif a.step == "fetch":
        sys.exit(book.fetch(a.trip))
    elif a.step == "build":
        print(book.build(a.trip, family=a.family, single=a.single))


def main(argv=None):
    p = argparse.ArgumentParser(prog="wayfare", description="Plan, run and remember a trip from one trip file.")
    sp = p.add_subparsers(dest="cmd", required=True)

    def sub(name, fn, help_, trip=True):
        s = sp.add_parser(name, help=help_)
        if trip:
            s.add_argument("trip", help="trip folder or trip.json")
        s.add_argument("--json", action="store_true", help="machine-readable output")
        s.set_defaults(fn=fn)
        return s

    s = sp.add_parser("new", help="start a trip folder")
    s.add_argument("dir")
    s.add_argument("--name", required=True)
    s.add_argument("--destination", required=True)
    s.add_argument("--start", required=True, help="YYYY-MM-DD")
    s.add_argument("--end", required=True, help="YYYY-MM-DD")
    s.add_argument("--tz", required=True, help="destination IANA time zone, e.g. America/Mexico_City")
    s.set_defaults(fn=cmd_new)

    sub("validate", cmd_validate, "check the trip file")
    sub("costs", cmd_costs, "total trip cost: cash, points, credits")
    sub("benefits", cmd_benefits, "credits captured / left open, which card for what")
    s = sub("render", cmd_render, "write the plan page (plan.html)")
    s.add_argument("-o", "--out")
    s.add_argument("--at", help="render as of this time (ISO)")
    s = sub("now", cmd_now, "where we are in the plan, and what's next nearby")
    s.add_argument("--at")
    s.add_argument("--lat", type=float)
    s.add_argument("--lon", type=float)
    s = sub("log", cmd_log, "add a check-in to the trip log")
    s.add_argument("text")
    s.add_argument("--source", default="chat", choices=["chat", "photo", "system"])
    s.add_argument("--mood")
    s.add_argument("--energy")
    s.add_argument("--at")
    s = sub("feedback", cmd_feedback, "rate a recommendation 1-5")
    s.add_argument("block")
    s.add_argument("rating", type=int)
    s.add_argument("note", nargs="?")
    s.add_argument("--choice", help="which option you actually went with")
    s.add_argument("--at")
    s = sub("status", cmd_status, "mark a block done / skipped / changed")
    s.add_argument("block")
    s.add_argument("status", choices=sorted(model.STATUSES))
    s.add_argument("--start")
    s.add_argument("--end")
    s.add_argument("--note")
    s = sub("photos", cmd_photos, "match photos to the plan (plan vs actual)")
    s.add_argument("--library", help="Photos library path (macOS)")
    s.add_argument("--csv", help="CSV of at,lat,lon[,id]")
    s.add_argument("--folder", help="folder of JPEGs with EXIF")
    s.add_argument("--at", help="treat this as now (ISO)")
    s.add_argument("--dry-run", action="store_true")
    s = sub("replan", cmd_replan, "snapshot + brief for replanning; --commit records what changed")
    s.add_argument("--trigger", help="what changed (nap ran long, rain, she loved the park...)")
    s.add_argument("--why", help="with --commit: the reason for the new plan")
    s.add_argument("--commit", action="store_true")
    s.add_argument("--at")
    s = sub("review", cmd_review, "plan-vs-actual scorecard")
    s.add_argument("--at")
    s = sp.add_parser("book", help="memory book: prep | draft | fetch | build")
    s.add_argument("step", choices=["prep", "draft", "fetch", "build"])
    s.add_argument("trip", help="trip folder or trip.json")
    s.set_defaults(fn=cmd_book, json=False)
    s.add_argument("--library")
    s.add_argument("--folder", help="prep from a folder of JPEG/PNG photos instead of the macOS Photos library")
    s.add_argument("--per-day", type=int, default=12)
    s.add_argument("--family", action="store_true", help="build without the review tools, for sharing")
    s.add_argument("--single", action="store_true", help="also write one self-contained .html (photos embedded)")

    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
