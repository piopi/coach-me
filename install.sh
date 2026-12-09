#!/usr/bin/env bash
# Install the endurance-coach skill for terminal agents by linking (or copying)
# skills/endurance-coach into each agent family's skills folder.
#
#   ./install.sh                 user level: ~/.agents/skills (Codex, Gemini CLI, Cursor,
#                                Antigravity, generic agents) and ~/.claude/skills (Claude Code);
#                                ~/.gemini/config/skills too, only if ~/.gemini/config exists
#   ./install.sh --project DIR   DIR/.agents/skills and DIR/.claude/skills instead
#   ./install.sh --copy          copy instead of symlink (Windows, no-symlink filesystems)
#   ./install.sh --force         replace a folder or foreign link already at the destination
#                                (it is moved aside to <name>.bak.<timestamp>, never deleted)
#   ./install.sh --check         validate the skill's portable limits and report install state
#   ./install.sh --uninstall     remove only links/copies that point at this repo
#
# It never links ~/.gemini/skills, ~/.cursor/skills or ~/.codex/skills: those agents
# already read ~/.agents/skills and a second copy would list the skill twice.
# It never touches athlete data. Idempotent: re-running changes nothing.

set -euo pipefail

NAME="endurance-coach"
MARKER=".installed-by-endurance-coach"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
SRC="$REPO/skills/$NAME"

mode="install"
copy=0
force=0
project=""

usage() { sed -n '2,19p' "$0" | sed 's/^# \{0,1\}//'; }
die() { echo "install.sh: $*" >&2; exit 2; }

while [ $# -gt 0 ]; do
  case "$1" in
    --copy) copy=1 ;;
    --force) force=1 ;;
    --check) mode="check" ;;
    --uninstall) mode="uninstall" ;;
    --project)
      [ $# -ge 2 ] || die "--project needs a directory"
      project="$2"; shift ;;
    --project=*) project="${1#--project=}" ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown option: $1 (see --help)" ;;
  esac
  shift
done

[ -d "$SRC" ] || die "skill folder not found: $SRC"
[ -n "${HOME:-}" ] || die "HOME is not set"

# Skills folders to manage, one per agent family.
targets=()
if [ -n "$project" ]; then
  [ -d "$project" ] || die "--project directory does not exist: $project"
  project="$(cd "$project" && pwd -P)"
  targets+=("$project/.agents/skills" "$project/.claude/skills")
else
  targets+=("$HOME/.agents/skills" "$HOME/.claude/skills")
  if [ -d "$HOME/.gemini/config" ]; then
    targets+=("$HOME/.gemini/config/skills")
  fi
fi

# Real path of a directory (following links), or empty if it doesn't resolve.
realdir() { (cd "$1" 2>/dev/null && pwd -P) || true; }

# What is at $1/endurance-coach? ours-link | ours-copy | foreign-link | broken-link | dir | file | none
state_of() {
  local dest="$1/$NAME"
  if [ -L "$dest" ]; then
    if [ ! -e "$dest" ]; then echo "broken-link"
    elif [ "$(realdir "$dest")" = "$SRC" ]; then echo "ours-link"
    else echo "foreign-link"; fi
  elif [ -d "$dest" ]; then
    if [ -f "$dest/$MARKER" ] && [ "$(cat "$dest/$MARKER")" = "$SRC" ]; then echo "ours-copy"
    else echo "dir"; fi
  elif [ -e "$dest" ]; then echo "file"
  else echo "none"; fi
}

validate() {
  if ! command -v python3 >/dev/null 2>&1; then
    echo "WARN: python3 not found; skipping validation (the skill's scripts need python3 3.10+)" >&2
    return 0
  fi
  python3 -I "$REPO/scripts/package.py" --check --quiet --skill "$SRC"
}

place() {
  local dir="$1" dest="$1/$NAME"
  mkdir -p "$dir"
  if [ "$copy" -eq 1 ]; then
    cp -R "$SRC" "$dest"
    find "$dest" \( -name __pycache__ -o -name '*.pyc' -o -name .DS_Store \) -prune -exec rm -rf {} +
    printf '%s' "$SRC" > "$dest/$MARKER"
    echo "copied  $dest"
  else
    ln -s "$SRC" "$dest"
    echo "linked  $dest -> $SRC"
  fi
}

move_aside() {
  local dest="$1" bak
  bak="$dest.bak.$(date +%Y%m%d%H%M%S)"
  mv "$dest" "$bak"
  echo "moved   $dest -> $bak"
}

install_one() {
  local dir="$1" dest="$1/$NAME" st
  st="$(state_of "$dir")"
  case "$st" in
    none) place "$dir" ;;
    ours-link)
      if [ "$copy" -eq 1 ]; then rm "$dest"; place "$dir"
      else echo "ok      $dest (already linked)"; fi ;;
    ours-copy)
      # Refresh our own copy, or swap it for a link; the marker proves it is ours.
      rm -rf "$dest"; place "$dir" ;;
    broken-link)
      rm "$dest"; place "$dir" ;;
    foreign-link|dir|file)
      if [ "$force" -eq 1 ]; then move_aside "$dest"; place "$dir"
      else
        echo "SKIP    $dest exists and is not this repo's install ($st); rerun with --force to move it aside" >&2
        return 1
      fi ;;
  esac
}

uninstall_one() {
  local dir="$1" dest="$1/$NAME" st
  st="$(state_of "$dir")"
  case "$st" in
    ours-link) rm "$dest"; echo "removed $dest" ;;
    ours-copy) rm -rf "$dest"; echo "removed $dest" ;;
    none) echo "absent  $dest" ;;
    *) echo "left    $dest ($st, not installed from this repo)" ;;
  esac
}

warn_duplicates() {
  [ -n "$project" ] && return 0
  local d
  for d in "$HOME/.gemini/skills" "$HOME/.cursor/skills" "$HOME/.codex/skills"; do
    if [ -e "$d/$NAME" ] || [ -L "$d/$NAME" ]; then
      echo "WARN: $d/$NAME also exists; that agent already reads ~/.agents/skills, so remove it to avoid a duplicate listing" >&2
    fi
  done
}

case "$mode" in
  check)
    status=0
    validate || status=1
    for dir in "${targets[@]}"; do
      st="$(state_of "$dir")"
      case "$st" in
        ours-link|ours-copy) echo "installed  $dir/$NAME ($st)" ;;
        none) echo "missing    $dir/$NAME" ;;
        broken-link) echo "BROKEN     $dir/$NAME (dangling link; rerun install.sh)"; status=1 ;;
        *) echo "FOREIGN    $dir/$NAME ($st, not from this repo)"; status=1 ;;
      esac
    done
    warn_duplicates
    exit "$status"
    ;;
  uninstall)
    for dir in "${targets[@]}"; do uninstall_one "$dir"; done
    exit 0
    ;;
  install)
    if ! validate; then
      if [ "$force" -eq 1 ]; then
        echo "WARN: skill failed validation; installing anyway because of --force" >&2
      else
        echo "install.sh: the skill failed validation (above); fix it or rerun with --force" >&2
        exit 1
      fi
    fi
    status=0
    for dir in "${targets[@]}"; do install_one "$dir" || status=1; done
    warn_duplicates
    if [ -z "$project" ] && [ ! -d "$HOME/.gemini/config" ]; then
      echo "note    ~/.gemini/config not found; skipped Antigravity (rerun after installing it)"
    fi
    exit "$status"
    ;;
esac
