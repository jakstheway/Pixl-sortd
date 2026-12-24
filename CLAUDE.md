# CLAUDE.md: working on the Pixl™-Sortd repo

This repo IS a pair of Claude skills. When you change it, you're changing how Claude behaves for
every user, so keep instructions precise and scripts boring and reliable.

## Map
- `skills/pixl-sortd/SKILL.md`: main workflow (ingest → analyze → look → label → sort → report).
- `skills/pixl-sortd/scripts/`: `pixl_common.py` (engine resolution, probe), `ingest.py`,
  `analyze.py`, `sort.py`, `install.sh` / `install.ps1`.
- `skills/pixl-sortd/references/taxonomy/`: categories. `README.md` there is the index + naming rules.
- `skills/pixl-sortd/remotion/`: Remotion project. Provides ffmpeg/ffprobe for analysis and the
  `RoughCut` composition used by content-write.
- `skills/pixl-sortd-content-write/`: sub-skill, only runs when invoked.
- `tests/test_pipeline.py`: end-to-end smoke test on synthetic clips.
- `.claude-plugin/marketplace.json`: plugin marketplace manifest (keep skill paths in sync).

## Commands
```bash
bash skills/pixl-sortd/scripts/install.sh      # deps + Remotion
python3 -m pytest -q tests/                    # must pass before any PR
python3 tools/validate.py                      # frontmatter + taxonomy lint
bash tools/package.sh                          # dist/*.zip for claude.ai upload
```

## Rules
- **Python stdlib + numpy + Pillow only** in core scripts. Anything else (yt-dlp, gdown,
  faster-whisper…) is optional, imported lazily, with a clear install hint when missing.
- **Never break the engine fallback**: Remotion ffmpeg first, system ffmpeg second. Remotion's
  ffmpeg is a slim build: no `rawvideo` muxer and no `fps` filter. Use `-f image2pipe -c:v rawvideo`
  and `-fps_mode cfr -r <fps>` (see `analyze.frame_features`).
- Frame rate: native rate from the stream; 24 fps when undeclared (`DEFAULT_FPS`).
- Ids (`C0001`, `P0001`, `C0001-S02`) must stay stable across re-runs; `analysis/ids.json` holds them.
- `labels.json` is the contract between Claude and `sort.py`. Changing fields means updating
  `references/labels-schema.md`, `analyze.labels_todo`, `sort.py`, and the test together.
- SKILL.md files: keep under ~250 lines; push detail into `references/` (progressive disclosure).
  `description` frontmatter ≤ 1024 chars and must say *when* to trigger.
- Taxonomy slugs: lowercase kebab-case ASCII, max 4 levels. Run `tools/validate.py`.
- Never commit footage, workspaces (`pixl-*/`), `node_modules/` or `.pixl-ready`.
- Edit notes stay silent in the main skill. Only content-write surfaces them.
