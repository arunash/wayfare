# Wayfare

**Plan, run and remember a family trip with Claude, from one trip file.**

Wayfare is a [Claude Code](https://claude.com/claude-code) plugin plus a small local CLI. It came out of planning and taking a family trip to Mexico City with Claude. The bookings, the hour-by-hour plan, the check-ins from the road, the photos, the replans and the memory book at the end all lived in one conversation, and it worked better than any travel app. Wayfare makes that repeatable for any trip.

![The plan page for the example trip, rendered mid-trip](docs/plan-top.png)

## What it does

**Before the trip**

1. **Uses every benefit.** It loads your cards, credits (with expiry dates and the fine print), points, transfer partners and status, then finds the booking each credit fits. It flags credits about to expire unused and tells you which card to use for each kind of spend (never one with an FX fee abroad).
2. **Shows the tradeoffs.** Every booking is a decision with 2–4 real options: cash, points, credits captured, what each gains, what it gives up and the cancel-by date. Then it makes a call that quotes the real gap after credits and perks.
3. **Researches neighborhoods against your constraints.** Naps, a stroller, the diet, noise and distance to the must-dos. It scores each area 1–5 and is specific about the watch-outs.
4. **Totals the trip.** Every line in cash and points, credits applied, booked vs estimated, per night and per person, against your budget cap.
5. **Plans hour by hour, every day.** Each meal and activity block has a committed pick plus nearby alternatives: walking minutes, price, diet tags and why it fits *this* family. It's paced around the smallest traveller.

**During the trip**

6. **Checks in with you.** Tell it how the day is going in plain words. It logs everything and answers "what now?" and "where do we eat?" from the live plan and where you are.
7. **Reads your photos.** Photo times and places show which blocks really happened, how late you're running and where you wandered off-plan. It reads a copy of your Photos library locally; nothing leaves your machine.
8. **Replans fast.** A nap runs long, a cold, rain, or a park she wants to go back to. It rewrites the rest of the trip around what matters most and records exactly what moved, what was dropped and why.
9. **Learns from feedback.** Rate each recommendation as you go. The remaining plan leans toward the 5s and away from whatever caused the 2s, e.g. "markets at 1pm with a stroller".

**After the trip**

10. **Makes the memory book.** A day-by-day photo book web page built from your photos and the trip log, with captions in your own words. There's a review version (tap "Remove from book") and a clean family version to share.

![Booking decisions with tradeoffs](docs/tradeoffs.png)

## Skills

Every feature is its own skill, and `wayfare` is the combined skill that runs the whole trip. Install all of them or only the one you need, in Claude Code or the Claude app (see [Install](#install)). Then just describe what you want; Claude picks the right skill. In Claude Code you can also call any skill directly, e.g. `/wayfare:trip-replan`.

| # | Skill | Use it to |
|---|---|---|
| ★ | `wayfare` | Run the whole trip end to end: start the trip file, then hand off to the ten skills below |
| 1 | `trip-benefits` | Put every card credit, perk and point to work; pick the card for each spend |
| 2 | `trip-bookings` | Choose flights, hotels, transfers and tickets from real options with tradeoffs |
| 3 | `trip-neighborhoods` | Research and score where to stay against your family's constraints |
| 4 | `trip-costs` | Total the trip in cash and points, credits applied, against the budget |
| 5 | `trip-itinerary` | Plan every day hour by hour, with food and activities close by |
| 6 | `trip-checkin` | Chat through the trip; log the day; answer "what now?" |
| 7 | `trip-photos` | Match photos to the plan to see what really happened |
| 8 | `trip-replan` | Rewrite the rest of the trip when plans change, and record why |
| 9 | `trip-feedback` | Rate recommendations; plan vs actual; lessons for next time |
| 10 | `trip-memory-book` | Turn the photos and the trip log into a shareable memory book |

## Install

There are two ways in. Both give you the same 11 skills.

### Claude Code (plugin)

```
/plugin marketplace add arunash/wayfare
/plugin install wayfare@wayfare
```

Then just talk: *"Plan a week in Lisbon in April for us and our 3-year-old. Here are our cards…"*. The `wayfare` skill takes it from there.

### Claude app: claude.ai, desktop or mobile (standalone skills)

1. Download the zip for the skill you want from the [latest release](https://github.com/arunash/wayfare/releases/latest): `wayfare.zip` for the whole assistant, or just one feature, like `trip-replan.zip` or `trip-memory-book.zip`.
2. In Claude, open **Settings → Capabilities**, make sure code execution is on, and upload the zip under **Skills**.
3. Start a chat and describe your trip.

Each zip is self-contained, with its own copy of the Wayfare tool, so any one skill works without the others. Some things are different in the app:

- **Your trip file.** Files don't carry over between chats, so Claude hands you `trip.json` whenever it changes. Upload it at the start of the next chat to pick up where you left off.
- **Photos.** Upload them, or a zip of them. Originals keep the time and location the photo skills use; iPhone HEIC photos need exporting as JPEG first.
- **The memory book.** You get one self-contained `.html` file with every photo inside, ready to download and send to family.

Custom skills in the app need a Pro, Max, Team or Enterprise plan with code execution turned on.

To build the zips yourself: `python3 scripts/build_app_skills.py`, which writes `dist/claude-app/`.

### Just the CLI

`python3 scripts/wayfare --help`, or `pip install -e .` to get `wayfare` on your PATH. The core needs only Python 3.9+. The memory book also needs Pillow. Videos need ffmpeg, and reading photos straight from the macOS Photos library needs a Mac; otherwise point it at a folder with `--folder`.

## Try the example

`examples/cdmx-family/` is a fictional family's Mexico City week, frozen mid-trip on day four, just after a replan: the child caught a cold, so Xochimilco was dropped and the Christmas lights moved to Wednesday.

```
scripts/wayfare costs     examples/cdmx-family
scripts/wayfare benefits  examples/cdmx-family
scripts/wayfare now       examples/cdmx-family --at 2026-12-21T12:40
scripts/wayfare review    examples/cdmx-family --at 2026-12-21T12:40
scripts/wayfare render    examples/cdmx-family --at 2026-12-21T12:40   # -> plan.html
```

Replay the photo sync: `scripts/wayfare photos examples/cdmx-family --csv examples/cdmx-family/photos-dec19-20.csv --dry-run`.

## How it fits together

```
trip.json ──► wayfare render ──► plan.html (plan · tradeoffs · costs · benefits · plan vs actual · log)
   ▲
   ├── skills write it:  trip-benefits · trip-neighborhoods · trip-bookings · trip-costs · trip-itinerary
   ├── during the trip:  trip-checkin (log) · trip-photos (actuals) · trip-feedback (ratings) · trip-replan (history/)
   └── afterwards:       trip-memory-book → book/site/ and book/site-family/
```

One JSON file is the source of truth ([schema](docs/schema.md)). Claude does the research, judgement and writing through the skills. The CLI does the deterministic parts: validation, cost math, credit tracking, nearest options, photo matching, replan diffs, rendering and building the book.

| Command | What it does |
|---|---|
| `new` | Start a trip folder |
| `validate` | Catch overlaps, bad picks, unknown cards |
| `costs` / `benefits` | Total cost; credits captured or open; which card where |
| `render` | The plan page |
| `now` | Current and next block, with nearby choices and walking times |
| `log` / `feedback` / `status` | Check-ins, ratings, done/skipped/changed |
| `photos` | Match photos to the plan; drift; off-plan stops |
| `replan` | Snapshot + brief, then `--commit` to record what changed and why |
| `review` | Plan-vs-actual scorecard |
| `book prep\|draft\|fetch\|build` | The memory book |

## Privacy

Your trips live in your own folders (`trips/` is git-ignored). The photo tools read a *copy* of the Photos database and download picks through Apple's PhotoKit. Nothing is uploaded unless you choose to publish a page. Keep confirmation and card numbers out of anything you share. Wayfare never books, pays or emails anyone for you.

## Tests

```
python3 -m unittest discover -s tests
```

MIT licensed.
