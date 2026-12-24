# AGENTS.md

Instructions for any AI coding agent (Codex, OpenCode, Gemini CLI, Goose, Cline, Cursor, Aider,
local open-weight models...) that opens this repository.

## If the user wants footage sorted

You don't need to change this repo. Follow the skill:

1. Read `skills/pixl-sortd/SKILL.md` and do what it says, replacing `SKILL_DIR` with
   `skills/pixl-sortd` (or wherever the skill was installed).
2. Setup once: `bash skills/pixl-sortd/scripts/install.sh`.
3. If you can't view images, run `scripts/caption.py` with a local vision model before labeling
   (see `OPEN-MODELS.md`).
4. For edit plans, hooks, scripts or a rough cut, read `skills/pixl-sortd-content-write/SKILL.md`.
   Only do this when the user asks for it.

## If the user wants to change this repo

Read `CLAUDE.md`. Its rules apply to every agent, not only Claude: dependency limits, the
ffmpeg engine fallback, the `labels.json` contract, and the taxonomy naming rules. Before you
finish, run:

```bash
python3 -m pytest -q tests/
python3 tools/validate.py
```
