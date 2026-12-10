"""Athlete workspace: find it, read coach.json, parse daily logs and markdown tables."""
import datetime as dt
import json
import os
import re
from pathlib import Path

CONFIG = "coach.json"
SCHEMA_VERSION = "1.2.0"  # one version for the workspace (coach.json) and the Athlete Ledger

DEFAULT_PATHS = {
    "card": "coach-card.md",
    "profile": "data/athlete/profile.md",
    "goals": "data/athlete/goals.md",
    "portrait": "data/athlete/portrait.md",
    "status": "data/athlete/status.md",
    "season": "data/plans/season.md",
    "season_json": "data/plans/season.json",
    "races": "data/races",
    "block": "data/plans/block-current.md",
    "weeks": "data/plans/weeks",
    "zones": "data/plans/zones.md",
    "training_log": "data/training-log",
    "readiness": "data/readiness-log.md",
    "decisions": "data/decisions-log.md",
    "progress": "data/progress-board.md",
    "strength": "data/strength",
}


class WorkspaceError(Exception):
    pass


def find(start=None, explicit=None):
    """Workspace root: --workspace, then $COACH_WORKSPACE, then the nearest parent with coach.json."""
    if explicit:
        root = Path(explicit).expanduser().resolve()
        if not (root / CONFIG).is_file():
            raise WorkspaceError(f"{root} has no {CONFIG}; run coach_init.py there first")
        return root
    env = os.environ.get("COACH_WORKSPACE")
    if env:
        return find(explicit=env)
    here = Path(start or Path.cwd()).resolve()
    for p in [here, *here.parents]:
        if (p / CONFIG).is_file():
            return p
    raise WorkspaceError(f"no {CONFIG} found in {here} or its parents; pass --workspace DIR or run coach_init.py")


def today_for(path):
    """The one "today" every script uses: the date in the athlete's timezone (coach.json athlete.timezone)
    of the workspace holding path, else the system date. session_brief.py, week_page.py and season_page.py
    all default to it, and all take --today to override it."""
    try:
        return Workspace(find(start=Path(path).resolve().parent)).today()
    except (WorkspaceError, OSError, ValueError):
        return dt.date.today()


def same_location(a, b):
    """Two storage locations (<place>:<path>) name the same place. local: paths compare after
    os.path.realpath, so /tmp/x and /private/tmp/x (macOS) or a symlinked folder are one place."""
    a, b = str(a).strip(), str(b).strip()
    if a == b:
        return True
    if a.startswith("local:") and b.startswith("local:"):
        norm = [os.path.realpath(os.path.expanduser(x[len("local:"):].rstrip("/") or "/")) for x in (a, b)]
        return norm[0] == norm[1]
    return a.rstrip("/") == b.rstrip("/")


class Workspace:
    def __init__(self, root):
        self.root = Path(root)
        self.config = json.loads((self.root / CONFIG).read_text())
        paths = dict(DEFAULT_PATHS)
        paths.update(self.config.get("paths", {}))
        self.paths = {k: self.root / v for k, v in paths.items()}

    def path(self, key):
        return self.paths[key]

    def today(self):
        tz = self.config.get("athlete", {}).get("timezone")
        try:
            from zoneinfo import ZoneInfo
            return dt.datetime.now(ZoneInfo(tz)).date() if tz else dt.date.today()
        except Exception:
            return dt.date.today()

    def logs(self):
        """All daily logs, sorted by name (YYYY/MM/YYYY-MM-DD[-n].md). Files starting with _ are skipped."""
        base = self.paths["training_log"]
        return sorted(p for p in base.glob("[0-9][0-9][0-9][0-9]/[0-9][0-9]/*.md") if not p.name.startswith("_"))

    def log_dir_for(self, date):
        return self.paths["training_log"] / date[:4] / date[5:7]


# ---------- daily logs ----------
# One file per day (data/training-log/YYYY/MM/YYYY-MM-DD.md), one "## Workout:" section per
# activity, each ending with "*Activity ID: <source>_<id>*" (references/storage/workspace.md).

HEADER_RE = re.compile(r"^# Training Log\s*[:—-]\s*(\d{4}-\d{2}-\d{2})\s*$", re.M)
SECTION_RE = re.compile(r"^## Workout:[ \t]*(.*?)[ \t]*$", re.M)
DIST_RE = re.compile(r"^- \*\*Distance:\*\*\s*([\d.]+)\s*(km|mi|m)\s*$", re.M)
DIST_LINE_RE = re.compile(r"^- \*\*Distance:\*\*", re.M)
TIME_RE = re.compile(r"^- \*\*Moving Time:\*\*\s*((?:\d+:)?\d{1,2}:\d{2})\s*$", re.M)
HR_RE = re.compile(r"^- \*\*Avg HR:\*\*\s*(\d+)\s*bpm\s*$", re.M)
HR_NA_RE = re.compile(r"^- \*\*Avg HR:\*\*\s*n/a(?:\s*\(.*\)|\s+[-—:].*)?\s*$", re.M)  # n/a [(why)]: no HR source
RPE_RE = re.compile(r"^- \*\*RPE:\*\*\s*(\d+(?:\.\d+)?)", re.M)
SCORE_RE = re.compile(r"^- \*\*Quality score:\*\*\s*(\d+(?:\.\d+)?)", re.M)
CLASS_RE = re.compile(r"^- \*\*Classification:\*\*[ \t]*(.+?)[ \t]*$", re.M)
LINEAGE_RE = re.compile(r"^- \*\*Lineage:\*\*[ \t]*(\S+)[ \t]*$", re.M)  # key sessions: the anchor lineage id
ACTIVITY_ID_RE = re.compile(r"^\*Activity ID:\s*([a-z][a-z0-9]*)_([A-Za-z0-9_.:-]+)\*\s*$", re.M)
ANY_ID_LINE_RE = re.compile(r"^\*[^*\n]*Activity ID:.*$", re.M)
ANALYSIS_RE = re.compile(r"^#{2,3} Coach Analysis[ \t]*\n(.*?)(?=^#{1,3} |^\*[^*\n]*Activity ID:|\Z)", re.M | re.S)

SPORT_WORDS = [  # order matters: first match wins
    ("trail run", "trail_run"), ("run", "run"), ("swim", "swim"), ("ride", "bike"), ("bike", "bike"),
    ("cycl", "bike"), ("hike", "hike"), ("walk", "walk"), ("strength", "strength"),
    ("mobility", "mobility"), ("yoga", "mobility"), ("pilates", "mobility"), ("other", "other"),
]
NEEDS_DISTANCE = {"run", "trail_run", "swim", "bike", "hike", "walk"}
NEEDS_HR = {"run", "trail_run", "bike", "hike", "walk"}


def clock_to_seconds(text):
    parts = [int(x) for x in text.split(":")]
    while len(parts) < 3:
        parts.insert(0, 0)
    h, m, s = parts
    return h * 3600 + m * 60 + s


def seconds_to_clock(sec):
    sec = int(round(sec))
    return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def sport_of(workout_type):
    low = workout_type.lower()
    for word, sport in SPORT_WORDS:
        if word in low:
            return sport
    return None


def file_date(path):
    m = re.match(r"(\d{4}-\d{2}-\d{2})", Path(path).name)
    return m.group(1) if m else None


def parse_entry(text, date, path):
    out = {"path": str(path), "date": date, "type": "", "sport": None, "distance_km": None,
           "moving_s": None, "avg_hr": None, "hr_na": bool(HR_NA_RE.search(text)), "source": None,
           "id": None, "activity_id": None, "analysis": None, "rpe": None, "score": None,
           "classification": None, "lineage": None, "text": text}
    if m := SECTION_RE.search(text):
        out["type"] = m.group(1)
        out["sport"] = sport_of(m.group(1))
    if m := DIST_RE.search(text):
        v, unit = float(m.group(1)), m.group(2)
        out["distance_km"] = round(v * {"km": 1, "mi": 1.609344, "m": 0.001}[unit], 3)
    if m := TIME_RE.search(text):
        out["moving_s"] = clock_to_seconds(m.group(1))
    if m := HR_RE.search(text):
        out["avg_hr"] = int(m.group(1))
    if m := ACTIVITY_ID_RE.search(text):
        out["source"], out["id"] = m.group(1), m.group(2)
        out["activity_id"] = f"{m.group(1)}_{m.group(2)}"
    if m := ANALYSIS_RE.search(text):
        out["analysis"] = m.group(1).strip()
    if m := RPE_RE.search(text):
        out["rpe"] = float(m.group(1))
    if m := SCORE_RE.search(text):
        out["score"] = float(m.group(1))
    if m := CLASS_RE.search(text):
        out["classification"] = m.group(1)
    if m := LINEAGE_RE.search(text):
        out["lineage"] = m.group(1)
    return out


def parse_day(path):
    """Return (header_date or None, [entry dicts]) for one daily log file."""
    text = Path(path).read_text()
    header = HEADER_RE.search(text)
    date = header.group(1) if header else file_date(path)
    starts = [m.start() for m in SECTION_RE.finditer(text)]
    entries = [parse_entry(text[a:b], date, path) for a, b in zip(starts, starts[1:] + [len(text)])]
    return (header.group(1) if header else None), entries


def all_entries(ws):
    for p in ws.logs():
        yield from parse_day(p)[1]


# ---------- markdown tables ----------

def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def read_table(text, first_header=None):
    """Return (headers, rows as dicts) for the first pipe table (or the one whose first header matches)."""
    lines = text.splitlines()
    for i, line in enumerate(lines[:-1]):
        if line.strip().startswith("|") and re.match(r"^\s*\|?\s*:?-{2,}", lines[i + 1]):
            headers = _cells(line)
            if first_header and headers[0].lower() != first_header.lower():
                continue
            rows = []
            for row in lines[i + 2:]:
                if not row.strip().startswith("|"):
                    break
                cells = _cells(row)
                cells += [""] * (len(headers) - len(cells))
                rows.append(dict(zip(headers, cells[:len(headers)])))
            return headers, rows
    return [], []


def write_table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for r in rows:  # an empty cell is one space, as hand-written tables and paces.py write it: "| a | | b |"
        cells = [str(r.get(h, "")).replace("|", "/").replace("\n", " ") for h in headers]
        out.append("|" + "|".join(f" {c} " if c else " " for c in cells) + "|")
    return "\n".join(out)


def replace_table(text, headers, rows, first_header=None):
    """Swap the first matching table in text for a new one (append if none)."""
    lines = text.splitlines()
    for i, line in enumerate(lines[:-1]):
        if line.strip().startswith("|") and re.match(r"^\s*\|?\s*:?-{2,}", lines[i + 1]):
            if first_header and _cells(line)[0].lower() != first_header.lower():
                continue
            j = i + 2
            while j < len(lines) and lines[j].strip().startswith("|"):
                j += 1
            new = lines[:i] + write_table(headers, rows).splitlines() + lines[j:]
            return "\n".join(new) + ("\n" if text.endswith("\n") else "")
    return text.rstrip("\n") + "\n\n" + write_table(headers, rows) + "\n"


def find_date(text, label):
    """Value of a 'Label: YYYY-MM-DD' line (bold or plain), or None."""
    m = re.search(rf"{label}:\**\s*(\d{{4}}-\d{{2}}-\d{{2}})", text)
    return m.group(1) if m else None


def bullet_fields(text):
    """'- **Key:** value' lines -> {key: value}."""
    return {m.group(1).strip(): m.group(2).strip()
            for m in re.finditer(r"^- \*\*(.+?):\*\*[ \t]*(.*?)[ \t]*$", text, re.M)}


# ---------- coach card ----------
# coach-card.md (references/storage/index.md, Coach card): Bio, Preferences, Setup, Personal rules, What works for me.
# coach.json is the home of the setup facts; the card's Setup lines are their portable mirror, rewritten
# by workspace_tool.py whenever one of these keys changes.

CARD_SETUP = [  # (card label, coach.json dotted key)
    ("Watch connector", "connector.primary"),
    ("Storage", "storage.location"),
    ("Sheet log", "storage.sheet"),
    ("Units", "athlete.units"),
    ("Timezone", "athlete.timezone"),
    ("Method", "method.name"),
]
CARD_SETUP_ALSO = {"method.variant"}  # coach.json keys shown inside another Setup line (Method)
CARD_MAX_LINES = 60
CARD_SECTIONS = ("Bio", "Preferences", "Setup", "Personal rules", "What works for me")


def config_value(cfg, dotted):
    node = cfg
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def setup_value(cfg, key):
    """The card's Setup value for a coach.json key: as config_value, except Method also carries the
    variant ("80-20 (strict-polarized)") when method.variant is set."""
    v = config_value(cfg, key)
    if key == "method.name" and v:
        variant = config_value(cfg, "method.variant")
        if variant:
            v = f"{v} ({variant})"
    return v


def card_section(text, title):
    m = re.search(rf"^## {re.escape(title)}[ \t]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1) if m else None


def card_setup(text):
    """{label: value} from the card's Setup section ('- **Label:** value' lines)."""
    body = card_section(text, "Setup") or ""
    return bullet_fields(body)


def set_card_setup(text, label, value):
    """Rewrite one Setup line (added at the end of the Setup section when missing)."""
    line = f"- **{label}:** {value}".rstrip()
    body = card_section(text, "Setup")
    if body is None:
        return text.rstrip("\n") + f"\n\n## Setup\n\n{line}\n"
    pat = re.compile(rf"^- \*\*{re.escape(label)}:\*\*.*$", re.M)
    new_body = pat.sub(lambda _m: line, body, count=1) if pat.search(body) else body.rstrip("\n") + ("\n" if body.strip() else "") + line + "\n\n"
    if not new_body.startswith("\n"):
        new_body = "\n" + new_body
    start = re.search(r"^## Setup[ \t]*\n", text, re.M).end()
    rest = text[start + len(body):]
    return text[:start] + (new_body if rest else new_body.rstrip("\n") + "\n") + rest


def sync_card_setup(text, cfg):
    """Mirror coach.json's setup facts into the card. Keys coach.json doesn't have leave their line alone.
    Returns (new text, [(label, old, new)])."""
    have = card_setup(text)
    changes = []
    for label, key in CARD_SETUP:
        v = setup_value(cfg, key)
        if v is None:
            continue
        v = str(v)
        if key == "storage.location" and have.get(label) and same_location(have[label], v):
            continue
        if have.get(label) != v:
            changes.append((label, have.get(label), v))
            text = set_card_setup(text, label, v)
    return text, changes


def add_missing_card_sections(text, template):
    """Append each template section the card lacks (an older card gains 'What works for me'), with the
    template's text. Returns (new text, [section titles added])."""
    added = []
    for title in CARD_SECTIONS:
        if card_section(text, title) is None and card_section(template, title) is not None:
            text = text.rstrip("\n") + f"\n\n## {title}\n" + card_section(template, title).rstrip("\n") + "\n"
            added.append(title)
    return text, added


def card_report(text, cfg):
    """Problems with a card: (empty Setup labels, [(label, card value, coach.json value)] mismatches, line count)."""
    have = card_setup(text)
    empty = [label for label, _k in CARD_SETUP if not (have.get(label) or "").strip()]
    mismatch = []
    for label, key in CARD_SETUP:
        v = setup_value(cfg, key)
        if v is None or not (have.get(label) or "").strip():
            continue
        same = same_location(have[label], v) if key == "storage.location" else have[label].strip() == str(v)
        if not same:
            mismatch.append((label, have[label].strip(), str(v)))
    return empty, mismatch, len(text.splitlines())


def card_blank_sections(text):
    """Bio and Preferences sections that hold nothing beyond the template's empty '- Label:' lines."""
    blank = []
    for title in ("Bio", "Preferences"):
        body = card_section(text, title) or ""
        lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
        if not any(not re.fullmatch(r"- [^:]+:", ln) for ln in lines):
            blank.append(title)
    return blank


# ---------- day rows (cloud folders) ----------
# On a cloud folder the coach never rewrites the readiness or decisions log from chat: the day's row goes
# in that day's log file under "## Readiness" / "## Decisions", and `workspace_tool.py fold` (or the
# coach at the weekly review) moves them into the logs (references/storage/workspace.md, Day rows).

DAY_ROWS_RE = re.compile(r"^## (Readiness|Decisions)[ \t]*\n(.*?)(?=^## |^\*[^*\n]*Activity ID:|\Z)", re.M | re.S)


def day_row_sections(text):
    """[(kind, match)] for every Readiness / Decisions section in a daily log that holds table rows."""
    out = []
    for m in DAY_ROWS_RE.finditer(text):
        if read_table(m.group(2))[1]:
            out.append((m.group(1), m))
    return out

