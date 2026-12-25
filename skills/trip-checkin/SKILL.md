---
name: trip-checkin
description: During a trip, check in with the traveller through the day, log how it is going, and answer "what now / where should we eat" from the live plan and their location. Use whenever someone mid-trip reports in or asks what's next.
---

# Live check-ins

Run the CLI as `wayfare …` if it is installed, otherwise `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wayfare" …` (the plugin root is two folders above this skill). Every command takes the trip folder.

- **Every message from the trip goes in the log:** `wayfare log <trip> "<their words, lightly cleaned>" --mood good|ok|tired --energy high|low`. Keep their details; these become the memory book's words later.
- **"What now?"** Run `wayfare now <trip>`, adding `--lat --lon` if they share a location. Answer in two lines: the current block and the next one, with the nearest choices and walking minutes. If they're behind, say what to drop, not just what's next.
- **Close the loop on each block.** After a meal or an activity, ask one short question: how was it, and did you go with the pick? Then run **trip-feedback**.
- **Watch for replan triggers:** tired or sick, weather, a closure, running more than 45 minutes late, or a big hit they want more of. When one appears, offer **trip-replan** right away and don't wait for the evening.
- **Morning:** a two-line summary of today, plus anything to book or bring. **Evening:** ask about the day's highlight, and ask for photos if there were none.
- Keep messages short: they're on a phone with a child in one arm.
