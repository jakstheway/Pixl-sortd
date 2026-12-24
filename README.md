<div align="center">

<img src="assets/logo.svg" alt="Pixl™-Sortd" width="560" />

### Raw footage in. Editor-ready folders out.

**A free, open-source AI skill that watches your footage like an assistant editor and sorts every shot into folders you can edit from.**

[![License: MIT](https://img.shields.io/badge/License-MIT-00FF1A.svg?labelColor=000000)](LICENSE)
[![Agent Skill](https://img.shields.io/badge/Agent-Skill-00FF1A.svg?labelColor=000000)](https://agentskills.io)
[![Works with open models](https://img.shields.io/badge/open--weight-ready-00FF1A.svg?labelColor=000000)](OPEN-MODELS.md)
[![Powered by Remotion](https://img.shields.io/badge/powered%20by-Remotion-00FF1A.svg?labelColor=000000)](https://remotion.dev)
[![Categories](https://img.shields.io/badge/categories-1500%2B-00FF1A.svg?labelColor=000000)](skills/pixl-sortd/references/taxonomy)

[Install](#-install-in-1-minute) · [How to use](#-how-to-use) · [What you get](#-what-you-get) · [Open-weight models](#-open-weight-models--other-agents) · [Contribute](#-contribute)

</div>

---

## What is this?

You have hundreds of clips: a Google Drive folder from a client, a WhatsApp group full of phone
videos, a YouTube playlist. Before anyone can edit, someone has to watch everything and drag it
into folders.

**Pixl™-Sortd does that for you.** Give your AI agent the links. It downloads everything, watches
every clip, and hands back a folder like this:

```text
SORTED/
├── a-roll/
│   ├── person-a/            ← every clip of the owner talking
│   └── person-b/
├── food/pizza/cheese-pull/  ← C0007_cu_slow-motion_IMG_1234.mov
├── food/pizza/oven-pull/
├── restaurant/exterior/storefront/
├── _selects/                ← the best shots
├── _rejects/                ← pocket shots, duplicates
└── _index/                  ← spreadsheets with every shot and its timecode
```

Your original files are never changed.

## ⚡ Install in 1 minute

**Claude Code**

```bash
/plugin marketplace add jakstheway/Pixl-sortd
/plugin install pixl-sortd@pixl-sortd
```

**Any other agent** (Codex, OpenCode, Gemini CLI, Cursor, Cline, Goose…)

```bash
npx skills add jakstheway/Pixl-sortd
```

**Claude.ai / Claude Desktop:** download `pixl-sortd.zip` from [Releases](../../releases) and
upload it in **Settings → Capabilities → Skills**.

That's it. The first time you use it, the skill installs what it needs by itself (Python packages
and [Remotion](https://remotion.dev), which brings its own video engine). You only need
**Python 3.9+** and **Node.js 18+** on your computer.

<details>
<summary>Manual install</summary>

```bash
git clone https://github.com/jakstheway/Pixl-sortd.git
cd Pixl-sortd
bash tools/install_skill.sh                 # Claude Code
bash tools/install_skill.sh --agent codex   # or opencode, gemini, goose, cline, roo, continue, cursor, windsurf
```

Windows: copy `skills/*` into your agent's skills folder and run
`skills\pixl-sortd\scripts\install.ps1`.
</details>

## 🎬 How to use

Just ask your agent in plain words:

| You say | What happens |
|---|---|
| "Sort this footage: `<google drive link>`" | downloads, watches, sorts into folders |
| "Here's the WhatsApp export from the shoot" | also notes who sent each clip |
| "Grab this YouTube playlist and sort the b-roll" | downloads the playlist and sorts it |
| "Separate every bathroom and kitchen by unit" | `real-estate/unit-2b/bathroom/vanity`… |
| "Copy the files, I'm sending the folder to my editor" | real copies instead of shortcuts |
| "C0012 is actually Person B" | fixes it and re-sorts |
| "/pixl-sortd-content-write, make a 30s reel" | hooks, script, cut list, and a preview video |

**Works with footage from:** Google Drive, MEGA, Dropbox, WeTransfer, OneDrive, WhatsApp and
Telegram chat exports, YouTube (videos and playlists), Vimeo, Instagram, TikTok, zip files and
normal folders.

## 📦 What you get

- **Every shot sorted** into 1,500+ categories across 13 areas: food, real estate & rentals,
  weddings & events, people & headshots, travel, products & ads, fashion & beauty, fitness, cars,
  business & podcasts, nature & pets, construction. If your footage needs a new category, it makes one.
- **Talking clips grouped per person** (Person A, Person B…).
- **Every clip labeled like an editor would**: wide / close-up, angle, camera movement, focus
  and exposure problems.
- **Best shots** in `_selects/`, **junk** in `_rejects/`.
- **Spreadsheets** (`_index/shots.csv`) with timecodes for every shot.
- **Edit ideas on demand.** While sorting, it quietly notes good hooks and moments. Ask for
  `/pixl-sortd-content-write` and you get hook ideas, a script, a cut list, a timeline file for
  Premiere or DaVinci Resolve, and a rough-cut preview video.

## 🔍 How it works

```mermaid
flowchart LR
    A[Links, zips, chats, playlists] -->|1 download| B[one folder of clips]
    B -->|2 analyze every frame| C[shots, motion, sound,<br/>contact sheets]
    C -->|3 AI looks at the frames| D[labels]
    D -->|4 sort| E[SORTED folders + spreadsheets]
    D -.->|on request| F[edit plan + preview video]
```

1. **Download.** Everything goes into one folder. Zips get unpacked.
2. **Analyze.** Every frame is checked at the video's own frame rate (24 fps if the file doesn't say)
   to find cuts, camera movement, focus, brightness and whether someone is talking.
3. **Look.** The AI looks at contact sheets (grids of frames) and labels each shot.
4. **Sort.** Files go into folders, with spreadsheets you can open in Excel or Google Sheets.

## 🧠 Open-weight models & other agents

Pixl™-Sortd isn't tied to one AI. It's a standard [Agent Skill](https://agentskills.io): plain
instructions plus Python scripts. It runs with local models (Qwen, Llama, Gemma, DeepSeek,
gpt-oss…) through agents like OpenCode, Goose, Cline or Continue.

Text-only model? `caption.py` lets a small local vision model (via Ollama, LM Studio, vLLM or
llama.cpp) describe each shot, so your main model can sort from text. Your footage stays on your
computer.

**→ Full guide: [OPEN-MODELS.md](OPEN-MODELS.md)**

## 🤝 Contribute

Anyone can fork this repo and send a pull request. The easiest ways to help:

- **Add categories** for your niche: it's one Markdown file in
  [`references/taxonomy/`](skills/pixl-sortd/references/taxonomy).
- **Add a download source**: one function in `ingest.py`.
- **Add an edit pattern** for content-write.

Read [CONTRIBUTING.md](CONTRIBUTING.md) first. Found a security problem? See [SECURITY.md](SECURITY.md).

<details>
<summary>Repo layout</summary>

```text
skills/
├── pixl-sortd/                  ← the main skill
│   ├── SKILL.md
│   ├── scripts/                 ← ingest · analyze · caption · sort · install
│   ├── references/taxonomy/     ← all categories
│   └── remotion/                ← video engine + preview template
└── pixl-sortd-content-write/    ← edit plans, EDL export, preview render
AGENTS.md · CLAUDE.md            ← rules for AI agents working on this repo
OPEN-MODELS.md                   ← guide for open-weight models
```
</details>

## 🛣 Roadmap

- [ ] Face matching for jobs with 10+ people
- [ ] Premiere / Final Cut XML export with markers
- [ ] Google Drive folders with more than 50 files without a zip
- [ ] Sorting audio-only files (music, sound effects, voiceover takes)
- [ ] Spot duplicates across different sources

## ⚖️ License

[MIT](LICENSE) © 2026 Johann K ([@jakstheway](https://github.com/jakstheway)). Free to use, change and share.

Pixl™-Sortd uses [Remotion](https://remotion.dev), which has its own license: free for individuals
and companies of up to 3 people; bigger teams need a [Remotion company license](https://remotion.dev/license).
Only download footage you own or have permission to use.

<div align="center">

**If Pixl™-Sortd saved you a day of sorting footage, give it a ⭐ so other editors can find it.**

</div>
