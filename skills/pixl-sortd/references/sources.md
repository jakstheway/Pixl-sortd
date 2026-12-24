# Sources: what works and what each needs

| Source | Example | How it's fetched | Needs |
|---|---|---|---|
| Local folder / file | `~/Desktop/shoot` | copied into the workspace | – |
| Zip / tar | `shoot.zip` | extracted (nested archives too, max depth 3) | – |
| 7z / rar | `shoot.7z` | 7-Zip / unar, or py7zr for .7z | `7z` or `--full` |
| Google Drive file | `drive.google.com/file/d/…` | gdown | link set to "Anyone with the link" |
| Google Drive folder | `drive.google.com/drive/folders/…` | gdown `--folder` | ≤50 files per folder level, else use Drive's "Download" (zip) or `rclone` |
| MEGA file/folder | `mega.nz/folder/…#key` | `megadl` (megatools) or `mega-get` (MEGAcmd) | `brew/apt install megatools` |
| Dropbox | `dropbox.com/scl/fo/…` | `?dl=1` direct (folders arrive as zip) | – |
| WeTransfer | `we.tl/…` | transferwee | – |
| OneDrive / SharePoint | `1drv.ms/…` | `download=1` direct; else rclone | public link |
| YouTube video / playlist / channel | `youtube.com/playlist?list=…` | yt-dlp (mp4, best quality, metadata json) | rights to the content |
| Vimeo, Instagram, TikTok, Facebook, X, Loom, Reddit… | | yt-dlp | some need cookies: `yt-dlp --cookies-from-browser chrome` |
| WhatsApp chat export | `WhatsApp Chat - Shoot.zip` | extracted, `_chat.txt` parsed → sender + time per file | export **with media** |
| Telegram Desktop export | `ChatExport_2024-05-01/` | `result.json` parsed → sender + time + caption | – |
| Any direct link | `https://…/clip.mp4` | HTTP download | – |
| Google Photos / iCloud shared album | | not automatable anonymously | use the album's "Download all" (zip) and pass the zip |

## WhatsApp tips for users

- **Phone:** open the chat → ⋮ / contact name → *Export chat* → **Attach media** → save to Drive/Files.
  WhatsApp caps exports (roughly 10,000 messages with media) and recompresses video. For full
  quality, ask senders to share originals as *Documents* or via a Drive folder.
- **WhatsApp Desktop / Web:** select messages → download; then pass the folder.
- Batch downloads saved to a folder (e.g. `WhatsApp/Media/WhatsApp Video/`) work as a plain folder.

## Adding a new source (contributors)

1. Add a host match in `classify()` in `scripts/ingest.py`.
2. Write `dl_<name>(url, dest) -> bool` that drops files (or archives) into `dest`.
3. Register it in `DOWNLOADERS`, add a row to this table, and a test in `tests/`.
