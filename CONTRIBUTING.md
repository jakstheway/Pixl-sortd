# Contributing to Pixl™-Sortd

Thanks for making footage sorting less painful for everyone. Editors, shooters and developers are
all welcome. Most contributions are **just Markdown**.

## Add or extend a category domain

1. Open `skills/pixl-sortd/references/taxonomy/`. Pick the domain file (or copy `general.md` to a
   new `<domain>.md`).
2. Use the format: `- **category/** sub-one, sub-two, sub-three`. Lowercase kebab-case, ASCII.
3. Name things the way an editor searches a bin ("smash-patty-press", not "meat-object").
4. New file? Add a row to the table in `taxonomy/README.md`.
5. Run `python3 tools/validate.py`.

Real-world tip: after sorting a job, look at `labels.json -> new_categories`. Those are categories
Claude had to invent. They make great PRs.

## Add a source (downloader)

See the "Adding a new source" section in `skills/pixl-sortd/references/sources.md`.
Downloaders must not require credentials in code. Use the tool's own auth (cookies, rclone config).

## Add an edit pattern

Append a section to `skills/pixl-sortd-content-write/references/edit-patterns.md`: a domain, then
an ordered beat list. Mention which categories/notes each beat pulls from.

## Code changes

- Run `bash skills/pixl-sortd/scripts/install.sh` then `python3 -m pytest -q tests/`.
- Keep core scripts dependency-light (see `CLAUDE.md`).
- One feature per PR, with a line in `CHANGELOG.md` under *Unreleased*.

## Testing a skill change with real footage

```bash
cp -r skills/* ~/.claude/skills/     # or symlink while developing
claude                               # "sort ~/Desktop/test-footage"
```

Include in your PR what footage type you tested with (no need to upload it).

## Code of conduct

Be kind, be specific, assume good intent. Harassment of any kind gets you removed.
