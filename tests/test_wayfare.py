import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from wayfare import live, model, money, photos, render, replan  # noqa: E402

EXAMPLE = os.path.join(ROOT, "examples", "cdmx-family")


def fresh():
    d = tempfile.mkdtemp()
    shutil.copy(os.path.join(EXAMPLE, "trip.json"), d)
    return d


class Model(unittest.TestCase):
    def test_example_is_valid(self):
        self.assertEqual(model.validate(model.load(EXAMPLE)), [])

    def test_overlap_is_caught(self):
        t = model.load(EXAMPLE)
        t["days"][1]["blocks"][1]["start"] = "08:30"
        self.assertTrue(any("starts before" in e for e in model.validate(t)))

    def test_bad_choice_is_caught(self):
        t = model.load(EXAMPLE)
        _, b = model.find_block(t, "d2-lun")
        b["chosen"] = "Nowhere"
        self.assertTrue(any("not one of its choices" in e for e in model.validate(t)))

    def test_new_trip_has_one_day_per_date(self):
        t = model.new_trip("x", "y", "2027-02-20", "2027-02-26", "Asia/Kolkata")
        self.assertEqual(len(t["days"]), 7)
        self.assertEqual(model.validate(t), [])


class Money(unittest.TestCase):
    def test_totals(self):
        c = money.costs(model.load(EXAMPLE))
        self.assertAlmostEqual(c["total"]["cash"], 7193)
        self.assertAlmostEqual(c["total"]["credit_usd"], 750)
        self.assertAlmostEqual(c["total"]["all_in"], 6443)

    def test_points_are_valued(self):
        t = model.load(EXAMPLE)
        t["budget"].append({"category": "lodging", "item": "award night", "cash": 0, "points": 20000, "program": "Bank points"})
        self.assertAlmostEqual(money.costs(t)["total"]["points_usd"], 300)

    def test_actual_replaces_estimate(self):
        t = model.load(EXAMPLE)
        t["budget"][-2]["actual"] = 900
        self.assertAlmostEqual(money.costs(t)["by_category"]["dining"]["cash"], 900)

    def test_benefits_states(self):
        b = money.benefits(model.load(EXAMPLE))
        states = {x["credit"]: x["state"] for x in b["credits"]}
        self.assertEqual(states["Hotel-portal credit"], "captured")
        self.assertEqual(states["Hotel credit"], "open")
        self.assertEqual(b["left"], 100)

    def test_spend_guide_skips_fx_fee_cards_abroad(self):
        g = money.spend_guide(model.load(EXAMPLE))
        self.assertNotIn("Cash-back card", {x["card"] for x in g})
        self.assertEqual({x["category"]: x["card"] for x in g}["flights"], "Airline-focused card")


class Live(unittest.TestCase):
    def test_now_finds_current_and_next(self):
        t = model.load(EXAMPLE)
        s = live.status_at(t, model.parse_at(t, "2026-12-23T09:30"))
        self.assertEqual(s["current"]["id"], "d6-castle")
        self.assertEqual(s["next"][0]["id"], "d6-row")

    def test_choices_sorted_with_walking_time(self):
        t = model.load(EXAMPLE)
        s = live.status_at(t, model.parse_at(t, "2026-12-19T11:40"), here=(19.4174, -99.1726))
        lunch = s["next"][0]
        self.assertTrue(lunch["choices"][0]["chosen"])
        self.assertIn("walk_min", lunch["choices"][1])

    def test_feedback_validates(self):
        t = model.load(EXAMPLE)
        with self.assertRaises(KeyError):
            live.add_feedback(t, "nope", 4)
        with self.assertRaises(ValueError):
            live.add_feedback(t, "d2-lun", 9)


class Photos(unittest.TestCase):
    def setUp(self):
        self.t = model.new_trip("t", "CDMX", "2026-12-19", "2026-12-19", "America/Mexico_City")
        self.t["days"][0]["blocks"] = [
            {"id": "mus", "start": "09:30", "end": "11:30", "kind": "activity", "title": "Museum",
             "choices": [{"name": "Museo", "lat": 19.4260, "lon": -99.1863}]},
            {"id": "lun", "start": "12:00", "end": "13:00", "kind": "meal", "title": "Lunch",
             "choices": [{"name": "Lardo", "lat": 19.4146, "lon": -99.1737}]},
            {"id": "park", "start": "16:00", "end": "17:00", "kind": "activity", "title": "Park",
             "choices": [{"name": "Parque", "lat": 19.4121, "lon": -99.1695}]}]

    def test_match_marks_done_and_drift(self):
        ph = [{"id": "a", "at": "2026-12-19T09:55", "lat": 19.4261, "lon": -99.1862},
              {"id": "b", "at": "2026-12-19T11:20", "lat": 19.4259, "lon": -99.1864}]
        rep = photos.match(self.t, ph, model.parse_at(self.t, "2026-12-19T20:00"))
        _, b = model.find_block(self.t, "mus")
        self.assertEqual(b["status"], "done")
        self.assertEqual(b["actual"]["start"], "09:55")
        self.assertEqual(rep["blocks"][0]["drift_min"], 25)
        self.assertEqual({u["id"] for u in rep["unconfirmed"]}, {"lun", "park"})

    def test_far_photos_are_off_plan(self):
        ph = [{"id": "x", "at": "2026-12-19T12:10", "lat": 19.3561, "lon": -99.1718},
              {"id": "y", "at": "2026-12-19T12:30", "lat": 19.3562, "lon": -99.1719}]
        rep = photos.match(self.t, ph, model.parse_at(self.t, "2026-12-19T20:00"))
        self.assertEqual(rep["matched"], 0)
        self.assertEqual(rep["off_plan"][0]["count"], 2)

    def test_csv_source(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "p.csv")
        with open(p, "w") as f:
            f.write("at,lat,lon\n2026-12-19T12:15,19.4146,-99.1737\n")
        items = photos.from_csv(self.t, p)
        self.assertEqual(items[0]["at"], "2026-12-19T12:15-06:00")


class Replan(unittest.TestCase):
    def test_commit_records_changes(self):
        d = fresh()
        t = model.load(d)
        replan.begin(d, "rain", model.parse_at(t, "2026-12-22T07:00"))
        t = model.load(d)
        _, b = model.find_block(t, "d6-row")
        b["status"] = "skipped"
        _, l = model.find_block(t, "d6-lun")
        l["chosen"] = "Pan Comido"
        model.save(d, t)
        e = replan.commit(d, "rain all day", "rain")
        kinds = {(c["change"], c["id"]) for c in e["changes"]}
        self.assertIn(("dropped", "d6-row"), kinds)
        self.assertIn(("switched", "d6-lun"), kinds)
        self.assertEqual(len(model.load(d)["replans"]), 1 + len(model.load(EXAMPLE)["replans"]))

    def test_commit_refuses_invalid_plan(self):
        d = fresh()
        t = model.load(d)
        replan.begin(d, "x", model.parse_at(t, "2026-12-22T07:00"))
        t = model.load(d)
        model.find_block(t, "d6-lun")[1]["chosen"] = "Nowhere"
        model.save(d, t)
        with self.assertRaises(SystemExit):
            replan.commit(d, "bad")


class Render(unittest.TestCase):
    def test_render_has_every_section(self):
        t = model.load(EXAMPLE)
        h = render.render(t, model.parse_at(t, "2026-12-21T12:40"))
        for s in ("Right now", "Day by day", "Bookings &amp; tradeoffs", "Where to stay", "Costs", "Benefits",
                  "Plan vs actual", "Trip log"):
            self.assertIn(s, h)
        self.assertNotIn("{{", h)

    def test_cli_runs(self):
        out = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "wayfare"), "costs", EXAMPLE, "--json"],
                             capture_output=True, text=True, check=True).stdout
        self.assertEqual(round(json.loads(out)["total"]["all_in"]), 6443)


class AppPackaging(unittest.TestCase):
    def test_folder_book_and_single_file(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("needs Pillow")
        from wayfare import book
        d, up = fresh(), tempfile.mkdtemp()
        os.makedirs(os.path.join(up, "sub"))
        for i, (day, h) in enumerate([("19", 10), ("19", 17), ("20", 11), ("26", 9)]):
            im = Image.new("RGB", (800, 600), (40 * i, 90, 160))
            ex = im.getexif()
            ex[306] = f"2026:12:{day} {h:02d}:05:00"
            im.save(os.path.join(up, "sub" if i % 2 else "", f"IMG_{i}.jpg"), exif=ex)
        r = book.prep(d, folder=up)
        self.assertEqual(r["photos"], 3)  # the Dec 26 photo is outside the trip
        book.draft(d)
        self.assertEqual(book.fetch(d), 0)
        book.build(d, family=True, single=True)
        one = open(os.path.join(d, "book", "memory-book-family.html")).read()
        self.assertIn("data:image/jpeg;base64,", one)
        self.assertNotIn('src="data.js"', one)

    def test_app_skills_are_standalone(self):
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        import build_app_skills as b
        out = tempfile.mkdtemp()
        b.OUT = os.path.join(out, "claude-app")
        zips = b.build()
        self.assertEqual(len(zips), 11)
        for z in zips:
            name = os.path.basename(z)[:-4]
            sk = os.path.join(b.OUT, name)
            md = open(os.path.join(sk, "SKILL.md")).read()
            self.assertNotIn("CLAUDE_PLUGIN_ROOT", md)
            self.assertNotIn("`wayfare ", md)
            self.assertTrue(md.startswith(f"---\nname: {name}\n"))
            res = subprocess.run([sys.executable, os.path.join(sk, "run.py"), "costs", EXAMPLE, "--json"],
                                 capture_output=True, text=True, cwd=out)
            self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(len(os.listdir(os.path.join(b.OUT, "wayfare", "skills"))), 10)


if __name__ == "__main__":
    unittest.main()
