---
name: trip-itinerary
description: Build an hour-by-hour plan for every day of a trip, with a committed pick plus nearby alternatives for each meal and activity, paced around naps, meals and opening hours. Use when planning the days of a trip.
---

# Hour by hour, with choices close by

Run the CLI as `wayfare …` if it is installed, otherwise `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wayfare" …` (the plugin root is two folders above this skill). Every command takes the trip folder.

For each day in `days`, set a `theme` (the day's one big thing) and fill `blocks` in order. Each block has `id` (unique, e.g. `d3-lun`), `start`, `end` (HH:MM local), `kind` (meal, activity, transit, rest, lodging, free), `title`, optional `notes`, and for meals and activities 2–3 `choices`, each with:
- `name`, `lat`, `lon`, `why` (one line, specific to this party), `price` ($–$$$$ or the entry fee), `tags` (vegan, kid-friendly, outdoor, fast…) and `walk_min` from the previous block.

`chosen` is the committed pick; the others are the fallbacks for when plans change.

Rules that make the plan work:
- **Pace for the smallest traveller.** One big thing a day, lunch as the main meal, the rest block at the real nap time, home by bedtime. Put a transit block wherever travel takes more than about 10 minutes.
- **Food near where you'll be.** Pick meal choices within about 10 minutes' walk of the block before, matching the diet. Always include one fast, low-risk option.
- **Verify** opening days and hours, timed-entry tickets, closures and holiday events for the actual dates. Note what needs booking ahead, and when.
- **Weather and crowds:** go outdoors in the mornings, and avoid free-entry days and weekend peaks for the big sights.
- Run `wayfare validate <trip>` (it catches overlaps and bad picks), then `wayfare render <trip>`.
