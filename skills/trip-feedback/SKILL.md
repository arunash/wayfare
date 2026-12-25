---
name: trip-feedback
description: Capture ratings and notes on each recommendation during and after a trip so the plan learns what works for this family. Use after any meal or activity, or when reviewing plan vs actual.
---

# Feedback on recommendations

Run the CLI as `wayfare …` if it is installed, otherwise `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wayfare" …` (the plugin root is two folders above this skill). Every command takes the trip folder.

- After a block, ask: how was it out of 5, and did you go with the pick? Record it with `wayfare feedback <trip> <block-id> <1-5> "<note>" --choice "<what they actually chose>"`.
- Mark how the block went with `wayfare status <trip> <id> done|changed|skipped --start HH:MM --end HH:MM --note "…"`.
- **Use the feedback right away.**
  - A 5 is a pattern to repeat: the same place again, a similar vibe, the same time of day.
  - A 1–2 is a pattern to avoid: say what caused it (crowds at 1pm, a long wait, a hard-to-push stroller) and change the remaining plan's choices to avoid it. Offer **trip-replan** if it's more than a swap.
- `wayfare review <trip>` gives plan vs actual: the share of the plan kept, average lateness, ratings by kind, and what was loved or missed. Use it at day's end and after the trip, and turn it into two or three lessons for the next trip in `constraints`, e.g. "markets before 11am only".
