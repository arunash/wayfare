# trip.json

One file per trip. `wayfare new` writes an empty one and `wayfare validate` checks it. The example at `examples/cdmx-family/trip.json` uses every field.

| Key | What goes in it |
|---|---|
| `trip` | `name`, `destination`, `start` / `end` (YYYY-MM-DD), `tz` (destination IANA zone; all block times are local to it), `home_tz`, `currency`, `local_currency`, `fx`, `foreign` (true = never pick a card with an FX fee) |
| `party` | `[{name, role, age?, notes?}]` |
| `constraints` | `diet[]`, `pace`, `rest[]` (naps, bedtimes), `mobility[]`, `must[]`, `avoid[]`, `budget_cap` (USD) |
| `wallet.cards` | `[{name, program, fx_fee, earn: {dining, lodging, flights, transit, other}, credits: [{name, amount, expires, applies_to}], perks: []}]` |
| `wallet.points` | `[{program, balance, cpp, transfers_to: []}]`. `cpp` = the cents per point you value them at; used for every points figure |
| `neighborhoods` | `[{name, scores: {axis: 1-5}, why, watchouts, pick?}]` |
| `decisions` | `[{id, topic, criteria[], options: [{name, cash?, points?, program?, credits[], pros[], cons[], refundable_until}], chosen, why}]` |
| `bookings` | `[{id, type, name, decision?, cancel_by?, flexible?}]`. Keep confirmation numbers out of anything you publish |
| `budget` | `[{category, item, cash, actual?, points?, program?, paid_with, credits: [{name, amount}], status: estimate\|booked\|actual}]`. Credit names must match `wallet.cards[].credits[].name` to show as captured |
| `days` | `[{date, theme, blocks: [...]}]` |
| `days[].blocks` | `{id, start, end, kind: meal\|activity\|transit\|rest\|lodging\|free, title, notes?, place?, choices: [{name, lat, lon, why, price, tags[], walk_min?}], chosen?, status: planned\|done\|skipped\|changed\|added, actual?: {start, end, note, source}}` |
| `log` | `[{at, source: chat\|photo\|system, text, mood?, energy?}]` |
| `feedback` | `[{at, block, rating: 1-5, note, choice?}]` |
| `replans` | `[{at, trigger, why, changes: [{change: moved\|switched\|added\|dropped\|removed, id, ...}], snapshot}]`. Snapshots live in `history/` |
| `photos` | `{synced_at, items: [{id, at, lat?, lon?, block?}]}` |

Times: `at` values are ISO 8601. A time without an offset is read in `trip.tz`.

The memory book keeps its own `book/content.json` (chapters, picks and captions), written by `wayfare book draft` and edited by Claude and you.
