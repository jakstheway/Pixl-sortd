# Security

Pixl™-Sortd downloads and opens files from other people (shared links, chat exports, zips), so it
treats every input as hostile:

- **Archives:** zip/tar members are checked against path traversal and absolute paths; tar uses
  Python's `data` filter; symlinks and hardlinks inside archives or copied folders are dropped; an
  archive that would expand past the free disk space is skipped (zip-bomb guard).
- **Media decoding:** every ffmpeg/ffprobe call runs with `-protocol_whitelist file,pipe` and a
  demuxer whitelist, so a crafted file can't make ffmpeg fetch URLs or read other files through
  playlist formats (HLS, concat).
- **Downloads:** only `http(s)` URLs are fetched (redirects included); server-supplied filenames
  are sanitized; external tools get `--` before the URL so a link can't become a flag.
- **No shell:** every subprocess uses an argument list, never `shell=True`.
- **Output safety:** `sort.py` refuses an output folder that is, or contains, your workspace,
  `raw/`, or `analysis/`, and only replaces a folder it created itself.
- **Category names** coming from labels are slugified, so `../` can't escape `SORTED/`.
- **Dependencies:** `npm audit` and `pip-audit` clean at release.

Your footage never leaves your machine; nothing is uploaded anywhere by these scripts.

## Repository protection

`main` is protected: no direct pushes from anyone but the owner, no force-pushes or deletion,
every change comes through a pull request that passes CI and is approved by the code owner
(`.github/CODEOWNERS`). Workflows run with read-only tokens and actions are pinned to commit SHAs.
Dependabot and CodeQL watch dependencies and code.

## Reporting a vulnerability

Please open a private security advisory on GitHub (Security → Report a vulnerability) instead
of a public issue. Include steps to reproduce and a sample file if possible.
