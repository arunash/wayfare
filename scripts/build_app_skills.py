#!/usr/bin/env python3
"""Package every Wayfare skill as a standalone skill for the Claude app (claude.ai, desktop, mobile).

    python3 scripts/build_app_skills.py            # writes dist/claude-app/<skill>/ and <skill>.zip

Each zip is self-contained: the SKILL.md (rewritten for the app's sandbox), its own copy of the
wayfare package, and run.py. The combined `wayfare` skill also carries the ten feature skills as
reference files, so it works alone. Upload a zip in Settings > Capabilities > Skills.
"""
from __future__ import annotations

import os
import re
import shutil
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "dist", "claude-app")
RUN_LINE = re.compile(r"Run the CLI as `wayfare …` if it is installed, otherwise .*?\(the plugin root is two folders above this skill\)\.( Every command takes the trip folder\.)?")

RUN_PY = '''#!/usr/bin/env python3
"""Wayfare CLI, bundled with this skill. Usage: python3 <this skill folder>/run.py <command> <trip> ..."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wayfare.cli import main  # noqa: E402

main()
'''

APP_NOTES = """## Running in the Claude app

This skill carries its own copy of the Wayfare tool. Run it as `python3 <skill>/run.py <command> <trip> …`, where `<skill>` is the folder this SKILL.md is in. Python 3.9+ and only the standard library are needed; Pillow is used for photos.

- **Where the trip lives.** Work in a folder such as `trip/` in the working directory. If the user uploaded a `trip.json` (or a zipped trip folder), copy it there first. To start fresh: `python3 <skill>/run.py new trip --name "…" --destination "…" --start YYYY-MM-DD --end YYYY-MM-DD --tz Area/City`.
- **Files don't carry over between chats.** Whenever the trip changes, save `trip.json` to the outputs folder (e.g. `/mnt/user-data/outputs/`) so the user can download it. Tell them, once, to upload it again at the start of the next chat to pick up where they left off.
- **Show, don't dump.** `render` writes `plan.html`: save it to the outputs folder or show it as an artifact.
- **Research.** Use web search if it's on; if it isn't, say which facts you couldn't check and mark them as assumptions.
"""

PHOTOS_NOTES = """- **Photos.** The app can't reach the macOS Photos library. Ask the user to upload their trip photos (JPEG or PNG; a zip is fine: unzip it), then pass the folder with `--folder <dir>`. Photo times and GPS come from each file's EXIF data, so originals work best: screenshots and messaging-app copies often lose it. iPhone HEIC files need exporting as JPEG first (in Photos, choose Export with "Most Compatible").
"""

BOOK_NOTES = """- **Memory book in the app.** Skip `book fetch`: `book prep <trip> --folder <uploaded photos>` copies full-size photos into place. Build with `book build <trip> --single` (add `--family` for the share copy). That writes one self-contained file, `book/memory-book.html` or `book/memory-book-family.html`, with every photo embedded: save it to the outputs folder to download, open or send. Videos are skipped unless ffmpeg is available.
"""

STANDALONE = """- **Other Wayfare skills.** Skill names in bold (e.g. **trip-replan**) are sibling skills. If one isn't installed, carry on: every command they use is in the same tool (`python3 <skill>/run.py --help`).
"""

COMBINED = """- **The ten feature skills** are included in `skills/<name>.md`. When a phase begins, read that file and follow it (for example `skills/trip-replan.md`). Their commands all go through this skill's `run.py`.
"""


def notes(name: str) -> str:
    n = APP_NOTES
    if name in ("trip-photos", "wayfare"):
        n += PHOTOS_NOTES
    if name in ("trip-memory-book", "wayfare"):
        n += BOOK_NOTES
    n += COMBINED if name == "wayfare" else STANDALONE
    return n


def app_body(text: str, combined: bool = False) -> str:
    """Rewrite plugin-specific lines for the app's sandbox."""
    text = RUN_LINE.sub("Run the CLI as `python3 <skill>/run.py …` (see *Running in the Claude app*). Every command takes the trip folder.", text)
    text = text.replace("`wayfare book build <trip>`: builds `book/site/` with review tools",
                        "`wayfare book build <trip> --single`: builds `book/memory-book.html` with review tools")
    text = text.replace("`wayfare book build <trip> --family`, which writes `book/site-family/` without the review tools",
                        "`wayfare book build <trip> --family --single`, which writes `book/memory-book-family.html` without the review tools")
    text = text.replace("`wayfare ", "`run.py ")
    text = text.replace("Needs macOS Photos, Pillow and ffmpeg.", "Needs Pillow; ffmpeg only for videos.")
    text = text.replace("`run.py photos <trip>` reads a *copy* of the macOS Photos library for the trip dates; nothing leaves the machine. Alternatives:",
                        "`run.py photos <trip> --folder <dir>` reads the photos the user uploaded. (On a Mac with the plugin it can read the Photos library directly.) Also:")
    text = text.replace("`run.py book prep <trip>`: copies Photos.sqlite and lists",
                        "`run.py book prep <trip> --folder <uploaded photos>`: lists")
    text = re.sub(r"^4\. `run\.py book fetch <trip>`.*$", "4. (No fetch step in the app: prep already copied the full-size photos.)", text, flags=re.M)
    text = text.replace("Offer to publish the site folder as a private page. Remind them it stays private until they share it.",
                        "Save the single-file book to the outputs folder so they can download it and send it to family.")
    if combined:
        text = text.replace("(schema: `docs/schema.md`)", "(schema: `schema.md` in this skill)")
    return text


def split(md: str):
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", md, re.S)
    return m.group(1), m.group(2)


def build() -> list[str]:
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    names = sorted(os.listdir(os.path.join(ROOT, "skills")))
    zips = []
    for name in names:
        src = os.path.join(ROOT, "skills", name, "SKILL.md")
        front, body = split(open(src).read())
        dst = os.path.join(OUT, name)
        shutil.copytree(os.path.join(ROOT, "wayfare"), os.path.join(dst, "wayfare"),
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "dl.swift"))
        with open(os.path.join(dst, "run.py"), "w") as f:
            f.write(RUN_PY)
        body = app_body(body, combined=name == "wayfare")
        head, _, rest = body.partition("\n\n")  # keep the "# Title" first
        with open(os.path.join(dst, "SKILL.md"), "w") as f:
            f.write(f"---\n{front}\n---\n{head}\n\n{notes(name)}\n{rest}")
        if name == "wayfare":
            os.makedirs(os.path.join(dst, "skills"))
            for other in names:
                if other == "wayfare":
                    continue
                _, ob = split(open(os.path.join(ROOT, "skills", other, "SKILL.md")).read())
                with open(os.path.join(dst, "skills", other + ".md"), "w") as f:
                    f.write(app_body(ob))
            shutil.copy(os.path.join(ROOT, "docs", "schema.md"), os.path.join(dst, "schema.md"))
        z = os.path.join(OUT, name + ".zip")
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
            for r, _, fs in os.walk(dst):
                for fn in sorted(fs):
                    p = os.path.join(r, fn)
                    zf.write(p, os.path.relpath(p, OUT))
        zips.append(z)
    return zips


if __name__ == "__main__":
    for z in build():
        print(f"{os.path.getsize(z) // 1024:>5} KB  {os.path.relpath(z, ROOT)}")
