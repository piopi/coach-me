"""The workout library (references/workouts/) is well formed: every entry has its fields, every
steps example validates as week.json steps, ids are unique, and every id named elsewhere exists."""
import copy
import json
import re
import unittest

from helpers import EXAMPLE_WEEK, SKILL

from coachlib import week_model as wm

REFS = SKILL / "references"
LIBRARY = REFS / "workouts"
ENTRY_FILES = ("run.md", "multisport.md")
ENTRY_RE = re.compile(r"^### `([^`]+)` (.+)$", re.M)
ID_RE = re.compile(r"^(run|bike|swim|tri|trail)-[a-z0-9]+(-[a-z0-9]+)*$")
ID_MENTION_RE = re.compile(r"`((?:run|bike|swim|tri|trail)-[a-z0-9-]+)`")
JSON_RE = re.compile(r"```json\n(.*?)\n```", re.S)
FIELDS = ("Purpose", "For", "Structure", "Progression", "Fallbacks", "Source")


def entries():
    """(file name, id, body) for every library entry."""
    out = []
    for name in ENTRY_FILES:
        text = (LIBRARY / name).read_text(encoding="utf-8")
        heads = list(ENTRY_RE.finditer(text))
        for i, m in enumerate(heads):
            end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
            body = text[m.end():end]
            body = re.split(r"^## ", body, maxsplit=1, flags=re.M)[0]  # stop at the next section
            out.append((name, m.group(1), body))
    return out


def field(body, name):
    m = re.search(rf"^- \*\*{name}:\*\* (.+)$", body, re.M)
    return m.group(1) if m else None


def check_steps(steps):
    """Validate steps with the skill's own week check: drop them into the example week."""
    week = json.loads(EXAMPLE_WEEK.read_text())
    week = copy.deepcopy(week)
    week["days"][0]["sessions"] = [{"id": "library-check", "sport": "run", "title": "Library check",
                                    "purpose": "validate a library example", "intensity": "easy", "steps": steps}]
    errors, _warnings = wm.check(week)
    return errors


class WorkoutLibraryTest(unittest.TestCase):
    def setUp(self):
        self.entries = entries()

    def test_library_is_deep(self):
        self.assertGreaterEqual(len(self.entries), 35)

    def test_ids_unique_and_well_formed(self):
        ids = [e[1] for e in self.entries]
        self.assertEqual(len(ids), len(set(ids)), [i for i in ids if ids.count(i) > 1])
        for name, sid, _ in self.entries:
            self.assertRegex(sid, ID_RE, f"{name}: id {sid!r}")
            prefix = sid.split("-")[0]
            self.assertEqual(name == "run.md", prefix == "run", f"{sid} is in {name}")

    def test_every_entry_has_its_fields(self):
        for name, sid, body in self.entries:
            for f in FIELDS:
                self.assertIsNotNone(field(body, f), f"{name} {sid}: missing **{f}:**")
            prog = field(body, "Progression")
            if not prog.lower().startswith("none"):
                self.assertGreaterEqual(prog.count("→"), 2, f"{sid}: progression ladder needs 3+ steps")
            fb = field(body, "Fallbacks")
            if "planning.md" not in fb:
                for tier in ("A ", "B ", "C ", "D ", "E ", "F "):
                    self.assertIn(tier, fb, f"{sid}: fallback tier {tier.strip()} missing")
                self.assertIn("F skip", fb, f"{sid}: tier F is skip")

    def test_steps_examples_validate(self):
        for name, sid, body in self.entries:
            blocks = JSON_RE.findall(body)
            self.assertEqual(len(blocks), 1, f"{name} {sid}: needs exactly one json steps block")
            data = json.loads(blocks[0])
            parts = data.values() if isinstance(data, dict) else [data]
            for steps in parts:
                self.assertIsInstance(steps, list, sid)
                self.assertTrue(steps, sid)
                self.assertEqual(check_steps(steps), [], f"{name} {sid}")

    def test_no_absolute_paces_in_examples(self):
        for _, sid, body in self.entries:
            for block in JSON_RE.findall(body):
                self.assertNotRegex(block, r'"unit": "(s/km|s/mi|s/100m|s/100yd|bpm|w)"', f"{sid}: targets stay zone/RPE/%FTP")

    def test_referenced_ids_exist(self):
        ids = {e[1] for e in self.entries}
        for path in sorted(REFS.rglob("*.md")):
            for sid in ID_MENTION_RE.findall(path.read_text(encoding="utf-8")):
                self.assertIn(sid, ids, f"{path.relative_to(SKILL)} names {sid}, which is not in the library")

    def test_sport_and_method_files_point_into_the_library(self):
        for rel in ("sports/road-running.md", "sports/cycling.md", "sports/swimming.md", "sports/triathlon.md",
                    "sports/trail-ultra.md", "planning.md"):
            text = (REFS / rel).read_text(encoding="utf-8")
            self.assertTrue("workouts/" in text, f"{rel} should point to the workout library")


if __name__ == "__main__":
    unittest.main()
