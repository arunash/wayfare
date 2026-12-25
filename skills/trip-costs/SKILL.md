---
name: trip-costs
description: Show the total cost of a trip: every line in cash and points, credits applied, booked vs estimated, against a budget cap. Use when asked what a trip costs or whether it fits the budget.
---

# The whole cost, honestly

Run the CLI as `wayfare …` if it is installed, otherwise `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wayfare" …` (the plugin root is two folders above this skill). Every command takes the trip folder.

Every expense is a `budget` line with `category` (flights, lodging, transit, dining, activities, other), `item`, `cash` (USD; put the local-currency price in `item` text), optional `points` + `program`, `paid_with` (a card name from the wallet), `credits` (`[{name, amount}]`) and `status` (`estimate`, `booked`, `actual`). When a real charge arrives, set `actual` and it replaces the estimate.

Estimate what isn't booked from the plan: meals per day × the price levels of the chosen spots, rides between blocks, entry fees. Don't leave holes: insurance, tips, airport transfers, SIM or eSIM, and a buffer.

Run `wayfare costs <trip>` and report:
- the all-in figure (points valued at each program's `cpp`) and the cash after credits;
- booked vs still estimated;
- per night and per person;
- the remaining room under `constraints.budget_cap`.
Lead with the one number they asked for, then the breakdown. Never invent precision: round estimates and label them.
