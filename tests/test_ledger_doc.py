"""storage/ledger.md's Sections and Envelope tables must name exactly the schema's fields, so drift fails CI."""
import json
import re
import tempfile
import unittest
from pathlib import Path

from helpers import SKILL, run

DOC = SKILL / "references" / "storage" / "ledger.md"
SCHEMA = json.loads((SKILL / "schemas" / "athlete-ledger.schema.json").read_text())
TOKEN = re.compile(r"`([^`]+)`|(\{)|(\})|(\()|(\))|(,|;)")


def resolve(node):
    while "$ref" in node:
        node = SCHEMA["$defs"][node["$ref"].split("/")[-1]]
    if node.get("type") == "array" or (isinstance(node.get("type"), list) and "array" in node["type"]):
        return resolve(node.get("items", {}))
    return node


def props(node):
    return resolve(node).get("properties", {})


def table_rows(title):
    body = re.search(rf"^## {title}\n(.*?)(?=^## )", DOC.read_text(), re.M | re.S).group(1)
    rows = [ln for ln in body.splitlines() if ln.startswith("| `")]
    return [[c.strip() for c in ln.strip("|").split("|")] for ln in rows]


def parse_fields(cell):
    """Nested {name: children} from a Fields cell. Text in (parentheses) is values or notes, not fields;
    {braces} after `a` / `b` or `a` and `b` give each of them the same children; a leading {..} is the item itself."""
    root, stack, depth, group = {}, [], 0, []
    cur = root
    for m in TOKEN.finditer(cell):
        name, ob, cb, op, cp, sep = m.groups()
        if op:
            depth += 1
        elif cp:
            depth -= 1
        elif depth:
            continue
        elif sep:
            group = []
        elif ob:
            stack.append((cur, group))
            if group:
                shared = {}
                for n in group:
                    cur[n] = shared
                cur = shared
            group = []
        elif cb:
            cur, group = stack.pop()
            group = []
        elif name:
            n = name.removesuffix("[]")
            cur.setdefault(n, {})
            group.append(n)
    return root


class LedgerDocMatchesSchema(unittest.TestCase):
    longMessage = False
    def check(self, documented, schema_props, where):
        for name, children in documented.items():
            self.assertIn(name, schema_props, f"ledger.md names {where}.{name}, which the schema does not have")
            if children:
                self.check(children, props(schema_props[name]), f"{where}.{name}")
        missing = set(schema_props) - set(documented) - {"_updated_at"}
        self.assertFalse(missing, f"schema fields missing from ledger.md at {where}: {sorted(missing)}")

    def test_sections_table(self):
        documented = set()
        for row in table_rows("Sections"):
            names = [n.removesuffix("[]") for n in re.findall(r"`([^`]+)`", row[0])]
            for section in names:
                documented.add(section)
                self.assertIn(section, SCHEMA["properties"], f"ledger.md section {section} is not in the schema")
                self.check(parse_fields(row[1]), props(SCHEMA["properties"][section]), section)
        envelope = {n for row in table_rows("Envelope") for n in re.findall(r"`([^`]+)`", row[0])}
        for name in envelope:
            self.assertIn(name, SCHEMA["properties"], f"ledger.md envelope field {name} is not in the schema")
        missing = set(SCHEMA["properties"]) - documented - envelope
        self.assertFalse(missing, f"schema sections missing from ledger.md: {sorted(missing)}")


class MinimalLedgerExample(unittest.TestCase):
    """The 'Minimal valid Ledger' block in ledger.md is what a chat model copies: it must validate and import."""

    def test_example_validates_and_imports(self):
        m = re.search(r"^## Minimal valid Ledger\n.*?```json\n(.*?)```", DOC.read_text(), re.M | re.S)
        self.assertIsNotNone(m, "ledger.md has no '## Minimal valid Ledger' json block")
        L = json.loads(m.group(1))
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "athlete-ledger.json"
            f.write_text(m.group(1))
            r = run("ledger.py", "validate", f)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            ws = Path(tmp) / "ws"
            self.assertEqual(run("coach_init.py", ws).returncode, 0)
            r = run("ledger.py", "import", f, "--as-of", "2027-01-20", cwd=ws)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("| 2027-01-20 | 7.5 h |", (ws / "data/readiness-log.md").read_text())
            cfg = json.loads((ws / "coach.json").read_text())["ledger"]
            self.assertEqual((cfg["rev"], cfg["parent_rev"]), (L["rev"], L["parent_rev"]))


    def test_minimal_save_validates(self):
        """'Minimal save': the minimal valid Ledger with the doc's week_current snippet, rev bumped, validates."""
        text = DOC.read_text()
        base = json.loads(re.search(r"^## Minimal valid Ledger\n.*?```json\n(.*?)```", text, re.M | re.S).group(1))
        m = re.search(r"^## Minimal save \(chat without code\)\n.*?```json\n(.*?)```", text, re.M | re.S)
        self.assertIsNotNone(m, "ledger.md has no '## Minimal save' json block")
        snippet = json.loads(m.group(1))
        self.assertEqual(set(snippet), {"week_current"})
        base.update(snippet)
        base["parent_rev"], base["rev"] = base["rev"], base["rev"] + 1
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "athlete-ledger.json"
            f.write_text(json.dumps(base))
            r = run("ledger.py", "validate", f)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            base["week_current"]["week"]["days"].pop()  # a broken week fails: the check is real
            f.write_text(json.dumps(base))
            self.assertNotEqual(run("ledger.py", "validate", f).returncode, 0)


if __name__ == "__main__":
    unittest.main()
