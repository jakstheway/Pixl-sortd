<div align="center">

<img src="assets/logo.svg" alt="Pixl™-Sortd" width="560" />

### Raw footage in. Editor-ready folders out.

**An open-source Claude skill that watches your footage like a pro assistant editor and sorts every shot into deep, searchable categories.**

[![License: MIT](https://img.shields.io/badge/License-MIT-FFD60A.svg)](LICENSE)
[![Claude Skill](https://img.shields.io/badge/Claude-Skill-D97757.svg)](https://support.claude.com/en/articles/12512176-what-are-skills)
[![Powered by Remotion](https://img.shields.io/badge/powered%20by-Remotion-0B84F3.svg)](https://remotion.dev)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![Categories](https://img.shields.io/badge/categories-1500%2B-111114.svg)](skills/pixl-sortd/references/taxonomy)

[Quick start](#-quick-start) · [How it works](#-how-it-works) · [Categories](#-1500-categories) · [Content-write](#%EF%B8%8F-pixl-sortd-content-write) · [Contributing](#-contributing)

</div>

---

You get 600 clips in a WhatsApp group, a Google Drive folder from the client and a YouTube playlist
of last year's content. Before anyone can edit, someone has to watch all of it and drag files into
folders. **Pixl™-Sortd does that part.**

```text
"Sort this footage: https://drive.google.com/drive/folders/…  and the WhatsApp export in ~/Downloads"
```

```text
SORTED/
├── a-roll/
│   ├── person-a/            ← every take of the owner talking
│   └── person-b/
├── food/
│   ├── pizza/
│   │   ├── cheese-pull/     C0007_cu_slow-motion_IMG_1234.mov
│   │   ├── dough-stretch/
│   │   └── oven-pull/
│   └── drink/coffee/latte-art/
├── restaurant/
│   ├── exterior/storefront/
│   └── kitchen/open-kitchen/
├── people/emotion/laughter/
├── _selects/                ← hero shots & best takes
├── _rejects/                ← pocket shots, duplicates
├── _photos/…                ← same tree for stills
└── _index/                  ← shots.csv (timecodes), clips.csv, people.md
```

## ✨ Features

- **Pulls from anywhere.** Google Drive, MEGA, Dropbox, WeTransfer, OneDrive, **WhatsApp & Telegram
  chat exports** (knows who sent each clip), **YouTube playlists** + Vimeo/Instagram/TikTok via yt-dlp,
  zips (nested ones too), or plain folders.
- **Frame-accurate analysis with Remotion.** Every frame decoded at the clip's native frame rate
  (24 fps if undeclared) using Remotion's bundled ffmpeg: cut detection, motion, exposure, focus,
  and audio activity per shot.
- **Sorts like an editor, not a classifier.** A-roll per speaker (Person A, Person B…), B-roll,
  establishing, inserts, reactions, transitions, with shot size, angle and camera move on every shot.
- **1,500+ categories across 13 domains.** Food, real estate & rentals, weddings & events, people &
  headshots, travel, products & ads, fashion & beauty, fitness, automotive, business & podcasts,
  nature & pets, construction. And it coins new ones when your footage needs them.
- **Non-destructive.** Symlinks by default, so your originals are never touched. `--mode copy` for a
  portable hand-off folder. `--split-shots` cuts multi-shot clips into one file per shot.
- **Quietly takes edit notes.** While sorting, it logs hooks, soundbites, sequences and missing
  coverage, then stays out of your way until you call **`/pixl-sortd-content-write`**.
- **Exports to your NLE.** CMX3600 EDL for Premiere, Resolve and Avid, plus a Remotion-rendered
  rough-cut preview.

## 🚀 Quick start

### Claude Code (recommended)

```bash
/plugin marketplace add jakstheway/Pixl-sortd
/plugin install pixl-sortd@pixl-sortd
```

That's it. The first time you ask it to sort something, Claude presses the **Remotion install
button** for you: `skills/pixl-sortd/scripts/install.sh` installs the Python deps and Remotion
(with its bundled ffmpeg) inside the skill folder. Ask for "full install" to add transcription,
iPhone HEIC photos and .7z support. Windows uses `install.ps1`.

### Manual install

```bash
git clone https://github.com/jakstheway/Pixl-sortd.git
cp -r pixl-sortd/skills/* ~/.claude/skills/
bash ~/.claude/skills/pixl-sortd/scripts/install.sh
```

### Claude.ai / Claude Desktop

Download `pixl-sortd.zip` from [Releases](../../releases) (or run `tools/package.sh`) and upload it
under **Settings → Capabilities → Skills**. Downloading from links needs network access to be
enabled for code execution.

### Requirements

Python 3.9+, Node.js 18+ (for Remotion). Everything else is installed by `install.sh`.
Optional: `megatools` for MEGA links, 7-Zip for .7z/.rar.

## 🎬 Usage

Just talk to Claude:

| You say | Pixl-Sortd does |
|---|---|
| "Sort this footage: `<drive link>`" | ingest → analyze → sort, with a symlinked tree |
| "Here's the WhatsApp export from the shoot, sort by who's talking" | parses senders, builds A-roll per person |
| "Grab this YouTube playlist and categorize all the B-roll" | yt-dlp the playlist, sort shots |
| "Sort these rental videos, separate every bathroom and kitchen by unit" | `real-estate/unit-x/bathroom/vanity`… |
| "Copy mode please, I'm sending the folder to my editor" | real copies instead of symlinks |
| "C0012 is actually Person B" | fixes the label and re-sorts |
| `/pixl-sortd-content-write` "make a 30s reel" | hooks, cut list, script, EDL, Remotion preview |

Or run the engine yourself:

```bash
S=skills/pixl-sortd/scripts
python3 $S/ingest.py "https://youtube.com/playlist?list=…" ./shoot.zip -w ./pixl-job
python3 $S/analyze.py -w ./pixl-job --transcribe
# Claude (or you) fills analysis/labels.json from the contact sheets
python3 $S/sort.py -w ./pixl-job --split-shots
```

## 🧠 How it works

```mermaid
flowchart LR
    A[Links / zips / chats / playlists] -->|ingest.py| B[raw/ + origin metadata]
    B -->|analyze.py · Remotion ffmpeg · native fps| C[shots, motion, audio,<br/>keyframes, contact sheets]
    C -->|Claude looks like an editor| D[labels.json<br/>+ silent edit notes]
    D -->|sort.py| E[SORTED/ tree + _index]
    D -.->|/pixl-sortd-content-write| F[edit plan · EDL ·<br/>Remotion rough cut]
```

1. **Ingest** flattens every source into `raw/`, extracting zips and keeping where each file came
   from (folder names and chat senders are strong hints).
2. **Analyze** probes each clip, decodes every frame at its native rate, finds the cuts, scores
   motion/exposure/sharpness, measures audio activity, and draws contact sheets: 20 clips per
   overview, one sheet per multi-shot clip.
3. **Look.** Claude reads the sheets with the editorial taxonomy loaded (only the domains that
   matter), builds a people registry, and labels every shot.
4. **Sort** builds the folder tree, A-roll per speaker, selects, rejects, and CSV indexes with
   timecodes you can paste into any NLE.

## 🗂 1,500+ categories

Two layers on every shot:

- **Universal editorial layer**: role (`a-roll`, `b-roll`, `establishing`, `insert`, `reaction`,
  `transition`, `hero`…), shot size (`ews` → `ecu`), angle, camera move, quality flags.
- **Domain layer**: `food/burger/smash-patty-press`, `real-estate/bathroom/rain-shower`,
  `wedding/ceremony/ring-exchange`, `auto/driving/rolling-shot`, `fitness/gym/deadlift`…

Browse them in [`skills/pixl-sortd/references/taxonomy/`](skills/pixl-sortd/references/taxonomy).
Missing your niche? [Add a domain](CONTRIBUTING.md#add-or-extend-a-category-domain). It's just a Markdown file.

## ✍️ pixl-sortd-content-write

A sub-skill that only runs when you call it. It uses the notes Pixl-Sortd quietly took while sorting:

- 3 hook options, story structure and a timecoded cut list
- VO / on-screen text script, music and pacing notes
- Pickup list (shots you're missing) and fix list (stabilize, grade, audio)
- `.edl` for Premiere / Resolve / Avid and a `.cutlist.csv`
- A **Remotion rough-cut preview** rendered straight from the plan (9:16, 16:9, 1:1, 4:5)

```text
/pixl-sortd-content-write  30-second Instagram reel for the pizza shop, punchy, CTA "order online"
```

## 📁 Repo layout

```text
skills/
├── pixl-sortd/
│   ├── SKILL.md                 ← the main skill
│   ├── scripts/                 ← ingest · analyze · sort · install
│   ├── references/
│   │   ├── taxonomy/            ← 13 domain files + universal editorial layer
│   │   ├── editor-eye.md        ← visual cues → labels
│   │   ├── sources.md           ← every supported source
│   │   ├── labels-schema.md
│   │   └── edit-notes.md
│   └── remotion/                ← Remotion engine + RoughCut composition
└── pixl-sortd-content-write/
    ├── SKILL.md
    ├── scripts/                 ← render_preview · export_edl
    └── references/              ← edit patterns, platforms, plan schema
```

## 🤝 Contributing

Pixl-Sortd is built to be extended by editors, not just developers. The easiest contributions:

- **New categories / domains**: edit a Markdown file in `references/taxonomy/`.
- **New sources**: one downloader function in `ingest.py`.
- **New edit patterns**: add a structure to `content-write/references/edit-patterns.md`.

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). Working on the repo with Claude Code? [CLAUDE.md](CLAUDE.md)
has the house rules.

## 🛣 Roadmap

- [ ] Optional face-embedding clustering for 10+ person jobs
- [ ] FCPXML / Premiere XML export with markers per shot
- [ ] Google Drive API mode (no 50-file folder limit)
- [ ] Audio-only sorting (music, SFX, VO takes)
- [ ] Duplicate detection across sources (perceptual hashing)
- [ ] Web gallery view of `SORTED/` (Remotion Player)

## ⚖️ License & credits

[MIT](LICENSE) © 2026 Yusuf ([@jakstheway](https://github.com/jakstheway)).
Pixl™-Sortd uses [Remotion](https://remotion.dev), which has its own license: free for individuals
and companies of up to 3 people; larger teams need a [Remotion company license](https://remotion.dev/license).
Downloads via yt-dlp/gdown are for content you own or are licensed to use.

<div align="center">

**If Pixl™-Sortd saved you a day of logging footage, drop a ⭐. It helps other editors find it.**

</div>
