---
name: trip-benefits
description: Map every card credit, perk, points balance and status to a trip so nothing is left on the table. Use when planning a trip, choosing how to pay for a booking, or asking which card to use abroad.
---

# Use every benefit

Run the CLI as `wayfare …` if it is installed, otherwise `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wayfare" …` (the plugin root is two folders above this skill). Every command takes the trip folder.

1. **Collect the wallet** into `wallet`. For each card: `name`, `program`, `fx_fee` (percent), `earn` by category (dining, lodging, flights, transit, other), `credits` (`name`, `amount`, `expires`, `applies_to` with the exact rule, e.g. "2+ night prepaid stay in the issuer's portal"), and `perks` (breakfast, lounge, free bags, late checkout). Points go in `wallet.points` with `balance`, `cpp` (the cents-per-point floor you'll accept) and `transfers_to`. Ask the user; don't guess balances. If they share statements or the issuer's benefit page, read those.
2. **Hunt for fits.** For every credit expiring before or soon after the trip, find the booking it could cover, and write the rule out. Credits often come with conditions: portal-only, a minimum number of nights, one per year, or no stacking with another credit. Flag any credit that would expire unused.
3. **Points vs cash per booking.** Value = (cash price − taxes on the award) ÷ points. Use points only above the `cpp` floor. Check transfer partners for sweet spots, and say plainly when award space must be checked by the user on the airline site.
4. **Attach credits to budget lines** (`budget[].credits`) once a booking is made, so `wayfare benefits` shows them as captured.
5. Run `wayfare benefits <trip>` and report:
   - what's captured and what's still open, with dates;
   - which card to use for each kind of spend (it never picks a card with an FX fee abroad);
   - perks to use on the trip (breakfast, lounge, late checkout).

Never move points or apply for cards. Recommend; the user acts.
