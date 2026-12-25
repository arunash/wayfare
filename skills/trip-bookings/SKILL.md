---
name: trip-bookings
description: Make each trip booking (flights, hotel, transfers, tickets) as an explicit decision with 2-4 real options and their tradeoffs. Use whenever a reservation or booking is being chosen.
---

# Bookings as decisions, with tradeoffs

Run the CLI as `wayfare …` if it is installed, otherwise `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wayfare" …` (the plugin root is two folders above this skill). Every command takes the trip folder.

For each booking add an entry to `decisions`:
- `topic` and `criteria`: what this party actually cares about. Take these from `constraints`: nap times, arrival before bedtime, a stroller, a quiet room, cancellation.
- 2–4 `options`, each with:
  - real prices (`cash`, or `points` + `program`) and the date you checked them;
  - `credits` and perks it captures;
  - `pros` (what it gains), `cons` (what it gives up) and `refundable_until`.
  Always include the cheapest sensible option and the most comfortable one, so the spread is visible.
- `chosen` and `why`: the call in one or two sentences. Quote the real cost gap after credits and perks, e.g. " more cash, but the credit, breakfast and property credit make the real gap ~".

Rules:
- Present the table, recommend one, and let the user choose. Do not book.
- Once booked, add it to `bookings` (type, name, `cancel_by`, `decision`; keep confirmation numbers out of published pages) and add a `budget` line with `status: "booked"` and any credits it captures.
- Put cancel-by dates in front of the user. Re-check prices before the free-cancel deadline, and suggest rebooking if they have dropped.
- Then run `wayfare render <trip>`: the "Bookings & tradeoffs" section shows every decision.
