---
name: trip-memory-book
description: Turn a trip's photos and the trip log into a day-by-day photo memory book web page, with a family version for sharing. Use after (or near the end of) a trip.
---

# The memory book

Run the CLI as `wayfare …` if it is installed, otherwise `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wayfare" …` (the plugin root is two folders above this skill). Every command takes the trip folder. Needs Pillow; ffmpeg for videos; macOS Photos for the library import. Not on a Mac, or photos came from someone else? Use `wayfare book prep <trip> --folder <dir>` instead and skip `fetch`. Add `--single` to `build` for one self-contained `.html` file with every photo embedded.

1. `wayfare book prep <trip>`: copies Photos.sqlite and lists the trip's photos (time, place, quality score). It writes contact sheets to `book/work/sheets/`, one per day, each photo labeled with its id and time.
2. `wayfare book draft <trip>`: writes `book/content.json` with one chapter per day. Picks favour one strong photo per plan block, then the best of the rest, without near-duplicates. Intros are seeded from that day's log.
3. **Edit like a person who was there.** Look at each contact sheet.
   - Swap in the photos that matter: faces, the child's moments, the places from the plan.
   - Aim for 8–15 photos per day, with a video or two.
   - Rewrite each chapter's `title`, `intro` (from the log, in their voice: warm, specific, short) and every caption. Never guess at names or rides you can't see; keep vague captions honest.
   - Pick a `hero` photo for the cover. Use `herofit: "contain"` if the hero is a portrait shot, so it isn't cropped.
   - Set colours that fit the place.
4. `wayfare book fetch <trip>`: downloads full-size copies of the picks from iCloud through PhotoKit.
5. `wayfare book build <trip>`: builds `book/site/` with review tools, so the family can tap "Remove from book" and copy you a list. Apply their list, then build the share copy with `wayfare book build <trip> --family`, which writes `book/site-family/` without the review tools.
6. Offer to publish the site folder as a private page. Remind them it stays private until they share it.
