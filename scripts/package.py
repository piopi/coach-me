#!/usr/bin/env python3
"""Validate the endurance-coach skill against portable limits and build upload packages.

Usage (from the repo root):
    python3 -I scripts/package.py            validate, then build dist/
    python3 -I scripts/package.py --check    validate only (no files written)

Outputs:
    dist/endurance-coach-skill.zip   zip root = endurance-coach/ ; upload to claude.ai, ChatGPT
                                     (Business/Enterprise/Edu) and Gemini web
    dist/chatgpt-project-kit/        project-instructions.md + knowledge bundles for ChatGPT
                                     Projects on personal plans

The limits come from docs/wayfinder/research/01-package-format.md (checked 2026-12-08):
claude.ai rejects unknown frontmatter keys, its help center caps the description at 200
chars, Antigravity truncates SKILL.md past 24,000 bytes, the Agent Skills spec wants
< 500 lines, Gemini web takes <= 100 files and drops .ts/.tsx/nested archives/__pycache__,
and Gemini web and the Claude API run scripts offline, so scripts are python3 stdlib only.

Exit status: 0 valid (and built), 1 validation or build error, 2 usage error.
Python 3.10+ (uses sys.stdlib_module_names); standard library only.
"""

from __future__ import annotations

import argparse
import ast
import importlib.util
import re
import shutil
import sys
import zipfile
from pathlib import Path

SKILL_NAME = "endurance-coach"
REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SKILL_DIR = REPO_ROOT / "skills" / SKILL_NAME
DEFAULT_DIST = REPO_ROOT / "dist"
ZIP_NAME = "endurance-coach-skill.zip"
KIT_NAME = "chatgpt-project-kit"

ALLOWED_KEYS = ("name", "description", "license", "compatibility", "metadata")
REQUIRED_KEYS = ("name", "description")
MAX_DESCRIPTION = 200
MAX_COMPATIBILITY = 500
MAX_NAME = 64
MAX_SKILL_LINES = 500  # SKILL.md must have fewer lines than this
MAX_SKILL_BYTES = 24_000  # and fewer bytes than this
MAX_FILES = 100
MAX_TOTAL_BYTES = 30 * 1024 * 1024  # Claude API upload cap (uncompressed)
MAX_PROJECT_INSTRUCTIONS = 8_000  # ChatGPT Project instructions (see adapters/chatgpt/README.md)

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
# Never shipped: build junk. Stripped at build time, reported as a note.
JUNK_DIRS = {"__pycache__", ".git", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
JUNK_FILES = {".DS_Store", "Thumbs.db"}
JUNK_SUFFIXES = {".pyc", ".pyo"}
# Gemini web drops these on import, so a skill that needs them breaks there.
FORBIDDEN_SUFFIXES = {
    ".ts": "TypeScript is dropped by Gemini web",
    ".tsx": "TypeScript is dropped by Gemini web",
    ".jsx": "JSX is dropped by Gemini web",
    ".php": "PHP is dropped by Gemini web",
    ".sql": "SQL is dropped by Gemini web",
    ".zip": "nested archives are dropped by Gemini web",
    ".tar": "nested archives are dropped by Gemini web",
    ".gz": "nested archives are dropped by Gemini web",
    ".tgz": "nested archives are dropped by Gemini web",
    ".bz2": "nested archives are dropped by Gemini web",
    ".xz": "nested archives are dropped by Gemini web",
    ".7z": "nested archives are dropped by Gemini web",
    ".rar": "nested archives are dropped by Gemini web",
    ".jar": "nested archives are dropped by Gemini web",
    ".jpg": "raw images are dropped by Gemini web; keep photos out of the skill",
    ".jpeg": "raw images are dropped by Gemini web; keep photos out of the skill",
    ".png": "raw images are dropped by Gemini web; keep photos out of the skill",
    ".gif": "raw images are dropped by Gemini web; keep photos out of the skill",
    ".webp": "raw images are dropped by Gemini web; keep photos out of the skill",
    ".heic": "raw images are dropped by Gemini web; keep photos out of the skill",
}
PORTABLE_SUFFIXES = {".md", ".py", ".json", ".yaml", ".yml", ".sh", ".html", ".txt", ".csv", ".svg"}
NETWORK_MODULES = {"urllib", "http", "socket", "ssl", "ftplib", "smtplib", "imaplib", "poplib", "xmlrpc"}


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.notes: list[str] = []

    def error(self, where: str, msg: str) -> None:
        self.errors.append(f"ERROR: {where}: {msg}")

    def warn(self, where: str, msg: str) -> None:
        self.warnings.append(f"WARN: {where}: {msg}")

    def note(self, msg: str) -> None:
        self.notes.append(f"note: {msg}")

    @property
    def ok(self) -> bool:
        return not self.errors

    def print(self, quiet: bool = False) -> None:
        lines = self.errors + self.warnings + ([] if quiet else self.notes)
        for line in lines:
            print(line, file=sys.stderr if line.startswith(("ERROR", "WARN")) else sys.stdout)


# ---------------------------------------------------------------- frontmatter

def split_frontmatter(text: str) -> tuple[str | None, str]:
    """Return (frontmatter, body). Frontmatter is None when the file has none."""
    if text.startswith("﻿"):
        text = text[1:]
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return None, text
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return "".join(lines[1:i]), "".join(lines[i + 1:])
    return None, text


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        inner = value[1:-1]
        if value[0] == "'":
            return inner.replace("''", "'")
        return inner.replace('\\"', '"').replace("\\\\", "\\")
    # strip a trailing comment on plain scalars
    return re.sub(r"\s+#.*$", "", value)


def parse_frontmatter(fm: str) -> tuple[dict[str, object], list[str]]:
    """Minimal YAML reader for SKILL.md frontmatter (top-level keys, scalars,
    block scalars | and >, and one nested mapping level). Returns (data, problems)."""
    data: dict[str, object] = {}
    problems: list[str] = []
    lines = fm.splitlines()
    i = 0
    key_re = re.compile(r"^([A-Za-z0-9_-]+)\s*:(.*)$")
    while i < len(lines):
        raw = lines[i]
        if not raw.strip() or raw.lstrip().startswith("#"):
            i += 1
            continue
        if raw[0] in " \t":
            problems.append(f"line {i + 2}: unexpected indentation: {raw.strip()[:40]!r}")
            i += 1
            continue
        m = key_re.match(raw)
        if not m:
            problems.append(f"line {i + 2}: not a 'key: value' line: {raw.strip()[:40]!r}")
            i += 1
            continue
        key, rest = m.group(1), m.group(2).strip()
        if key in data:
            problems.append(f"line {i + 2}: duplicate key {key!r}")
        i += 1
        block: list[str] = []
        while i < len(lines) and (not lines[i].strip() or lines[i][0] in " \t"):
            block.append(lines[i])
            i += 1
        while block and not block[-1].strip():
            block.pop()
        if rest[:1] in ("|", ">"):
            stripped = [b.strip() for b in block]
            if rest[0] == "|":
                data[key] = "\n".join(stripped)
            else:
                paras = " ".join(s if s else "\n" for s in stripped)
                data[key] = re.sub(r" ?\n ?", "\n", paras).strip()
        elif rest:
            value = rest
            if block:  # plain multi-line scalar
                value = " ".join([rest] + [b.strip() for b in block if b.strip()])
            data[key] = _unquote(value)
        elif block:
            mapping: dict[str, str] = {}
            for b in block:
                if not b.strip() or b.strip().startswith("#"):
                    continue
                mm = re.match(r"^\s+([A-Za-z0-9_.-]+)\s*:(.*)$", b)
                if mm:
                    mapping[mm.group(1)] = _unquote(mm.group(2))
                elif b.strip().startswith("- "):
                    problems.append(f"key {key!r}: lists are not portable here")
                else:
                    problems.append(f"key {key!r}: cannot read {b.strip()[:40]!r}")
            data[key] = mapping
        else:
            data[key] = ""
    return data, problems


def check_skill_md(skill_dir: Path, rep: Report) -> None:
    path = skill_dir / "SKILL.md"
    where = "SKILL.md"
    if not path.is_file():
        rep.error(where, f"missing (expected {path})")
        return
    raw = path.read_bytes()
    size = len(raw)
    if size >= MAX_SKILL_BYTES:
        rep.error(where, f"{size} bytes; must be < {MAX_SKILL_BYTES} (Antigravity truncates beyond 24,000 bytes). Move detail into references/")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        rep.error(where, f"not UTF-8: {exc}")
        return
    n_lines = len(text.splitlines())
    if n_lines >= MAX_SKILL_LINES:
        rep.error(where, f"{n_lines} lines; must be < {MAX_SKILL_LINES} (Agent Skills spec)")
    fm, body = split_frontmatter(text)
    if fm is None:
        rep.error(where, "no YAML frontmatter: the file must start with '---', the keys, then '---'")
        return
    if not body.strip():
        rep.error(where, "body is empty after the frontmatter (Gemini web rejects it)")
    data, problems = parse_frontmatter(fm)
    for p in problems:
        rep.error(where, f"frontmatter {p}")
    extra = [k for k in data if k not in ALLOWED_KEYS]
    for k in extra:
        rep.error(where, f"frontmatter key {k!r} is not portable; allowed keys: {', '.join(ALLOWED_KEYS)} (claude.ai rejects any other key on upload)")
    for k in REQUIRED_KEYS:
        if k not in data or not str(data[k]).strip():
            rep.error(where, f"frontmatter key {k!r} is required and must be non-empty")
    name = data.get("name")
    if isinstance(name, str) and name:
        if name != skill_dir.name:
            rep.error(where, f"name {name!r} must equal the folder name {skill_dir.name!r}")
        if len(name) > MAX_NAME:
            rep.error(where, f"name is {len(name)} chars; max {MAX_NAME}")
        if not NAME_RE.match(name):
            rep.error(where, f"name {name!r} must be lowercase a-z, 0-9 and single hyphens, no leading or trailing hyphen")
        if "claude" in name or "anthropic" in name:
            rep.error(where, "name must not contain 'claude' or 'anthropic' (claude.ai rule)")
    elif name is not None and not isinstance(name, str):
        rep.error(where, "name must be a string")
    desc = data.get("description")
    if isinstance(desc, str):
        if len(desc) > MAX_DESCRIPTION:
            rep.error(where, f"description is {len(desc)} chars; max {MAX_DESCRIPTION} (claude.ai help-center limit). Over by {len(desc) - MAX_DESCRIPTION}")
        if re.search(r"<[A-Za-z/][^>]*>", desc):
            rep.error(where, "description must not contain XML/HTML tags (claude.ai rule)")
    elif desc is not None:
        rep.error(where, "description must be a single string, not a mapping")
    comp = data.get("compatibility")
    if comp is not None:
        if not isinstance(comp, str):
            rep.error(where, "compatibility must be a string")
        elif len(comp) > MAX_COMPATIBILITY:
            rep.error(where, f"compatibility is {len(comp)} chars; max {MAX_COMPATIBILITY}")
    meta = data.get("metadata")
    if meta is not None and not isinstance(meta, dict):
        rep.error(where, "metadata must be a mapping of string keys to string values")
    lic = data.get("license")
    if lic is not None and not isinstance(lic, str):
        rep.error(where, "license must be a string")


# ---------------------------------------------------------------- file set

def is_junk(rel: Path) -> bool:
    return (
        any(part in JUNK_DIRS for part in rel.parts)
        or rel.name in JUNK_FILES
        or rel.suffix.lower() in JUNK_SUFFIXES
    )


def collect_files(skill_dir: Path, rep: Report) -> list[Path]:
    """Files that ship, as paths relative to skill_dir, sorted. Junk is skipped with a note."""
    shipped: list[Path] = []
    junk: list[str] = []
    for path in sorted(skill_dir.rglob("*")):
        rel = path.relative_to(skill_dir)
        if is_junk(rel):
            if path.is_file() or path.is_dir():
                junk.append(str(rel))
            continue
        if path.is_symlink() and not path.exists():
            rep.error(str(rel), "broken symlink")
            continue
        if path.is_file():
            shipped.append(rel)
    if junk:
        rep.note(f"skipped {len(junk)} build-junk path(s) (__pycache__, .pyc, .DS_Store...), never shipped")
    return shipped


def check_files(skill_dir: Path, files: list[Path], rep: Report) -> None:
    if len(files) > MAX_FILES:
        rep.error("skill folder", f"{len(files)} files; max {MAX_FILES} (Gemini web limit). Merge small references or drop assets")
    total = 0
    for rel in files:
        total += (skill_dir / rel).stat().st_size
        suffix = rel.suffix.lower()
        if is_junk(rel):
            rep.error(str(rel), "__pycache__/compiled Python must not ship")
        if suffix in FORBIDDEN_SUFFIXES:
            rep.error(str(rel), f"{suffix} not allowed: {FORBIDDEN_SUFFIXES[suffix]}")
        elif suffix not in PORTABLE_SUFFIXES and rel.name != "LICENSE":
            rep.warn(str(rel), f"unusual file type {suffix or '(none)'}; portable types are {' '.join(sorted(PORTABLE_SUFFIXES))}")
        if rel.name == "SKILL.md" and rel != Path("SKILL.md"):
            rep.error(str(rel), "a nested SKILL.md makes the upload ambiguous (exactly one SKILL.md per skill)")
    if total > MAX_TOTAL_BYTES:
        rep.error("skill folder", f"{total} bytes uncompressed; max {MAX_TOTAL_BYTES}")


# ---------------------------------------------------------------- imports

def _local_module_names(skill_dir: Path, py_file: Path) -> set[str]:
    """Names importable from the script's own folder or from scripts/ (sibling .py
    files and packages), which is how the skill's scripts find coachlib."""
    names: set[str] = set()
    for base in {py_file.parent, skill_dir / "scripts", skill_dir}:
        if not base.is_dir():
            continue
        for child in base.iterdir():
            if child.suffix == ".py":
                names.add(child.stem)
            elif child.is_dir() and not is_junk(Path(child.name)):
                names.add(child.name)  # package or namespace package
    return names


def check_imports(skill_dir: Path, files: list[Path], rep: Report) -> None:
    stdlib = set(sys.stdlib_module_names) | {"__future__"}
    for rel in files:
        if rel.suffix != ".py":
            continue
        path = skill_dir / rel
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(rel))
        except (SyntaxError, UnicodeDecodeError) as exc:
            rep.error(str(rel), f"cannot parse: {exc}")
            continue
        local = _local_module_names(skill_dir, path)
        network: set[str] = set()
        for node in ast.walk(tree):
            mods: list[str] = []
            if isinstance(node, ast.Import):
                mods = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                if node.level:  # relative import: local by definition
                    continue
                mods = [node.module or ""]
            for mod in mods:
                top = mod.split(".")[0]
                if not top:
                    continue
                if top in stdlib:
                    if top in NETWORK_MODULES:
                        network.add(top)
                    continue
                if top in local:
                    continue
                rep.error(f"{rel}:{node.lineno}", f"imports {mod!r}, which is not in the Python standard library; scripts must be stdlib-only")
        if network:
            rep.warn(str(rel), f"uses network modules ({', '.join(sorted(network))}); Gemini web and the Claude API run offline, so it must degrade to a paste/upload path")


# ---------------------------------------------------------------- links and script CLIs

MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
CODE_SPAN_RE = re.compile(r"`([^`\n]+)`")
PATH_TOKEN_RE = re.compile(r"(?<![\w.-])((?:<skill>/|\.\./|\./)?[\w.<>/-]*[\w-]\.(?:md|json|py))(?![\w/])")
SCRIPT_RE = re.compile(r"(?<![\w-])([\w-]+\.py)\b(.*)")
FLAG_RE = re.compile(r"(?<![\w-])(--[a-z][a-z0-9-]*)")
# Files that live in an athlete workspace or a chat store, not in the skill folder.
RUNTIME_NAMES = {"coach.json", "AGENTS.md", "CLAUDE.md", "week.json", "athlete-ledger.json", "README.md"}


def _is_runtime_path(token: str) -> bool:
    base = token.rsplit("/", 1)[-1]
    stem = base.rsplit(".", 1)[0]
    return (
        base in RUNTIME_NAMES
        or base.startswith("athlete-ledger")
        or (stem.isupper() and stem.isalpha())  # FILE.json, EVENT.json: placeholders
        or (token.startswith("<") and not token.startswith("<skill>/"))
        or token.startswith(("data/", "~", "/", "dist/", "tests/"))
        or any(mark in token for mark in ("YYYY", "*", "{", "<id>", "<name>", "<date>"))
    )


def _resolve_doc_path(skill_dir: Path, md_dir: Path, token: str) -> Path | None:
    """Where a path named in a doc points, or None when it exists nowhere it may legally point."""
    if token.startswith("<skill>/"):
        cands = [skill_dir / token[len("<skill>/"):]]
    else:
        cands = [md_dir / token, skill_dir / token]
        if token.endswith(".py"):
            cands.append(skill_dir / "scripts" / token)
    for c in cands:
        if c.exists():
            return c
    return None


def _script_help(script: Path, cache: dict[Path, tuple[str, set[str]] | None]) -> tuple[str, set[str]] | None:
    """(all --help text incl. subcommands, subcommand names) for a skill script, or None if --help fails."""
    if script in cache:
        return cache[script]
    import subprocess

    def run(*args: str) -> str | None:
        try:
            p = subprocess.run([sys.executable, "-I", str(script), *args, "--help"],
                               capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            return None
        return p.stdout if p.returncode == 0 else None

    top = run()
    if top is None:
        cache[script] = None
        return None
    subs: set[str] = set()
    usage = top.split("\n\n")[0]
    m = re.search(r"\{([\w,-]+)\}", usage)
    if m:
        subs = set(m.group(1).split(","))
    text = top
    for sub in sorted(subs):
        text += "\n" + (run(sub) or "")
    cache[script] = (text, subs)
    return cache[script]


def _code_spans(text: str) -> list[tuple[int, str, bool]]:
    """(line number, text, fenced) for every inline code span and every line inside a fenced block."""
    spans: list[tuple[int, str, bool]] = []
    fenced = False
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            spans.append((n, line, True))
        else:
            spans.extend((n, s, False) for s in CODE_SPAN_RE.findall(line))
    return spans


def check_links(skill_dir: Path, files: list[Path], rep: Report, run_scripts: bool = True) -> None:
    """Every relative link, every skill path and every script/flag/subcommand named in a
    markdown file of the skill must exist (scripts: as their --help says)."""
    cache: dict[Path, tuple[str, set[str]] | None] = {}
    for rel in files:
        if rel.suffix != ".md":
            continue
        path = skill_dir / rel
        text = path.read_text(encoding="utf-8")
        md_dir = path.parent
        for n, line in enumerate(text.splitlines(), 1):
            for target in MD_LINK_RE.findall(line):
                if re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith("#"):
                    continue
                tgt = target.split("#", 1)[0]
                if tgt and not (md_dir / tgt).exists():
                    rep.error(f"{rel}:{n}", f"broken link {target!r}")
        for n, span, fenced in _code_spans(text):
            # fenced blocks hold layouts and examples; only their script commands are checked
            for token in ([] if fenced else PATH_TOKEN_RE.findall(span)):
                if _is_runtime_path(token):
                    continue
                if _resolve_doc_path(skill_dir, md_dir, token) is None:
                    rep.error(f"{rel}:{n}", f"names {token!r}, which does not exist (paths are relative to the file, or to the skill folder)")
            if not run_scripts:
                continue
            for name, rest in SCRIPT_RE.findall(span):
                script = skill_dir / "scripts" / name
                if not script.is_file():
                    continue  # a missing script is reported by the path check above
                flags = FLAG_RE.findall(rest)
                words = rest.split()
                first = words[0] if words else ""
                if not flags and not re.fullmatch(r"[a-z][a-z-]*(\|[a-z][a-z-]*)*", first):
                    continue
                info = _script_help(script, cache)
                if info is None:
                    rep.error(f"{rel}:{n}", f"`python3 -I scripts/{name} --help` fails")
                    continue
                help_text, subs = info
                for flag in flags:
                    if flag not in FLAG_RE.findall(help_text):
                        rep.error(f"{rel}:{n}", f"{name} has no {flag} (see its --help)")
                if subs and re.fullmatch(r"[a-z][a-z-]*(\|[a-z][a-z-]*)*", first):
                    for word in first.split("|"):
                        if word not in subs:
                            rep.error(f"{rel}:{n}", f"{name} has no subcommand {word!r}; it has {', '.join(sorted(subs))}")


# ---------------------------------------------------------------- validate

def validate(skill_dir: Path) -> tuple[Report, list[Path]]:
    rep = Report()
    skill_dir = skill_dir.resolve()
    if not skill_dir.is_dir():
        rep.error(str(skill_dir), "skill folder not found")
        return rep, []
    if skill_dir.name != SKILL_NAME:
        rep.warn(str(skill_dir), f"folder is {skill_dir.name!r}, expected {SKILL_NAME!r}")
    check_skill_md(skill_dir, rep)
    files = collect_files(skill_dir, rep)
    check_files(skill_dir, files, rep)
    check_imports(skill_dir, files, rep)
    check_links(skill_dir, files, rep)
    return rep, files


def check_zip(zip_path: Path, rep: Report) -> None:
    """Re-validate what actually landed in the zip."""
    with zipfile.ZipFile(zip_path) as zf:
        names = [n for n in zf.namelist() if not n.endswith("/")]
    roots = {n.split("/")[0] for n in names}
    if roots != {SKILL_NAME}:
        rep.error(zip_path.name, f"zip root must be exactly '{SKILL_NAME}/', found {sorted(roots)}")
    if f"{SKILL_NAME}/SKILL.md" not in names:
        rep.error(zip_path.name, f"missing {SKILL_NAME}/SKILL.md")
    if len(names) > MAX_FILES:
        rep.error(zip_path.name, f"{len(names)} files; max {MAX_FILES}")
    for n in names:
        rel = Path(n)
        if is_junk(rel):
            rep.error(zip_path.name, f"contains build junk {n}")
        if rel.suffix.lower() in FORBIDDEN_SUFFIXES:
            rep.error(zip_path.name, f"contains forbidden {n}")


# ---------------------------------------------------------------- build

def build_zip(skill_dir: Path, files: list[Path], dist: Path) -> Path:
    dist.mkdir(parents=True, exist_ok=True)
    out = dist / ZIP_NAME
    tmp = out.with_suffix(".zip.tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in files:
            src = skill_dir / rel
            info = zipfile.ZipInfo(f"{SKILL_NAME}/{rel.as_posix()}", date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            mode = 0o755 if src.suffix in (".py", ".sh") else 0o644
            info.external_attr = (0o100000 | mode) << 16
            zf.writestr(info, src.read_bytes())
    tmp.replace(out)
    return out


def load_kit_builder(repo_root: Path):
    path = repo_root / "adapters" / "chatgpt" / "build_knowledge.py"
    if not path.is_file():
        return None
    spec = importlib.util.spec_from_file_location("build_knowledge", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def check_project_instructions(path: Path, rep: Report) -> None:
    if not path.is_file():
        rep.error(str(path), "missing ChatGPT project instructions")
        return
    n = len(path.read_text(encoding="utf-8"))
    if n > MAX_PROJECT_INSTRUCTIONS:
        rep.error(path.name, f"{n} characters; ChatGPT Project instructions max {MAX_PROJECT_INSTRUCTIONS}. Over by {n - MAX_PROJECT_INSTRUCTIONS}")


def build_chatgpt_kit(skill_dir: Path, files: list[Path], dist: Path, repo_root: Path, rep: Report) -> Path | None:
    builder = load_kit_builder(repo_root)
    instructions = repo_root / "adapters" / "chatgpt" / "project-instructions.md"
    check_project_instructions(instructions, rep)
    if builder is None:
        rep.error("adapters/chatgpt/build_knowledge.py", "missing; cannot build the ChatGPT Project kit")
        return None
    if not rep.ok:
        return None
    kit = dist / KIT_NAME
    if kit.exists():
        shutil.rmtree(kit)
    kit.mkdir(parents=True)
    shutil.copyfile(instructions, kit / "project-instructions.md")
    readme = repo_root / "adapters" / "chatgpt" / "README.md"
    if readme.is_file():
        shutil.copyfile(readme, kit / "README.md")
    for problem in builder.build_kit(skill_dir, files, kit):
        rep.error(KIT_NAME, problem)
    return kit


# ---------------------------------------------------------------- main

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Validate the endurance-coach skill and build upload packages.")
    ap.add_argument("--check", action="store_true", help="validate only; write nothing")
    ap.add_argument("--skill", type=Path, default=DEFAULT_SKILL_DIR, help="skill folder (default: skills/endurance-coach)")
    ap.add_argument("--dist", type=Path, default=DEFAULT_DIST, help="output folder (default: dist/)")
    ap.add_argument("--quiet", action="store_true", help="print only errors and warnings")
    args = ap.parse_args(argv)

    skill_dir = args.skill.resolve()
    rep, files = validate(skill_dir)
    if not rep.ok:
        rep.print(args.quiet)
        print(f"FAIL: {len(rep.errors)} problem(s) in {skill_dir}", file=sys.stderr)
        return 1
    if args.check:
        rep.print(args.quiet)
        skill_md = skill_dir / "SKILL.md"
        print(f"OK: {skill_dir.name} is portable ({len(files)} files, SKILL.md {skill_md.stat().st_size} bytes / {len(skill_md.read_text(encoding='utf-8').splitlines())} lines)")
        return 0

    dist = args.dist.resolve()
    zip_path = build_zip(skill_dir, files, dist)
    check_zip(zip_path, rep)
    kit = build_chatgpt_kit(skill_dir, files, dist, REPO_ROOT, rep)
    rep.print(args.quiet)
    if not rep.ok:
        print(f"FAIL: {len(rep.errors)} problem(s) while building", file=sys.stderr)
        return 1
    print(f"built {zip_path} ({len(files)} files)")
    if kit:
        print(f"built {kit}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
