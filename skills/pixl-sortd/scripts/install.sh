#!/usr/bin/env bash
# Pixl-Sortd one-command installer ("the Remotion install button").
#
#   bash skills/pixl-sortd/scripts/install.sh            # core: Python deps + Remotion engine
#   bash skills/pixl-sortd/scripts/install.sh --full     # + transcription, HEIC, 7z support
#   bash skills/pixl-sortd/scripts/install.sh --check    # only report what's installed
#
# Safe to re-run. Installs Remotion locally into skills/pixl-sortd/remotion (no global npm installs).
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL="$(dirname "$HERE")"
ENGINE="$SKILL/remotion"
FULL=0; CHECK=0
for a in "$@"; do
  case "$a" in
    --full) FULL=1 ;;
    --check) CHECK=1 ;;
    -h|--help) sed -n '2,9p' "$0"; exit 0 ;;
  esac
done

y="\033[1;92m"; g="\033[1;32m"; r="\033[1;31m"; n="\033[0m"
ok()   { printf "  ${g}✓${n} %s\n" "$1"; }
warn() { printf "  ${y}!${n} %s\n" "$1"; }
bad()  { printf "  ${r}✗${n} %s\n" "$1"; }

printf "\n${y}Pixl™-Sortd${n} setup\n\n"

PY="$(command -v python3 || command -v python || true)"
if [ -z "$PY" ]; then bad "Python 3.9+ not found (https://www.python.org/downloads/)"; exit 1; fi
ok "python: $($PY --version 2>&1)"

if [ "$CHECK" = 0 ]; then
  PIP_FLAGS="--quiet --disable-pip-version-check"
  if [ -z "${VIRTUAL_ENV:-}" ] && [ -z "${CONDA_PREFIX:-}" ]; then PIP_FLAGS="$PIP_FLAGS --user"; fi
  $PY -m pip install $PIP_FLAGS -r "$SKILL/requirements.txt" 2>/dev/null \
    || $PY -m pip install $PIP_FLAGS --break-system-packages -r "$SKILL/requirements.txt"
  if [ "$FULL" = 1 ]; then
    $PY -m pip install $PIP_FLAGS -r "$SKILL/requirements-extras.txt" 2>/dev/null \
      || $PY -m pip install $PIP_FLAGS --break-system-packages -r "$SKILL/requirements-extras.txt" \
      || warn "some extras failed to install (optional)"
  fi
fi
for m in numpy PIL yt_dlp gdown transferwee faster_whisper pillow_heif py7zr; do
  if $PY -c "import $m" 2>/dev/null; then ok "python module: $m"; else
    case "$m" in faster_whisper|pillow_heif|py7zr) warn "optional module missing: $m (install with --full)";; *) bad "missing: $m";; esac
  fi
done

if command -v node >/dev/null 2>&1; then
  NODE_MAJOR="$(node -p 'process.versions.node.split(".")[0]')"
  if [ "$NODE_MAJOR" -lt 18 ]; then bad "Node $NODE_MAJOR is too old for Remotion (need 18+)"; else ok "node: $(node -v)"; fi
  if [ "$CHECK" = 0 ]; then
    printf "  … installing Remotion engine into %s\n" "$ENGINE"
    (cd "$ENGINE" && npm install --no-audit --no-fund --loglevel=error)
  fi
  if [ -d "$ENGINE/node_modules/remotion" ]; then
    ok "remotion: $(cd "$ENGINE" && node -p 'require("remotion/package.json").version')"
    if (cd "$ENGINE" && npx --no-install remotion ffprobe -version >/dev/null 2>&1); then ok "remotion ffmpeg/ffprobe ready"; else warn "remotion ffprobe not runnable"; fi
  else
    bad "Remotion engine not installed (run without --check)"
  fi
else
  bad "Node.js 18+ not found. Install from https://nodejs.org then re-run. (Analysis falls back to system ffmpeg.)"
fi

for t in ffmpeg yt-dlp megadl 7z; do
  if command -v "$t" >/dev/null 2>&1; then ok "system $t"; else
    case "$t" in
      ffmpeg) warn "system ffmpeg not found: fine, Remotion's ffmpeg is used. Install it for exotic codecs.";;
      megadl) warn "megatools not found: needed only for mega.nz links (brew/apt install megatools)";;
      7z) warn "7-Zip not found: needed only for .7z/.rar archives";;
    esac
  fi
done

$PY - "$HERE" <<'PYEOF'
import sys; sys.path.insert(0, sys.argv[1])
from pixl_common import engines
e = engines("ffmpeg")
print("  → analysis engine order: " + (", ".join(l for l, _ in e) or "NONE"))
PYEOF

[ "$CHECK" = 0 ] && touch "$SKILL/.pixl-ready"
printf "\n${g}Ready.${n} Tell your AI agent: \"Sort this footage: <link or folder>\"\n\n"
