"""exercise_images.py: search, add, library, check, offline fallback. The network is always mocked."""
import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import EXAMPLE_WEEK, SKILL, run

import exercise_images as ei
from coach_init import init

JPEG = b"\xff\xd8\xff\xe0fake-jpeg"
DB = [
    {"id": "Dumbbell_Step_Ups", "name": "Dumbbell Step Ups", "equipment": "dumbbell",
     "primaryMuscles": ["quadriceps"], "instructions": ["Step up.", "Step down."],
     "images": ["Dumbbell_Step_Ups/0.jpg", "Dumbbell_Step_Ups/1.jpg"]},
    {"id": "Side_Bridge", "name": "Side Bridge", "equipment": "body only", "primaryMuscles": ["abdominals"],
     "images": ["Side_Bridge/0.jpg", "Side_Bridge/1.jpg"]},
    {"id": "Split_Squat_with_Dumbbells", "name": "Split Squat with Dumbbells", "equipment": "dumbbell",
     "primaryMuscles": ["quadriceps"], "images": ["Split_Squat_with_Dumbbells/0.jpg", "Split_Squat_with_Dumbbells/1.jpg"]},
]


def fake_fetch(url, timeout=30):
    if url == ei.DB_JSON:
        return json.dumps(DB).encode()
    if url.startswith(ei.DB_IMG):
        return JPEG
    raise LookupError(url)


def offline_fetch(url, timeout=30):
    raise ei.Offline("cannot reach raw.githubusercontent.com: no network")


def cli(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = ei.main([str(a) for a in args])
    return code, out.getvalue(), err.getvalue()


class ExerciseImagesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name) / "ws"
        init(self.ws, name="Sam")
        self.args = ("--workspace", self.ws)

    def tearDown(self):
        self.tmp.cleanup()

    def test_template_files_exist(self):
        for rel in ("data/strength/README.md", "data/strength/program.md", "data/strength/exercise-library.md",
                    "data/plans/workout-bank.md"):
            self.assertTrue((self.ws / rel).is_file(), rel)

    def test_search_caches_db_then_works_offline(self):
        with mock.patch.object(ei, "fetch", side_effect=fake_fetch):
            code, out, _ = cli(*self.args, "search", "step")
        self.assertEqual(code, 0)
        self.assertIn("Dumbbell_Step_Ups | Dumbbell Step Ups | dumbbell | quadriceps", out)
        self.assertTrue((self.ws / "data/strength" / ei.CACHE_NAME).is_file())
        with mock.patch.object(ei, "fetch", side_effect=offline_fetch):
            code, out, _ = cli(*self.args, "search", "split", "squat")
        self.assertEqual(code, 0)
        self.assertIn("Split_Squat_with_Dumbbells", out)
        with mock.patch.object(ei, "fetch", side_effect=offline_fetch):
            code, out, _ = cli(*self.args, "search", "zzz")
        self.assertEqual(code, 1)

    def test_add_writes_photos_meta_and_library(self):
        with mock.patch.object(ei, "fetch", side_effect=fake_fetch) as f:
            code, out, err = cli(*self.args, "add", "Dumbbell_Step_Ups", "--name", "Step-up")
            self.assertEqual(code, 0, err)
            calls = f.call_count
            code, out, _ = cli(*self.args, "add", "Dumbbell_Step_Ups")  # photos present: no download
            self.assertEqual(code, 0)
            self.assertEqual(f.call_count, calls)
            self.assertIn("already present", out)
        d = self.ws / "data/strength/images/Dumbbell_Step_Ups"
        self.assertEqual((d / "0.jpg").read_bytes(), JPEG)
        self.assertEqual((d / "1.jpg").read_bytes(), JPEG)
        meta = json.loads((d / "meta.json").read_text())
        self.assertEqual(meta["plan_name"], "Step-up")
        self.assertIn("Unlicense", meta["source"])
        lib = (self.ws / "data/strength/exercise-library.md").read_text()
        self.assertIn("| Step-up | Dumbbell_Step_Ups | dumbbell | quadriceps | yes |", lib)
        self.assertFalse(list(SKILL.rglob("*.jpg")), "photos must never land in the skill folder")

    def test_add_rejects_bad_ids_and_non_jpeg(self):
        with mock.patch.object(ei, "fetch", side_effect=fake_fetch):
            self.assertEqual(cli(*self.args, "add", "../etc")[0], 1)
            self.assertEqual(cli(*self.args, "add", "Not_In_Db")[0], 1)

        def html_fetch(url, timeout=30):
            return json.dumps(DB).encode() if url == ei.DB_JSON else b"<html>"
        with mock.patch.object(ei, "fetch", side_effect=html_fetch):
            code, _, err = cli(*self.args, "add", "Side_Bridge")
        self.assertEqual(code, 1)
        self.assertIn("not a JPEG", err)
        self.assertFalse((self.ws / "data/strength/images/Side_Bridge/0.jpg").exists())

    def test_offline_add_gives_text_card_fallback(self):
        with mock.patch.object(ei, "fetch", side_effect=offline_fetch):
            code, _, err = cli(*self.args, "add", "Side_Bridge")
        self.assertEqual(code, 3)
        self.assertIn("offline", err)
        self.assertIn("text card", err)
        self.assertIn("cue", err)

    def test_check_and_fill_week_json(self):
        week = json.loads(EXAMPLE_WEEK.read_text())
        for day in week["days"]:
            for s in day["sessions"]:
                for e in s.get("exercises", []):
                    if e.get("ref") == "Split_Squat_with_Dumbbells":
                        e["ref"] = "Dumbbell_Step_Ups"
                    if e["name"].startswith("Warm-up"):
                        e.pop("cue", None)
        path = self.ws / "data/plans/weeks/2027-W03.json"
        path.write_text(json.dumps(week, indent=2))
        with mock.patch.object(ei, "fetch", side_effect=fake_fetch):
            cli(*self.args, "add", "Dumbbell_Step_Ups")
        code, out, _ = cli(*self.args, "check", path, "--fill")
        self.assertEqual(code, 1)
        self.assertIn("MISSING", out)
        self.assertIn("NO-REF", out)
        self.assertIn("filled images for 1", out)
        filled = [e for d in json.loads(path.read_text())["days"] for s in d["sessions"]
                  for e in s.get("exercises", []) if e.get("ref") == "Dumbbell_Step_Ups"][0]
        self.assertEqual(filled["images"], ["../../strength/images/Dumbbell_Step_Ups/0.jpg",
                                            "../../strength/images/Dumbbell_Step_Ups/1.jpg"])
        for p in filled["images"]:
            self.assertTrue((path.parent / p).is_file())
        # a week where every exercise has photos or is a text card passes
        for day in week["days"]:
            for s in day["sessions"]:
                s["exercises"] = [{"name": "Step-up", "dose": "8 each leg", "ref": "Dumbbell_Step_Ups"},
                                  {"name": "Calf stretch", "dose": "45 s", "cue": "Heel down, knee straight."}] \
                    if s.get("exercises") else s.get("exercises", [])
                if not s["exercises"]:
                    s.pop("exercises")
        path.write_text(json.dumps(week, indent=2))
        code, out, _ = cli(*self.args, "check", path, "--fill")
        self.assertEqual(code, 0, out)
        r = run("week_page.py", path, "--no-open")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("data:image/jpeg;base64", (path.parent / "week-2027-W03.html").read_text())

    def test_check_html(self):
        page = self.ws / "page.html"
        page.write_text('<figure data-exercise="Side_Bridge"></figure>')
        code, out, _ = cli(*self.args, "check", page)
        self.assertEqual(code, 1)
        self.assertIn("add Side_Bridge", out)
        self.assertEqual(cli(*self.args, "check", page, "--fill")[0], 2)

    def test_library_and_cli_surface(self):
        code, out, _ = cli(*self.args, "library")
        self.assertEqual(code, 0)
        self.assertIn("0 exercises", out)
        r = run("exercise_images.py", "--help")
        self.assertEqual(r.returncode, 0)
        self.assertIn("{search,add,check,library}", r.stdout)
        r = run("exercise_images.py", "library", cwd=self.tmp.name, env={**os.environ, "COACH_WORKSPACE": ""})
        self.assertEqual(r.returncode, 2)
        self.assertIn("coach.json", r.stderr)


if __name__ == "__main__":
    unittest.main()
