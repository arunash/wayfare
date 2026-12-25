"""Costs and benefits: what the trip costs in cash and points, which credits it
captures, which it leaves on the table, and which card to use for what."""
from __future__ import annotations

import datetime as dt
from collections import defaultdict


def _cpp(trip: dict, program: str | None) -> float:
    """Cents per point used to value points (set per program in wallet.points)."""
    for p in trip.get("wallet", {}).get("points", []):
        if p.get("program") == program:
            return float(p.get("cpp", 1.0))
    return 1.0


def item_amounts(trip: dict, item: dict) -> dict:
    cash = float(item.get("actual") if item.get("actual") is not None else item.get("cash", 0) or 0)
    credits = sum(float(c.get("amount", 0)) for c in item.get("credits", []))
    pts = int(item.get("points", 0) or 0)
    pts_usd = pts * _cpp(trip, item.get("program")) / 100
    return {"cash": cash, "credit_usd": credits, "net_cash": cash - credits, "points": pts, "points_usd": pts_usd,
            "all_in": cash - credits + pts_usd}


def costs(trip: dict) -> dict:
    by_cat: dict[str, dict] = defaultdict(lambda: defaultdict(float))
    rows = []
    for item in trip.get("budget", []):
        a = item_amounts(trip, item)
        cat = item.get("category", "other")
        for k, v in a.items():
            by_cat[cat][k] += v
        rows.append({**item, **a})
    total = defaultdict(float)
    for c in by_cat.values():
        for k, v in c.items():
            total[k] += v
    status = defaultdict(float)
    for r in rows:
        status[r.get("status", "estimate")] += r["net_cash"]
    cap = trip.get("constraints", {}).get("budget_cap")
    nights = max(1, (dt.date.fromisoformat(trip["trip"]["end"]) - dt.date.fromisoformat(trip["trip"]["start"])).days)
    people = max(1, len(trip.get("party", [])))
    points_by_prog = defaultdict(int)
    for r in rows:
        if r["points"]:
            points_by_prog[r.get("program") or "points"] += r["points"]
    return {"rows": rows, "by_category": {k: dict(v) for k, v in by_cat.items()}, "total": dict(total),
            "by_status": dict(status), "cap": cap, "per_night": total["all_in"] / nights,
            "per_person": total["all_in"] / people, "points_by_program": dict(points_by_prog)}


def benefits(trip: dict) -> dict:
    """Every credit in the wallet: captured by this trip, still open, or expiring unused."""
    used = defaultdict(float)
    used_by = defaultdict(list)
    for item in trip.get("budget", []):
        for c in item.get("credits", []):
            used[c["name"]] += float(c.get("amount", 0))
            used_by[c["name"]].append(item.get("item"))
    start = dt.date.fromisoformat(trip["trip"]["start"])
    out = []
    for card in trip.get("wallet", {}).get("cards", []):
        for cr in card.get("credits", []):
            amt = float(cr.get("amount", 0))
            u = used.get(cr["name"], 0.0)
            exp = cr.get("expires")
            state = "captured" if u >= amt > 0 else ("partly used" if u else "open")
            if state != "captured" and exp and dt.date.fromisoformat(exp) < start:
                state = "expires before trip"
            out.append({"card": card["name"], "credit": cr["name"], "amount": amt, "used": u, "left": max(0, amt - u),
                        "expires": exp, "applies_to": cr.get("applies_to", ""), "state": state,
                        "used_by": used_by.get(cr["name"], [])})
    return {"credits": out, "captured": sum(c["used"] for c in out), "left": sum(c["left"] for c in out
                                                                                    if c["state"] != "expires before trip"),
            "perks": [{"card": c["name"], "perk": p} for c in trip.get("wallet", {}).get("cards", []) for p in c.get("perks", [])],
            "spend_guide": spend_guide(trip)}


def spend_guide(trip: dict) -> list[dict]:
    """Best card for each kind of spend on this trip: highest earn, never a card with a
    foreign-transaction fee when the trip is abroad."""
    cards = trip.get("wallet", {}).get("cards", [])
    foreign = trip["trip"].get("foreign", False)
    cats = sorted({i.get("category", "other") for i in trip.get("budget", [])} | {"dining", "transit", "shopping"})
    guide = []
    for cat in cats:
        best, best_val, why = None, -1.0, ""
        for c in cards:
            if foreign and float(c.get("fx_fee", 0)) > 0:
                continue
            earn = float(c.get("earn", {}).get(cat, c.get("earn", {}).get("other", 1)))
            val = earn * _cpp(trip, c.get("program")) / 100
            if val > best_val:
                best, best_val = c, val
                why = f"{earn:g}x {c.get('program', 'points')} ≈ {val * 100:.1f}% back"
        if best:
            guide.append({"category": cat, "card": best["name"], "why": why + (", no FX fee" if foreign else "")})
    return guide


def fmt_usd(x: float) -> str:
    return f"${x:,.0f}"
