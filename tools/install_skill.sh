#!/usr/bin/env bash
# Install both Pixl-Sortd skills into any agent's skills folder, then run the engine installer.
#
#   bash tools/install_skill.sh                 # Claude Code (~/.claude/skills)
#   bash tools/install_skill.sh --agent codex   # see list below
#   bash tools/install_skill.sh --dir /any/skills/folder
#   add --project to install into ./<agent folder> of the current project instead of your home folder
#
# Agents: claude, codex, opencode, gemini, cursor, cline, copilot, amp, goose, continue, roo, windsurf,
#         generic (=.agents/skills, the shared Agent Skills folder many tools read)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
AGENT="claude"; DIR=""; PROJECT=0
while [ $# -gt 0 ]; do
  case "$1" in
    --agent) AGENT="$2"; shift 2 ;;
    --dir) DIR="$2"; shift 2 ;;
    --project) PROJECT=1; shift ;;
    -h|--help) sed -n '2,11p' "$0"; exit 0 ;;
    *) echo "unknown option $1"; exit 1 ;;
  esac
done
if [ -z "$DIR" ]; then
  case "$AGENT" in
    claude)   P=".claude/skills";               G="$HOME/.claude/skills" ;;
    goose)    P=".goose/skills";                G="$HOME/.config/goose/skills" ;;
    continue) P=".continue/skills";             G="$HOME/.continue/skills" ;;
    roo)      P=".roo/skills";                  G="$HOME/.roo/skills" ;;
    windsurf) P=".windsurf/skills";             G="$HOME/.codeium/windsurf/skills" ;;
    codex|opencode|gemini|cursor|cline|copilot|amp|generic)
              P=".agents/skills";               G="$HOME/.agents/skills" ;;
    *) echo "unknown agent '$AGENT' (use --dir)"; exit 1 ;;
  esac
  if [ "$PROJECT" = 1 ]; then DIR="$PWD/$P"; else DIR="$G"; fi
fi
mkdir -p "$DIR"
for s in pixl-sortd pixl-sortd-content-write; do
  rm -rf "${DIR:?}/$s"
  cp -R "$ROOT/skills/$s" "$DIR/$s"
  rm -rf "$DIR/$s/remotion/node_modules" "$DIR/$s/.pixl-ready"
  echo "installed $DIR/$s"
done
bash "$DIR/pixl-sortd/scripts/install.sh"
