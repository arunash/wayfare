---
name: trip-photos
description: Use the photos being taken on a trip to track what actually happened versus the plan (which blocks happened, how late, unplanned stops). Use mid-trip to check progress, or after the trip to fill in plan vs actual.
---

# Photos as the second source of truth

Run the CLI as `wayfare …` if it is installed, otherwise `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wayfare" …` (the plugin root is two folders above this skill). Every command takes the trip folder.

`wayfare photos <trip>` reads a *copy* of the macOS Photos library for the trip dates; nothing leaves the machine. Alternatives: `--csv <file>` (columns at,lat,lon[,id]) or `--folder <dir>` (JPEGs with EXIF). Add `--dry-run` to preview.

It matches each photo to the plan block whose time window (±30 min) and place (within 0.8 km) fit best. Then it:
- marks matched blocks **done**, with the actual start and end taken from the photo times;
- lists **unconfirmed** meals and activities that have passed with no photos;
- groups **off-plan** photos that are close in time and place into likely unplanned stops.

Then talk to the traveller:
- Ask about each unconfirmed block and set it with `wayfare status <trip> <id> done|skipped|changed --note "…"`.
- Ask what each off-plan stop was. If they loved it, add it as an `added` block or note it for the replan.
- If drift is growing (e.g. +40 min by lunch), propose trimming the afternoon now with **trip-replan**.

Photos show where and when, not how it felt, so pair them with **trip-checkin** and **trip-feedback**.
