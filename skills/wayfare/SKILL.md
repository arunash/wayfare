---
name: wayfare
description: Plan, run and remember a trip end to end from one trip file. Use when someone wants to plan a trip, is on a trip and checking in, needs to replan mid-trip, or wants a memory book afterwards. Routes to the phase skills.
---

# Wayfare: one trip, one file, three phases

Everything lives in `<trip>/trip.json` (schema: `docs/schema.md`). Every phase reads it and writes back to it, so the plan, the bookings, what actually happened and the memories never drift apart. Run the CLI as `wayfare …` if it is installed, otherwise `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wayfare" …` (the plugin root is two folders above this skill). Every command takes the trip folder.

## Start
`wayfare new trips/<slug> --name "…" --destination "…" --start YYYY-MM-DD --end YYYY-MM-DD --tz <IANA zone>`
Then interview briefly and fill `party` and `constraints`: ages, naps and bedtimes, diet, mobility (stroller, stairs), pace, must-dos, things to avoid, budget cap. Constraints drive every later decision. Ask only for what you can't infer.

## The ten skills, in trip order
Before the trip:
1. **trip-benefits**: load the wallet (cards, credits with expiry dates, points and transfer partners, status) and match every credit to the trip.
2. **trip-bookings**: each booking as a decision with 2–4 real options and their tradeoffs. The user decides; record the call.
3. **trip-neighborhoods**: deep research on where to stay, scored against the constraints.
4. **trip-costs**: the total, in cash and points, credits applied, against the cap.
5. **trip-itinerary**: hour by hour for every day, with a committed pick plus nearby alternatives for each meal and activity.

During the trip:
6. **trip-checkin**: talk with the traveller through the day, log how it's going, and answer "what now?".
7. **trip-photos**: sync photos to see what really happened and where the plan drifted.
8. **trip-replan**: when anything changes (a nap, a cold, rain, a hit), rewrite the rest of the trip around what matters most.
9. **trip-feedback**: rate each recommendation so the rest of the plan learns; `wayfare review` for plan vs actual.

After the trip:
10. **trip-memory-book**: a day-by-day photo book from the photos plus the trip log.

Before the trip, work in order 1 → 5 (neighborhoods usually inform the hotel booking, so do 3 before the hotel decision in 2). Render after each step: `wayfare render <trip>` writes `plan.html`. Offer to publish it as a private page. During the trip, 6–9 run in whatever order the day brings.

## House rules
- Commit to a recommendation with the numbers behind it; show alternatives, never a bare list.
- Never book, pay or email anyone without an explicit yes. Bookings are the user's to make.
- Keep confirmation numbers, card numbers and passport details out of anything published.
- Prices and hours change: say when you checked, and re-check anything older than a week before relying on it.
