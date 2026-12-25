"""Render the trip file as one self-contained HTML page: the plan before the
trip, the live plan-vs-actual during it, and the scorecard after."""
from __future__ import annotations

import datetime as dt
import html

from . import live, model, money

e = lambda x: html.escape("" if x is None else str(x), quote=True)  # noqa: E731
usd = money.fmt_usd

KIND_LABEL = {"meal": "Eat", "activity": "Do", "transit": "Move", "rest": "Rest", "lodging": "Stay", "free": "Free"}
STATUS_LABEL = {"planned": "", "done": "Done", "skipped": "Skipped", "changed": "Changed", "added": "Added"}

CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fbfaf7,#121212);--card:light-dark(#fff,#1b1b1b);--ink:light-dark(#1a1a1a,#ededed);
--mute:light-dark(#5f5f5f,#a5a5a5);--line:light-dark(#e6e3dc,#2c2c2c);--acc:light-dark(#b4441f,#ff8a5c);--ok:light-dark(#1f7a4d,#5fd39a);
--warn:light-dark(#9a6a00,#f0c14b);--bad:light-dark(#a3262a,#ff7b7f);--chip:light-dark(#f2efe8,#262626)}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 ui-sans-serif,-apple-system,"Segoe UI",system-ui,sans-serif}
main{max-width:1120px;margin:0 auto;padding:40px 24px 80px}
h1{font:700 clamp(34px,5vw,54px)/1.05 ui-serif,Georgia,serif;margin:0 0 10px;letter-spacing:-.01em;text-wrap:balance}
h2{font:700 26px/1.2 ui-serif,Georgia,serif;margin:56px 0 6px}h3{font-size:18px;margin:0 0 4px}
.lede{color:var(--mute);max-width:46em;margin:0 0 8px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:26px 0 8px}
.stat{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.stat b{display:block;font-size:26px;font-variant-numeric:tabular-nums}.stat span{color:var(--mute);font-size:14px}
nav.toc{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0 0}nav.toc a{color:var(--ink);text-decoration:none;border:1px solid var(--line);border-radius:999px;padding:6px 12px;font-size:14px}
nav.toc a:hover{border-color:var(--acc);color:var(--acc)}
.sub{color:var(--mute);margin:0 0 18px;max-width:50em}
.day{background:var(--card);border:1px solid var(--line);border-radius:12px;margin:0 0 18px;overflow:hidden}
.day header{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 16px;padding:16px 20px;border-bottom:1px solid var(--line)}
.day header .d{font-weight:700;color:var(--acc)}.day header .t{font:700 20px ui-serif,Georgia,serif}
.day header .p{margin-left:auto;color:var(--mute);font-size:14px}
.blk{display:grid;grid-template-columns:92px 56px minmax(0,1fr) auto;gap:4px 14px;padding:12px 20px;border-top:1px solid var(--line)}
.blk:first-of-type{border-top:0}.blk .tm{font-variant-numeric:tabular-nums;font-weight:600}
.blk .k{font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:var(--mute);padding-top:3px}
.blk .ti{font-weight:600}.blk .no{color:var(--mute);font-size:14.5px;margin-top:2px}
.blk.skipped .ti,.blk.skipped .ch{text-decoration:line-through;opacity:.55}
.ch{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.ch span{background:var(--chip);border-radius:7px;padding:4px 9px;font-size:13.5px}
.ch span.on{outline:2px solid var(--acc);background:transparent;font-weight:600}
.ch small{color:var(--mute)}
.badge{font-size:12.5px;font-weight:700;border-radius:999px;padding:3px 9px;white-space:nowrap;align-self:start}
.badge.done{color:var(--ok);border:1px solid var(--ok)}.badge.skipped{color:var(--bad);border:1px solid var(--bad)}
.badge.changed,.badge.added{color:var(--warn);border:1px solid var(--warn)}
.act{grid-column:3/5;font-size:14px;color:var(--mute)}.act b{color:var(--ink)}
.stars{color:var(--acc);letter-spacing:1px}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden;font-size:15px}
th,td{text-align:left;padding:10px 12px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:12.5px;text-transform:uppercase;letter-spacing:.05em;color:var(--mute);font-weight:700}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
tr.pick td{background:light-dark(#fff4ee,#2a1d17)}tr.pick td:first-child{box-shadow:inset 4px 0 0 var(--acc)}
.dec{margin:0 0 26px}.dec p{margin:6px 0 10px;max-width:56em}.why{color:var(--mute)}
.state{font-weight:700;font-size:13px}.state.captured{color:var(--ok)}.state.open,.state.partly{color:var(--warn)}.state.expires{color:var(--bad)}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:18px}
.score{display:inline-block;min-width:28px;text-align:center;border-radius:6px;padding:1px 6px;font-weight:700;background:var(--chip)}
.s5,.s4{color:var(--ok)}.s1,.s2{color:var(--bad)}
.feed{list-style:none;margin:0;padding:0}.feed li{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px;margin:0 0 8px}
.feed .m{color:var(--mute);font-size:13px}
.now{background:var(--card);border:2px solid var(--acc);border-radius:12px;padding:16px 20px;margin:26px 0 0}
.now h3{color:var(--acc)}
footer{margin-top:60px;color:var(--mute);font-size:14px}
@media(max-width:640px){.blk{grid-template-columns:64px minmax(0,1fr)}.blk .k{display:none}.blk .badge{grid-column:2;justify-self:start}.act{grid-column:1/3}}
"""


def _stars(n):
    n = int(n)
    return f'<span class="stars" aria-label="{n} of 5">{"★" * n}{"☆" * (5 - n)}</span>'


def _choice(c, chosen_name):
    on = ' class="on"' if c.get("name") == chosen_name else ""
    bits = [e(c.get("name"))]
    meta = [x for x in (c.get("price"), f'{c["walk_min"]} min walk' if c.get("walk_min") is not None else None,
                        ", ".join(c.get("tags", [])) or None) if x]
    if meta:
        bits.append(f"<small> · {e(' · '.join(meta))}</small>")
    t = f' title="{e(c.get("why"))}"' if c.get("why") else ""
    return f"<span{on}{t}>{''.join(bits)}</span>"


def _day(trip, day, fb_by_block):
    blocks = sorted(day.get("blocks", []), key=lambda b: b["start"])
    done = sum(1 for b in blocks if b.get("status") in ("done", "changed"))
    planned = sum(1 for b in blocks if b.get("status") != "added")
    if done:
        prog = f"{done} of {planned} done"
    elif any(b.get("status") in ("added", "skipped") for b in blocks):
        prog = "Replanned"
    else:
        prog = f"{len(blocks)} blocks"
    d = dt.date.fromisoformat(day["date"])
    out = [f'<section class="day" id="d{e(day["date"])}"><header><span class="d">{d.strftime("%a %b")} {d.day}</span>'
           f'<span class="t">{e(day.get("theme"))}</span><span class="p">{e(prog)}</span></header>']
    for b in blocks:
        st = b.get("status", "planned")
        ch = b.get("choices") or []
        chosen_name = b.get("chosen") or (ch[0]["name"] if ch else None)
        end = f"–{b['end']}" if b.get("end") else ""
        out.append(f'<div class="blk {e(st)}"><div class="tm">{e(b["start"])}{e(end)}</div>'
                   f'<div class="k">{e(KIND_LABEL.get(b.get("kind"), b.get("kind")))}</div><div>'
                   f'<div class="ti">{e(b.get("title"))}</div>')
        if b.get("notes"):
            out.append(f'<div class="no">{e(b["notes"])}</div>')
        if ch:
            out.append('<div class="ch">' + "".join(_choice(c, chosen_name) for c in ch) + "</div>")
        out.append("</div>")
        out.append(f'<span class="badge {e(st)}">{e(STATUS_LABEL[st])}</span>' if STATUS_LABEL.get(st) else "<span></span>")
        a = b.get("actual") or {}
        fbs = fb_by_block.get(b["id"], [])
        if a or fbs:
            bits = []
            if a.get("start"):
                src = " (from photos)" if a.get("source") == "photos" else ""
                bits.append(f'Actual <b>{e(a["start"])}{"–" + e(a["end"]) if a.get("end") else ""}</b>{src}')
            if a.get("note"):
                bits.append(e(a["note"]))
            for f in fbs:
                bits.append(f'{_stars(f["rating"])} ' + (f'<b>{e(f["choice"])}</b>: ' if f.get("choice") else "") + e(f.get("note")))
            out.append(f'<div class="act">{" · ".join(bits)}</div>')
        out.append("</div>")
    out.append("</section>")
    return "".join(out)


def _decisions(trip):
    out = []
    for d in trip.get("decisions", []):
        out.append(f'<div class="dec"><h3>{e(d.get("topic"))}</h3>')
        if d.get("criteria"):
            out.append(f'<p class="why">Weighed on: {e(", ".join(d["criteria"]))}</p>')
        out.append('<table><thead><tr><th>Option</th><th class="n">Cash</th><th class="n">Points</th>'
                   '<th>Credits / perks</th><th>Gains</th><th>Gives up</th><th>Cancel by</th></tr></thead><tbody>')
        for o in d.get("options", []):
            pick = ' class="pick"' if o.get("name") == d.get("chosen") else ""
            pts = f'{o["points"]:,} {e(o.get("program", ""))}' if o.get("points") else "–"
            out.append(f'<tr{pick}><td><b>{e(o.get("name"))}</b>{" ✓" if pick else ""}</td>'
                       f'<td class="n">{usd(o["cash"]) if o.get("cash") is not None else "–"}</td><td class="n">{pts}</td>'
                       f'<td>{e(", ".join(o.get("credits", [])))}</td><td>{e("; ".join(o.get("pros", [])))}</td>'
                       f'<td>{e("; ".join(o.get("cons", [])))}</td><td>{e(o.get("refundable_until", "–"))}</td></tr>')
        out.append("</tbody></table>")
        if d.get("why"):
            out.append(f'<p><b>Call:</b> {e(d["why"])}</p>')
        out.append("</div>")
    return "".join(out)


def _neighborhoods(trip):
    hs = trip.get("neighborhoods", [])
    if not hs:
        return ""
    keys = list(dict.fromkeys(k for h in hs for k in h.get("scores", {})))
    rows = []
    for h in sorted(hs, key=lambda h: -sum(h.get("scores", {}).values())):
        pick = ' class="pick"' if h.get("pick") else ""
        cells = "".join(f'<td class="n"><span class="score s{h["scores"].get(k, "")}">{e(h["scores"].get(k, "–"))}</span></td>' for k in keys)
        rows.append(f'<tr{pick}><td><b>{e(h["name"])}</b>{" ✓" if pick else ""}</td>{cells}'
                    f'<td class="n">{sum(h.get("scores", {}).values())}</td><td>{e(h.get("why"))}'
                    f'{"<br><span class=why>Watch out: " + e(h["watchouts"]) + "</span>" if h.get("watchouts") else ""}</td></tr>')
    head = "".join(f'<th class="n">{e(k)}</th>' for k in keys)
    return (f'<table><thead><tr><th>Neighborhood</th>{head}<th class="n">Total</th><th>Why / watch-outs</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>')


def _costs(trip):
    c = money.costs(trip)
    rows = []
    for r in sorted(c["rows"], key=lambda r: (r.get("category", ""), -r["all_in"])):
        cr = ", ".join(f'{x["name"]} −{usd(x["amount"])}' for x in r.get("credits", []))
        pts = f'{r["points"]:,} {e(r.get("program", ""))}' if r["points"] else ""
        rows.append(f'<tr><td>{e(r.get("category"))}</td><td>{e(r.get("item"))}</td><td>{e(r.get("status", "estimate"))}</td>'
                    f'<td>{e(r.get("paid_with", ""))}</td><td class="n">{usd(r["cash"])}</td><td>{e(cr)}</td>'
                    f'<td class="n">{pts}</td><td class="n"><b>{usd(r["all_in"])}</b></td></tr>')
    t = c["total"]
    foot = (f'<tr><td colspan="4"><b>Total</b></td><td class="n"><b>{usd(t.get("cash", 0))}</b></td>'
            f'<td><b>−{usd(t.get("credit_usd", 0))}</b> in credits</td><td class="n"><b>{usd(t.get("points_usd", 0))}</b> of points</td>'
            f'<td class="n"><b>{usd(t.get("all_in", 0))}</b></td></tr>')
    return ('<table><thead><tr><th>Category</th><th>Item</th><th>Status</th><th>Paid with</th><th class="n">Cash</th>'
            '<th>Credits</th><th class="n">Points</th><th class="n">All-in</th></tr></thead><tbody>'
            + "".join(rows) + foot + "</tbody></table>"), c


def _benefits(trip):
    b = money.benefits(trip)
    rows = "".join(
        f'<tr><td>{e(x["card"])}</td><td>{e(x["credit"])}</td><td class="n">{usd(x["amount"])}</td>'
        f'<td><span class="state {e(x["state"].split()[0])}">{e(x["state"])}</span></td><td>{e(", ".join(x["used_by"]) or x["applies_to"])}</td>'
        f'<td>{e(x["expires"] or "")}</td></tr>' for x in b["credits"])
    guide = "".join(f'<tr><td>{e(g["category"])}</td><td><b>{e(g["card"])}</b></td><td>{e(g["why"])}</td></tr>' for g in b["spend_guide"])
    perks = "".join(f'<li><b>{e(p["card"])}</b>: {e(p["perk"])}</li>' for p in b["perks"])
    return (f'<div class="grid2"><div><h3>Credits</h3><table><thead><tr><th>Card</th><th>Credit</th><th class="n">Value</th>'
            f'<th>State</th><th>Used by / for</th><th>Expires</th></tr></thead><tbody>{rows}</tbody></table></div>'
            f'<div><h3>Which card where</h3><table><thead><tr><th>Spend</th><th>Card</th><th>Why</th></tr></thead>'
            f'<tbody>{guide}</tbody></table>{"<h3 style=margin-top:18px>Perks to use</h3><ul>" + perks + "</ul>" if perks else ""}</div></div>'), b


def _live(trip, at):
    s = live.status_at(trip, at)
    if not (s["current"] or s["next"]):
        return ""
    out = ['<div class="now"><h3>Right now</h3>']
    if s["current"]:
        c = s["current"]
        out.append(f'<p><b>{e(c["start"])}–{e(c["end"])} {e(c["title"])}</b> · {c["minutes_left"]} min left</p>')
    for n in s["next"]:
        near = ", ".join(f'{x["name"]} ({x["walk_min"]} min)' for x in n["choices"] if x.get("walk_min") is not None)
        out.append(f'<p>Next: <b>{e(n["start"])} {e(n["title"])}</b> in {n["starts_in"]} min{" · nearby: " + e(near) if near else ""}</p>')
    out.append("</div>")
    return "".join(out)


def _review(trip, at):
    sc = live.scorecard(trip, at)
    if not (sc["total"]["done"] or sc["total"]["skipped"] or trip.get("feedback") or trip.get("replans")):
        return ""
    rows = "".join(
        f'<tr><td>{e(d["date"])}</td><td class="n">{d["planned"]}</td><td class="n">{d["done"]}</td><td class="n">{d["changed"]}</td>'
        f'<td class="n">{d["skipped"]}</td><td class="n">{d["added"]}</td><td class="n">{"" if d["avg_drift_min"] is None else str(d["avg_drift_min"]) + " min"}</td></tr>'
        for d in sc["days"] if d["planned"] or d["added"])
    ratings = " · ".join(f'{KIND_LABEL.get(k, k)} {v}/5' for k, v in sc["ratings_by_kind"].items())
    reps = "".join(
        f'<li><div class="m">{e(r["at"])} · {e(r.get("trigger"))}</div><b>{e(r["why"])}</b><br>'
        + "<br>".join(e(_change_text(c)) for c in r.get("changes", [])) + "</li>" for r in trip.get("replans", []))
    return (f'<h2 id="actual">Plan vs actual</h2><p class="sub">Kept {round(sc["kept_share"] * 100)}% of planned blocks'
            f'{", ran " + str(sc["avg_drift_min"]) + " min behind on average" if sc["avg_drift_min"] else ""}'
            f'{" · ratings: " + e(ratings) if ratings else ""} · {sc["replans"]} replans.</p>'
            f'<table><thead><tr><th>Day</th><th class="n">Planned</th><th class="n">Done</th><th class="n">Changed</th>'
            f'<th class="n">Skipped</th><th class="n">Added</th><th class="n">Avg drift</th></tr></thead><tbody>{rows}</tbody></table>'
            + (f'<h3 style="margin-top:26px">Replans</h3><ul class="feed">{reps}</ul>' if reps else ""))


def _change_text(c):
    k = c["change"]
    if k == "moved":
        return f'Moved {c["title"]}: {c["from"]} → {c["to"]}'
    if k == "switched":
        return f'{c["title"]}: {c["from"]} → {c["to"]}'
    if k == "added":
        return f'Added {c["title"]} ({c["date"]} {c.get("start", "")})'
    return f'{k.title()} {c["title"]} ({c.get("date", "")})'


def _log(trip):
    items = trip.get("log", [])
    if not items:
        return ""
    lis = "".join(f'<li><div class="m">{e(l["at"].replace("T", " "))} · {e(l.get("source"))}</div>{e(l["text"])}</li>'
                  for l in reversed(items))
    return f'<h2 id="log">Trip log</h2><p class="sub">Check-ins from chat and photos, newest first.</p><ul class="feed">{lis}</ul>'


def render(trip: dict, at: dt.datetime | None = None) -> str:
    t = trip["trip"]
    at = at or model.now(trip)
    d0, d1 = dt.date.fromisoformat(t["start"]), dt.date.fromisoformat(t["end"])
    fb_by_block: dict[str, list] = {}
    for f in trip.get("feedback", []):
        fb_by_block.setdefault(f.get("block"), []).append(f)
    costs_html, c = _costs(trip)
    ben_html, b = _benefits(trip)
    party = ", ".join(p["name"] + (f' ({p["age"]})' if p.get("age") is not None and p["age"] < 18 else "") for p in trip.get("party", []))
    cons = trip.get("constraints", {})
    con_bits = [x for x in (", ".join(cons.get("diet", [])), cons.get("pace"), "; ".join(cons.get("rest", []))) if x]
    live_html = _live(trip, at) if d0 <= at.date() <= d1 else ""
    days_html = "".join(_day(trip, d, fb_by_block) for d in trip.get("days", []))
    pts = ", ".join(f"{v:,} {k}" for k, v in c["points_by_program"].items())
    toc = [("days", "Day by day"), ("bookings", "Bookings & tradeoffs"), ("areas", "Where to stay"), ("costs", "Costs"),
           ("benefits", "Benefits")]
    if trip.get("feedback") or trip.get("replans") or any(x.get("status", "planned") != "planned" for _, x in model.iter_blocks(trip)):
        toc.append(("actual", "Plan vs actual"))
    if trip.get("log"):
        toc.append(("log", "Trip log"))
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(t["name"])}</title><style>{CSS}</style></head><body><main>
<h1>{e(t["name"])}</h1>
<p class="lede">{e(t["destination"])} · {d0.strftime("%a %b")} {d0.day} – {d1.strftime("%a %b")} {d1.day}, {d1.year}{" · " + e(party) if party else ""}</p>
{"<p class=lede>" + e(" · ".join(con_bits)) + "</p>" if con_bits else ""}
<div class="stats">
<div class="stat"><b>{usd(c["total"].get("all_in", 0))}</b><span>all-in, points valued</span></div>
<div class="stat"><b>{usd(c["total"].get("net_cash", 0))}</b><span>cash after credits</span></div>
<div class="stat"><b>{usd(b["captured"])}</b><span>card credits captured</span></div>
<div class="stat"><b>{e(pts or "0")}</b><span>points used</span></div>
<div class="stat"><b>{usd(c["per_night"])}</b><span>per night</span></div>
</div>
<nav class="toc">{"".join(f'<a href="#{k}">{v}</a>' for k, v in toc)}</nav>
{live_html}
<h2 id="days">Day by day</h2><p class="sub">Every block has a committed pick (outlined) and nearby alternatives. Hover a choice for why it's there.</p>
{days_html}
<h2 id="bookings">Bookings &amp; tradeoffs</h2><p class="sub">Each booking decision with the options that were on the table, what each gains and gives up, and the call.</p>
{_decisions(trip)}
<h2 id="areas">Where to stay</h2><p class="sub">Neighborhoods scored 1–5 against this party's constraints.</p>
{_neighborhoods(trip)}
<h2 id="costs">Costs</h2><p class="sub">Every line, cash and points, with credits applied. Points are valued at the rate set per program.</p>
{costs_html}
<h2 id="benefits">Benefits</h2><p class="sub">{usd(b["captured"])} of credits captured by this trip; {usd(b["left"])} still open across the wallet.</p>
{ben_html}
{_review(trip, at)}
{_log(trip)}
<footer>Made with Wayfare · rendered {e(at.strftime("%Y-%m-%d %H:%M"))} ({e(t["tz"])})</footer>
</main></body></html>
"""
