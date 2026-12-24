# Changelog

## [1.0.0] - 2026-12-21
### Added
- `pixl-sortd` skill: ingest (Drive, MEGA, Dropbox, WeTransfer, OneDrive, yt-dlp sites incl. YouTube
  playlists, WhatsApp/Telegram exports, archives, folders), frame-accurate analysis on Remotion's
  ffmpeg at native fps, contact sheets, labels schema, sorter with link/copy/move and shot splitting.
- Taxonomy: universal editorial layer + 13 domains, 1,500+ categories.
- `pixl-sortd-content-write` sub-skill: edit plans, EDL/CSV export, Remotion RoughCut preview.
- One-command installer (`install.sh` / `install.ps1`), plugin marketplace manifest, tests, CI.
- Security hardening: archive traversal/link/zip-bomb guards, ffmpeg protocol + demuxer whitelists, safe output folders (see SECURITY.md).
