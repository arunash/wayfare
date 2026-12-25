---
name: trip-replan
description: Replan the rest of a trip fast when something changes (a nap runs long, a child gets sick, rain, a closure, or a big hit they want more of), optimizing for what matters most and recording exactly what changed. Use mid-trip whenever the plan stops fitting.
---

# Replan the rest of the trip

Run the CLI as `wayfare …` if it is installed, otherwise `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wayfare" …` (the plugin root is two folders above this skill). Every command takes the trip folder.

1. `wayfare replan <trip> --trigger "<what changed>"` snapshots the plan and prints a brief: party, constraints, fixed bookings, remaining blocks, the last 36 hours of log, and what they liked and disliked.
2. **Decide what matters most now,** in this order:
   1. health and rest for the smallest traveller;
   2. fixed bookings (timed tickets, flights) and must-dos;
   3. more of what they rated 4–5, less of what they rated 1–2;
   4. shorter drives.
   Say the trade in one line, e.g. "We lose Xochimilco; the Christmas lights move to Wednesday evening."
3. **Edit `trip.json` directly:**
   - set dropped blocks to `"status": "skipped"`, so they stay visible in plan vs actual;
   - give new blocks `"status": "added"`;
   - move times, or switch `chosen` to a fallback that's already in `choices`;
   - keep block ids stable, so the diff stays readable.
4. `wayfare replan <trip> --commit --trigger "…" --why "<the trade, one or two sentences>"` validates the plan, records every change (moved, switched, added or dropped) and keeps the snapshot.
5. Tell the traveller what changed for **today** first, in three lines or fewer, then the rest. Re-render the page.

Never cancel or rebook anything yourself. If a booking should change, say which one, by when, and what it costs.
