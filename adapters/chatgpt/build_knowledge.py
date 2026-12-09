#!/usr/bin/env python3
"""Bundle the endurance-coach skill into a few knowledge files for a ChatGPT Project.

ChatGPT Projects on personal plans can't load a skill, but they read uploaded files.
A Project holds Free 5 / Go and Plus 25 / Pro 40 files
(https://help.openai.com/en/articles/10169521-projects-in-chatgpt, checked 2026-12-08),
so the skill's ~60 files are concatenated into bundles:

    knowledge/        <= 20 files  (Go, Plus, Pro; leaves room for an attached Ledger)
    knowledge-free/   <= 4 files   (Free; leaves one slot for an attached Ledger)

00-SKILL.md is always first and always holds SKILL.md plus a map of where every other
file landed; project-instructions.md tells the model to read it first.

Normally run by scripts/package.py. Standalone:
    python3 -I adapters/chatgpt/build_knowledge.py --skill skills/endurance-coach --out dist/chatgpt-project-kit
Standard library only.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

TIERS = (("knowledge", 20, "Go / Plus / Pro"), ("knowledge-free", 4, "Free"))
SKILL_BUNDLE = "00-SKILL.md"
FENCE_LANG = {".py": "python", ".json": "json", ".yaml": "yaml", ".yml": "yaml", ".sh": "bash", ".html": "html", ".csv": "csv", ".svg": "xml"}
MAX_BUNDLE_BYTES = 4 * 1024 * 1024  # far under ChatGPT's 512 MB / 2M-token per-file caps


def _group_label(rel: Path) -> str:
    parts = rel.parts
    if parts[0] == "references":
        return "references" if len(parts) == 2 else f"references-{parts[1]}"
    if parts[0] in ("schemas", "templates"):
        return "formats"
    return parts[0] if len(parts) > 1 else "misc"


def make_groups(files: list[Path]) -> list[tuple[list[str], list[Path]]]:
    """Ordered groups of (labels, files), SKILL.md excluded. Top-level references come
    one file per group (they are the most read); sub-folders and the rest group by folder."""
    groups: dict[str, list[Path]] = {}
    rank: dict[str, tuple[int, str]] = {}
    for rel in files:
        if rel == Path("SKILL.md"):
            continue
        label = _group_label(rel)
        if label == "references":  # top-level reference: its own group, read most
            label, kind = f"references-{rel.stem}", 0
        elif label.startswith("references-"):
            kind = 1
        else:
            kind = {"formats": 2, "scripts": 3}.get(label, 4)
        groups.setdefault(label, []).append(rel)
        rank[label] = (kind, label)
    return [([lbl], groups[lbl]) for lbl in sorted(groups, key=lambda l: rank[l])]


def fit(groups: list[tuple[list[str], list[Path]]], slots: int, sizes: dict[Path, int]) -> list[tuple[list[str], list[Path]]]:
    """Merge adjacent groups (smallest combined size first) until len(groups) <= slots."""
    groups = [(list(l), list(f)) for l, f in groups]
    while len(groups) > max(slots, 1):
        best, best_size = 0, None
        for i in range(len(groups) - 1):
            s = sum(sizes[p] for p in groups[i][1] + groups[i + 1][1])
            if best_size is None or s < best_size:
                best, best_size = i, s
        a, b = groups[best], groups[best + 1]
        groups[best: best + 2] = [(a[0] + b[0], a[1] + b[1])]
    return groups


def _slug(labels: list[str]) -> str:
    if len(labels) == 1:
        s = labels[0]
    else:
        s = f"{labels[0]}-to-{labels[-1]}"
    s = re.sub(r"[^a-z0-9-]+", "-", s.lower()).strip("-")
    return s[:60] or "bundle"


def _render_file(skill_dir: Path, rel: Path) -> str:
    text = (skill_dir / rel).read_text(encoding="utf-8")
    head = f"\n\n=== FILE: {rel.as_posix()} ===\n\n"
    if rel.suffix == ".md":
        return head + text.rstrip() + "\n"
    longest = max((len(m) for m in re.findall(r"`+", text)), default=0)
    fence = "`" * max(3, longest + 1)
    return head + f"{fence}{FENCE_LANG.get(rel.suffix, '')}\n{text.rstrip()}\n{fence}\n"


def write_tier(skill_dir: Path, files: list[Path], out: Path, max_files: int, label: str) -> tuple[list[str], list[str]]:
    """Write one tier. Returns (bundle names in upload order, problems)."""
    problems: list[str] = []
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    sizes = {rel: (skill_dir / rel).stat().st_size for rel in files}
    groups = fit(make_groups(files), max_files - 1, sizes)
    names = [SKILL_BUNDLE] + [f"{i:02d}-{_slug(lbls)}.md" for i, (lbls, _) in enumerate(groups, start=1)]
    where: dict[str, str] = {"SKILL.md": SKILL_BUNDLE}
    for name, (_, members) in zip(names[1:], groups):
        for rel in members:
            where[rel.as_posix()] = name

    file_map = "\n".join(f"- {path} -> {name}" for path, name in where.items())
    first = (
        "# Endurance coach: skill entry point (read this file first)\n\n"
        f"Knowledge bundle for ChatGPT Projects ({label} plan). The skill's files were "
        "concatenated into the bundles below; each original file starts at a line "
        "`=== FILE: <path> ===`. When SKILL.md or a reference names a path such as "
        "`references/rituals.md`, open the bundle this map gives and find that line. "
        "Scripts are included as text: run them with data analysis when it is available "
        "(save the file first), otherwise follow the prose rules they implement.\n\n"
        f"## File map\n\n{file_map}\n"
        + _render_file(skill_dir, Path("SKILL.md"))
    )
    (out / SKILL_BUNDLE).write_text(first, encoding="utf-8")
    for name, (_, members) in zip(names[1:], groups):
        listing = "\n".join(f"- {rel.as_posix()}" for rel in members)
        body = (
            f"# Endurance coach knowledge bundle: {name}\n\n"
            f"Read `{SKILL_BUNDLE}` first. This bundle holds:\n\n{listing}\n"
            + "".join(_render_file(skill_dir, rel) for rel in members)
        )
        (out / name).write_text(body, encoding="utf-8")
    for name in names:
        size = (out / name).stat().st_size
        if size > MAX_BUNDLE_BYTES:
            problems.append(f"{out.name}/{name} is {size} bytes; split it (cap {MAX_BUNDLE_BYTES})")
    if len(names) > max_files:
        problems.append(f"{out.name}: {len(names)} files; max {max_files}")
    return names, problems


def build_kit(skill_dir: Path, files: list[Path], kit: Path) -> list[str]:
    """Write every tier into kit/ plus knowledge-files.txt. Returns problems (empty = ok)."""
    problems: list[str] = []
    if Path("SKILL.md") not in files:
        return ["SKILL.md is not in the file list"]
    lines = [
        "ChatGPT Project kit: upload order",
        "",
        "1. Paste project-instructions.md into the Project's Instructions field.",
        "2. Upload the files of ONE folder below into the Project's files (10 per batch).",
        "",
    ]
    for folder, max_files, label in TIERS:
        names, probs = write_tier(skill_dir, files, kit / folder, max_files, label)
        problems += probs
        lines.append(f"{folder}/  ({label}: {len(names)} files)")
        lines += [f"  {n}" for n in names]
        lines.append("")
    (kit / "knowledge-files.txt").write_text("\n".join(lines), encoding="utf-8")
    return problems


def _shipped_files(skill_dir: Path) -> list[Path]:
    junk_dirs = {"__pycache__", ".git"}
    out = []
    for p in sorted(skill_dir.rglob("*")):
        rel = p.relative_to(skill_dir)
        if p.is_file() and not any(x in junk_dirs for x in rel.parts) and rel.suffix not in (".pyc", ".pyo") and rel.name != ".DS_Store":
            out.append(rel)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--skill", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    skill_dir = args.skill.resolve()
    if not (skill_dir / "SKILL.md").is_file():
        print(f"ERROR: {skill_dir}/SKILL.md not found", file=sys.stderr)
        return 1
    args.out.mkdir(parents=True, exist_ok=True)
    problems = build_kit(skill_dir, _shipped_files(skill_dir), args.out.resolve())
    for p in problems:
        print(f"ERROR: {p}", file=sys.stderr)
    if not problems:
        print(f"built knowledge bundles in {args.out}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
