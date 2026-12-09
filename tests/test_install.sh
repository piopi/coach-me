#!/usr/bin/env bash
# Tests for install.sh. Run from anywhere:  bash tests/test_install.sh
# Builds a throwaway repo (install.sh + scripts/package.py + a fixture skill) and a fake
# HOME in a temp dir, so the real skill and the real HOME are never touched.

set -uo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

pass=0
fail=0
ok() { pass=$((pass + 1)); echo "ok   $*"; }
bad() { fail=$((fail + 1)); echo "FAIL $*"; }
check() { local desc="$1"; shift; if "$@"; then ok "$desc"; else bad "$desc"; fi; }
# checkx DESC 'shell expression' : for compound conditions
checkx() { if eval "$2"; then ok "$1"; else bad "$1"; fi; }
links_to() { [ -L "$1" ] && [ "$(cd "$1" && pwd -P)" = "$2" ]; }

# --- fixture repo -------------------------------------------------------------
R="$TMP/repo"
S="$R/skills/endurance-coach"
mkdir -p "$R/scripts" "$S/references" "$S/scripts/__pycache__"
cp "$REPO/install.sh" "$R/install.sh"
cp "$REPO/scripts/package.py" "$R/scripts/package.py"
cat > "$S/SKILL.md" <<'EOF'
---
name: endurance-coach
description: Fixture skill for install tests.
---

# Fixture
EOF
echo "# Rituals" > "$S/references/rituals.md"
echo "import json" > "$S/scripts/tool.py"
printf '\0' > "$S/scripts/__pycache__/tool.cpython-313.pyc"
S="$(cd "$S" && pwd -P)"

H="$TMP/home"
mkdir -p "$H"
run() { HOME="$H" bash "$R/install.sh" "$@"; }

# --- user install -------------------------------------------------------------
out="$(run 2>&1)"; code=$?
check "install exits 0" [ "$code" -eq 0 ]
check "links ~/.agents/skills" links_to "$H/.agents/skills/endurance-coach" "$S"
check "links ~/.claude/skills" links_to "$H/.claude/skills/endurance-coach" "$S"
check "no ~/.gemini/config link without ~/.gemini/config" [ ! -e "$H/.gemini/config/skills" ]
checkx "never ~/.gemini/skills, ~/.cursor/skills, ~/.codex/skills" '[ ! -e "$H/.gemini/skills" ] && [ ! -e "$H/.cursor/skills" ] && [ ! -e "$H/.codex/skills" ]'
check "prints what it linked" grep -q "linked  $H/.agents/skills/endurance-coach" <<<"$out"

# idempotent
out="$(run 2>&1)"; code=$?
check "re-run exits 0" [ "$code" -eq 0 ]
check "re-run reports already linked" grep -q "already linked" <<<"$out"
check "re-run leaves the link in place" links_to "$H/.claude/skills/endurance-coach" "$S"

# Antigravity only when ~/.gemini/config exists
mkdir -p "$H/.gemini/config"
run >/dev/null 2>&1
check "links ~/.gemini/config/skills when ~/.gemini/config exists" links_to "$H/.gemini/config/skills/endurance-coach" "$S"
check "still no ~/.gemini/skills" [ ! -e "$H/.gemini/skills" ]

# --check
out="$(run --check 2>&1)"; code=$?
check "--check exits 0 when valid and installed" [ "$code" -eq 0 ]
check "--check validates the skill" grep -q "OK: endurance-coach is portable" <<<"$out"
check "--check reports installed links" grep -q "installed  $H/.claude/skills/endurance-coach (ours-link)" <<<"$out"

# --check fails on an invalid skill (extra frontmatter key)
cp "$S/SKILL.md" "$TMP/SKILL.md.bak"
printf -- '---\nname: endurance-coach\nwhen_to_use: x\ndescription: d\n---\n\n# F\n' > "$S/SKILL.md"
out="$(run --check 2>&1)"; code=$?
check "--check exits non-zero on invalid skill" [ "$code" -ne 0 ]
check "--check names the bad key" grep -q "key 'when_to_use' is not portable" <<<"$out"
out="$(run 2>&1)"; code=$?
check "install refuses an invalid skill" [ "$code" -ne 0 ]
cp "$TMP/SKILL.md.bak" "$S/SKILL.md"

# --check flags a broken link
rm "$H/.claude/skills/endurance-coach"
ln -s "$TMP/nowhere" "$H/.claude/skills/endurance-coach"
out="$(run --check 2>&1)"; code=$?
check "--check exits non-zero on a dangling link" [ "$code" -ne 0 ]
check "--check reports BROKEN" grep -q "BROKEN" <<<"$out"
run >/dev/null 2>&1
check "install repairs a dangling link" links_to "$H/.claude/skills/endurance-coach" "$S"

# --- refuses to clobber -------------------------------------------------------
H2="$TMP/home2"
mkdir -p "$H2/.claude/skills/endurance-coach"
echo "mine" > "$H2/.claude/skills/endurance-coach/SKILL.md"
out="$(HOME="$H2" bash "$R/install.sh" 2>&1)"; code=$?
check "non-link dir: exits non-zero without --force" [ "$code" -ne 0 ]
check "non-link dir: says SKIP and --force" grep -q "SKIP.*--force" <<<"$out"
check "non-link dir: left untouched" [ "$(cat "$H2/.claude/skills/endurance-coach/SKILL.md")" = "mine" ]
check "non-link dir: other targets still linked" links_to "$H2/.agents/skills/endurance-coach" "$S"
out="$(HOME="$H2" bash "$R/install.sh" --force 2>&1)"; code=$?
check "--force exits 0" [ "$code" -eq 0 ]
check "--force links over it" links_to "$H2/.claude/skills/endurance-coach" "$S"
bak="$(ls -d "$H2"/.claude/skills/endurance-coach.bak.* 2>/dev/null | head -1)"
checkx "--force moved the old dir aside, content kept" '[ -n "$bak" ] && [ "$(cat "$bak/SKILL.md")" = "mine" ]'

# foreign symlink is not clobbered either
H3="$TMP/home3"
mkdir -p "$H3/.agents/skills" "$TMP/other-skill"
ln -s "$TMP/other-skill" "$H3/.agents/skills/endurance-coach"
HOME="$H3" bash "$R/install.sh" >/dev/null 2>&1; code=$?
check "foreign link: exits non-zero without --force" [ "$code" -ne 0 ]
checkx "foreign link: untouched" 'links_to "$H3/.agents/skills/endurance-coach" "$(cd "$TMP/other-skill" && pwd -P)"'

# --- uninstall ----------------------------------------------------------------
out="$(HOME="$H3" bash "$R/install.sh" --uninstall 2>&1)"
check "uninstall leaves a foreign link alone" [ -L "$H3/.agents/skills/endurance-coach" ]
check "uninstall says it left it" grep -q "left .*foreign-link" <<<"$out"
out="$(run --uninstall 2>&1)"; code=$?
check "uninstall exits 0" [ "$code" -eq 0 ]
checkx "uninstall removed ~/.agents link" '[ ! -e "$H/.agents/skills/endurance-coach" ] && [ ! -L "$H/.agents/skills/endurance-coach" ]'
check "uninstall removed ~/.claude link" [ ! -L "$H/.claude/skills/endurance-coach" ]
check "uninstall removed ~/.gemini/config link" [ ! -L "$H/.gemini/config/skills/endurance-coach" ]
check "uninstall kept the skill source" [ -f "$S/SKILL.md" ]
out="$(run --uninstall 2>&1)"; code=$?
checkx "uninstall is idempotent" '[ "$code" -eq 0 ] && grep -q "absent" <<<"$out"'
out="$(run --check 2>&1)"; code=$?
checkx "--check after uninstall reports missing, exits 0" '[ "$code" -eq 0 ] && grep -q "missing    $H/.claude/skills/endurance-coach" <<<"$out"'

# --- --project DIR ------------------------------------------------------------
P="$TMP/athlete"
mkdir -p "$P"
H4="$TMP/home4"; mkdir -p "$H4/.gemini/config"
out="$(HOME="$H4" bash "$R/install.sh" --project "$P" 2>&1)"; code=$?
check "--project exits 0" [ "$code" -eq 0 ]
check "--project links DIR/.agents/skills" links_to "$P/.agents/skills/endurance-coach" "$S"
check "--project links DIR/.claude/skills" links_to "$P/.claude/skills/endurance-coach" "$S"
checkx "--project leaves HOME alone" '[ ! -e "$H4/.agents" ] && [ ! -e "$H4/.claude" ] && [ ! -e "$H4/.gemini/config/skills" ]'
HOME="$H4" bash "$R/install.sh" --project "$P" --uninstall >/dev/null 2>&1
checkx "--project --uninstall removes both" '[ ! -L "$P/.agents/skills/endurance-coach" ] && [ ! -L "$P/.claude/skills/endurance-coach" ]'
HOME="$H4" bash "$R/install.sh" --project "$TMP/does-not-exist" >/dev/null 2>&1; code=$?
check "--project with a missing DIR fails" [ "$code" -ne 0 ]

# --- --copy -------------------------------------------------------------------
H5="$TMP/home5"; mkdir -p "$H5"
HOME="$H5" bash "$R/install.sh" --copy >/dev/null 2>&1; code=$?
C="$H5/.claude/skills/endurance-coach"
check "--copy exits 0" [ "$code" -eq 0 ]
checkx "--copy makes a real dir, not a link" '[ -d "$C" ] && [ ! -L "$C" ]'
check "--copy has the skill" cmp -s "$C/SKILL.md" "$S/SKILL.md"
check "--copy strips __pycache__" [ ! -e "$C/scripts/__pycache__" ]
check "--copy records its source" [ "$(cat "$C/.installed-by-endurance-coach")" = "$S" ]
echo "# changed" >> "$S/references/rituals.md"
HOME="$H5" bash "$R/install.sh" --copy >/dev/null 2>&1; code=$?
checkx "--copy re-run refreshes its own copy (no --force needed)" '[ "$code" -eq 0 ] && grep -q "changed" "$C/references/rituals.md"'
out="$(HOME="$H5" bash "$R/install.sh" --check 2>&1)"
check "--check recognises a copy" grep -q "ours-copy" <<<"$out"
HOME="$H5" bash "$R/install.sh" >/dev/null 2>&1
check "plain install swaps its own copy for a link" links_to "$C" "$S"
HOME="$H5" bash "$R/install.sh" --copy >/dev/null 2>&1
HOME="$H5" bash "$R/install.sh" --uninstall >/dev/null 2>&1
checkx "--uninstall removes a copy" '[ ! -e "$C" ] && [ ! -e "$H5/.agents/skills/endurance-coach" ]'

# --- misc ---------------------------------------------------------------------
HOME="$H" bash "$R/install.sh" --bogus >/dev/null 2>&1; code=$?
check "unknown option exits 2" [ "$code" -eq 2 ]
out="$(HOME="$H" bash "$R/install.sh" --help 2>&1)"; code=$?
checkx "--help shows usage" '[ "$code" -eq 0 ] && grep -q -- "--uninstall" <<<"$out"'

echo
echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
