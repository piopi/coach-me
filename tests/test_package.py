"""Tests for scripts/package.py and adapters/chatgpt/build_knowledge.py.

Run from the repo root:  python3 -m unittest tests/test_package.py -v
Every test builds a throwaway fixture skill in a temp dir; the real skill is only
checked by test_real_skill_if_present (skipped until skills/endurance-coach/SKILL.md exists).
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import re
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pkg = _load("package", REPO / "scripts" / "package.py")
kb = _load("build_knowledge", REPO / "adapters" / "chatgpt" / "build_knowledge.py")

GOOD_FM = """---
name: endurance-coach
description: Personal endurance coach for running, trail, triathlon, cycling and swimming. Use for training plans, workouts and races.
license: MIT
compatibility: Python 3.10+ for scripts; works without them.
metadata:
  version: "0.1.0"
  author: test
---
"""


def make_skill(root: Path, frontmatter: str = GOOD_FM, body: str = "# Coach\n\nBody.\n") -> Path:
    skill = root / "endurance-coach"
    (skill / "references" / "methods").mkdir(parents=True)
    (skill / "scripts" / "coachlib").mkdir(parents=True)
    (skill / "schemas").mkdir()
    (skill / "SKILL.md").write_text(frontmatter + body, encoding="utf-8")
    (skill / "references" / "rituals.md").write_text("# Rituals\n\nText with ``` fence.\n", encoding="utf-8")
    (skill / "references" / "character.md").write_text("# Character\n", encoding="utf-8")
    (skill / "references" / "methods" / "index.md").write_text("# Methods\n", encoding="utf-8")
    (skill / "references" / "methods" / "daniels.md").write_text("# Daniels\n", encoding="utf-8")
    (skill / "schemas" / "week.schema.json").write_text('{"type": "object"}\n', encoding="utf-8")
    (skill / "scripts" / "coachlib" / "__init__.py").write_text("from .zones import hrr\n", encoding="utf-8")
    (skill / "scripts" / "coachlib" / "zones.py").write_text("import math\n\ndef hrr(a, b):\n    return math.floor(a - b)\n", encoding="utf-8")
    (skill / "scripts" / "week_page.py").write_text(
        "import json, sys\nfrom pathlib import Path\nfrom coachlib import hrr\nimport coachlib.zones\nprint(json.dumps({}))\n",
        encoding="utf-8",
    )
    return skill


def run_main(*args: str) -> tuple[int, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = pkg.main(list(args))
    return code, out.getvalue() + err.getvalue()


class ValidateTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def errors(self, skill: Path) -> list[str]:
        rep, _ = pkg.validate(skill)
        return rep.errors

    def assertError(self, skill: Path, pattern: str) -> None:
        errs = self.errors(skill)
        self.assertTrue(any(re.search(pattern, e) for e in errs), f"no error matching {pattern!r} in {errs}")

    def test_valid_fixture_passes(self) -> None:
        skill = make_skill(self.root)
        self.assertEqual(self.errors(skill), [])
        code, out = run_main("--check", "--skill", str(skill))
        self.assertEqual(code, 0, out)
        self.assertIn("OK: endurance-coach is portable", out)

    def test_extra_frontmatter_key(self) -> None:
        skill = make_skill(self.root, GOOD_FM.replace("license: MIT\n", "license: MIT\nallowed-tools: Bash\nwhen_to_use: x\n"))
        self.assertError(skill, r"key 'allowed-tools' is not portable")
        self.assertError(skill, r"key 'when_to_use' is not portable")
        code, out = run_main("--check", "--skill", str(skill))
        self.assertEqual(code, 1)
        self.assertIn("FAIL", out)

    def test_description_too_long(self) -> None:
        fm = re.sub(r"description: .*", "description: " + "x" * 201, GOOD_FM)
        self.assertError(make_skill(self.root, fm), r"description is 201 chars; max 200")

    def test_description_200_ok(self) -> None:
        fm = re.sub(r"description: .*", "description: " + "x" * 200, GOOD_FM)
        self.assertEqual(self.errors(make_skill(self.root, fm)), [])

    def test_folded_description_is_measured(self) -> None:
        long = "\n".join(["  " + "word " * 10] * 5)  # ~250 chars folded
        fm = re.sub(r"description: .*", "description: >\n" + long, GOOD_FM)
        self.assertError(make_skill(self.root, fm), r"description is \d+ chars; max 200")

    def test_quoted_description_with_colon(self) -> None:
        fm = re.sub(r"description: .*", 'description: "Coach: plans, runs, races."', GOOD_FM)
        self.assertEqual(self.errors(make_skill(self.root, fm)), [])

    def test_missing_description(self) -> None:
        fm = re.sub(r"description: .*\n", "", GOOD_FM)
        self.assertError(make_skill(self.root, fm), r"'description' is required")

    def test_name_must_match_folder(self) -> None:
        fm = GOOD_FM.replace("name: endurance-coach", "name: run-coach")
        self.assertError(make_skill(self.root, fm), r"name 'run-coach' must equal the folder name 'endurance-coach'")

    def test_name_with_claude(self) -> None:
        skill = make_skill(self.root, GOOD_FM.replace("name: endurance-coach", "name: claude-coach"))
        self.assertError(skill, r"must not contain 'claude'")

    def test_no_frontmatter(self) -> None:
        self.assertError(make_skill(self.root, frontmatter=""), r"no YAML frontmatter")

    def test_empty_body(self) -> None:
        self.assertError(make_skill(self.root, body="\n"), r"body is empty")

    def test_missing_skill_md(self) -> None:
        skill = make_skill(self.root)
        (skill / "SKILL.md").unlink()
        self.assertError(skill, r"SKILL.md: missing")

    def test_too_many_lines(self) -> None:
        self.assertError(make_skill(self.root, body="line\n" * 495), r"\d+ lines; must be < 500")

    def test_too_many_bytes(self) -> None:
        self.assertError(make_skill(self.root, body=("x" * 99 + "\n") * 240), r"bytes; must be < 24000")

    def test_too_many_files(self) -> None:
        skill = make_skill(self.root)
        for i in range(95):
            (skill / "references" / f"extra{i:03d}.md").write_text("x\n", encoding="utf-8")
        self.assertError(skill, r"skill folder: 10\d files; max 100")

    def test_forbidden_types(self) -> None:
        skill = make_skill(self.root)
        (skill / "scripts" / "app.ts").write_text("let a = 1\n", encoding="utf-8")
        (skill / "templates").mkdir()
        (skill / "templates" / "bundle.zip").write_bytes(b"PK")
        (skill / "templates" / "photo.jpg").write_bytes(b"\xff\xd8")
        self.assertError(skill, r"scripts/app.ts: \.ts not allowed")
        self.assertError(skill, r"bundle.zip: \.zip not allowed: nested archives")
        self.assertError(skill, r"photo.jpg: \.jpg not allowed")

    def test_third_party_import(self) -> None:
        skill = make_skill(self.root)
        (skill / "scripts" / "pull.py").write_text("import os\n\nimport requests\nfrom numpy.linalg import norm\n", encoding="utf-8")
        self.assertError(skill, r"scripts/pull.py:3: imports 'requests'")
        self.assertError(skill, r"scripts/pull.py:4: imports 'numpy.linalg'")

    def test_network_import_is_warning_only(self) -> None:
        skill = make_skill(self.root)
        (skill / "scripts" / "sync.py").write_text("import urllib.request\n", encoding="utf-8")
        rep, _ = pkg.validate(skill)
        self.assertEqual(rep.errors, [])
        self.assertTrue(any("network modules" in w for w in rep.warnings))

    def test_syntax_error(self) -> None:
        skill = make_skill(self.root)
        (skill / "scripts" / "bad.py").write_text("def (:\n", encoding="utf-8")
        self.assertError(skill, r"scripts/bad.py: cannot parse")

    def test_pycache_skipped_not_shipped(self) -> None:
        skill = make_skill(self.root)
        cache = skill / "scripts" / "__pycache__"
        cache.mkdir()
        (cache / "week_page.cpython-313.pyc").write_bytes(b"\x00")
        (skill / ".DS_Store").write_bytes(b"\x00")
        rep, files = pkg.validate(skill)
        self.assertEqual(rep.errors, [])
        self.assertFalse(any("__pycache__" in str(f) or f.name == ".DS_Store" for f in files))

    def test_nested_skill_md(self) -> None:
        skill = make_skill(self.root)
        (skill / "references" / "SKILL.md").write_text("x\n", encoding="utf-8")
        self.assertError(skill, r"nested SKILL.md")


class BuildTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.skill = make_skill(self.root / "src")
        cache = self.skill / "scripts" / "__pycache__"
        cache.mkdir()
        (cache / "x.cpython-313.pyc").write_bytes(b"\x00")
        self.dist = self.root / "dist"
        self.code, self.out = run_main("--skill", str(self.skill), "--dist", str(self.dist))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_build_succeeds(self) -> None:
        self.assertEqual(self.code, 0, self.out)

    def test_zip_layout(self) -> None:
        with zipfile.ZipFile(self.dist / "endurance-coach-skill.zip") as zf:
            names = zf.namelist()
            self.assertIn("endurance-coach/SKILL.md", names)
            self.assertIn("endurance-coach/scripts/coachlib/__init__.py", names)
            self.assertTrue(all(n.startswith("endurance-coach/") for n in names))
            self.assertFalse(any("__pycache__" in n or n.endswith(".pyc") for n in names))
            self.assertEqual(zf.testzip(), None)

    def test_zip_is_reproducible(self) -> None:
        first = (self.dist / "endurance-coach-skill.zip").read_bytes()
        code, out = run_main("--skill", str(self.skill), "--dist", str(self.dist))
        self.assertEqual(code, 0, out)
        self.assertEqual(first, (self.dist / "endurance-coach-skill.zip").read_bytes())

    def test_chatgpt_kit(self) -> None:
        kit = self.dist / "chatgpt-project-kit"
        self.assertTrue((kit / "project-instructions.md").is_file())
        self.assertTrue((kit / "knowledge-files.txt").is_file())
        n_instr = len((kit / "project-instructions.md").read_text(encoding="utf-8"))
        self.assertLessEqual(n_instr, pkg.MAX_PROJECT_INSTRUCTIONS)
        shipped = [p for p in sorted(self.skill.rglob("*")) if p.is_file() and "__pycache__" not in p.parts]
        for folder, cap in (("knowledge", 20), ("knowledge-free", 4)):
            bundles = sorted((kit / folder).iterdir())
            self.assertLessEqual(len(bundles), cap)
            self.assertEqual(bundles[0].name, "00-SKILL.md")
            text = "".join(b.read_text(encoding="utf-8") for b in bundles)
            for p in shipped:
                rel = p.relative_to(self.skill).as_posix()
                self.assertEqual(text.count(f"=== FILE: {rel} ==="), 1, f"{folder}: {rel}")
            self.assertIn("references/rituals.md -> ", bundles[0].read_text(encoding="utf-8"))


class KnowledgeFitTests(unittest.TestCase):
    def test_fit_merges_to_slot_count(self) -> None:
        files = [Path(f"references/r{i}.md") for i in range(30)]
        sizes = {f: i + 1 for i, f in enumerate(files)}
        groups = kb.fit(kb.make_groups(files), 3, sizes)
        self.assertEqual(len(groups), 3)
        self.assertEqual(sorted(p for _, fs in groups for p in fs), sorted(files))

    def test_order_top_refs_then_subfolders_then_scripts(self) -> None:
        files = [Path("scripts/a.py"), Path("references/methods/x.md"), Path("references/rituals.md"), Path("schemas/s.json")]
        labels = [g[0][0] for g in kb.make_groups(files)]
        self.assertEqual(labels, ["references-rituals", "references-methods", "formats", "scripts"])


CLI_SCRIPT = """import argparse
ap = argparse.ArgumentParser()
ap.add_argument("cmd", choices=["export", "import"])
ap.add_argument("--out")
ap.parse_args()
"""


class LinkCheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.skill = make_skill(Path(self._tmp.name))
        (self.skill / "scripts" / "ledger.py").write_text(CLI_SCRIPT, encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def errors_for(self, text: str, where: str = "references/rituals.md") -> list[str]:
        (self.skill / where).write_text(text, encoding="utf-8")
        rep, _ = pkg.validate(self.skill)
        return rep.errors

    def test_good_links_and_commands_pass(self) -> None:
        text = (
            "See [character](character.md), `methods/index.md`, `../SKILL.md`, `references/character.md`,\n"
            "`<skill>/schemas/week.schema.json`, `week_page.py` and `coachlib/zones.py`.\n"
            "Run `python3 -I <skill>/scripts/ledger.py export --out FILE` or `ledger.py export|import`.\n"
            "Workspace files are not skill files: `coach.json`, `data/athlete/profile.md`, `YYYY-Www.json`, `<week.json>`.\n"
            "```\npython3 -I scripts/ledger.py import --out x.json\n```\n"
        )
        self.assertEqual(self.errors_for(text), [])

    def test_broken_markdown_link(self) -> None:
        errs = self.errors_for("See [x](missing.md).\n")
        self.assertTrue(any("broken link 'missing.md'" in e for e in errs), errs)

    def test_link_relative_to_wrong_folder(self) -> None:
        errs = self.errors_for("See [x](daniels.md).\n")
        self.assertTrue(any("broken link" in e for e in errs), errs)

    def test_missing_reference_path(self) -> None:
        errs = self.errors_for("Read `science/nope.md`.\n")
        self.assertTrue(any("'science/nope.md'" in e for e in errs), errs)

    def test_missing_script(self) -> None:
        errs = self.errors_for("Run `python3 -I <skill>/scripts/nope.py`.\n")
        self.assertTrue(any("nope.py" in e for e in errs), errs)

    def test_unknown_flag(self) -> None:
        errs = self.errors_for("Run `ledger.py export --bogus`.\n")
        self.assertTrue(any("has no --bogus" in e for e in errs), errs)

    def test_unknown_flag_in_fenced_block(self) -> None:
        errs = self.errors_for("```\npython3 -I scripts/ledger.py export --bogus\n```\n")
        self.assertTrue(any("has no --bogus" in e for e in errs), errs)

    def test_unknown_subcommand(self) -> None:
        errs = self.errors_for("Run `ledger.py export|merge`.\n")
        self.assertTrue(any("no subcommand 'merge'" in e for e in errs), errs)

    def test_skill_md_is_checked(self) -> None:
        body = "# Coach\n\nRead [x](references/nope.md).\n"
        (self.skill / "SKILL.md").write_text(GOOD_FM + body, encoding="utf-8")
        rep, _ = pkg.validate(self.skill)
        self.assertTrue(any("SKILL.md" in e and "nope.md" in e for e in rep.errors), rep.errors)


class RealRepoTests(unittest.TestCase):
    def test_project_instructions_fit(self) -> None:
        path = REPO / "adapters" / "chatgpt" / "project-instructions.md"
        n = len(path.read_text(encoding="utf-8"))
        self.assertLessEqual(n, pkg.MAX_PROJECT_INSTRUCTIONS, f"{n} chars")

    def test_real_skill_if_present(self) -> None:
        skill = REPO / "skills" / "endurance-coach"
        if not (skill / "SKILL.md").is_file():
            self.skipTest("skills/endurance-coach/SKILL.md not written yet")
        rep, _ = pkg.validate(skill)
        self.assertEqual(rep.errors, [], "\n".join(rep.errors))


if __name__ == "__main__":
    unittest.main()
