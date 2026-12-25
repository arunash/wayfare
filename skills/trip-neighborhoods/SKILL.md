---
name: trip-neighborhoods
description: Deep research on which neighborhood to stay in, scored against the party's real constraints (kids, naps, diet, mobility, noise). Use before choosing lodging.
---

# Where to stay: research, then score

Run the CLI as `wayfare …` if it is installed, otherwise `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wayfare" …` (the plugin root is two folders above this skill). Every command takes the trip folder.

1. **Read the constraints first.** For example: a 4-year-old who naps at 1:30 means getting back to the room mid-day; a stroller means flat, even sidewalks; a vegetarian diet means food density matters; light sleepers need quiet streets.
2. **Shortlist 4–6 areas** with real research: current travel writing, local forums, transit maps, and recent reviews of family stays. Use several sources and prefer recent ones. Note when and where you found each claim.
3. **Score each area 1–5** on axes that follow from the constraints (e.g. walk, kid, food, quiet, central) in `neighborhoods[].scores`. Write `why` (concrete: name the park, the playground, the streets) and `watchouts` (noise streets, hills, safety at night, distance to the must-dos).
4. **Pick one** (`pick: true`) and say what you'd trade off by picking the runner-up instead.
5. Check the distance from each finalist to every must-do and to the airport, since a nap-time round trip has to fit.

The scores feed the hotel decision in **trip-bookings**. Render to show the matrix.
