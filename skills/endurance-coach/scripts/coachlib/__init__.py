"""Shared helpers for the endurance-coach scripts (stdlib only).

Entry-point scripts add their own directory to sys.path (they run with `python3 -I`,
which drops it) and import from here.
"""
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent.parent
SCHEMAS = SKILL_DIR / "schemas"
TEMPLATES = SKILL_DIR / "templates"
