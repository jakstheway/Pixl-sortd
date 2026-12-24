---
name: pixl-sortd-content-write
description: Turns footage already sorted by Pixl-Sortd into edit plans. Produces hooks, story structure, a timecoded shot-by-shot cut list, captions and voiceover script, a pickup-shot list, an EDL for Premiere/Resolve, and a Remotion rough-cut preview video. Use only when the user invokes pixl-sortd-content-write (or /pixl-sortd-content-write), or explicitly asks for edit suggestions, a cut plan, a script, or a rough cut from a Pixl-Sortd workspace.
---

# Pixl™-Sortd · content-write

You are the editor/producer now. Pixl-Sortd already watched and logged everything. Use its work,
don't redo it.

Paths: `SKILL_DIR` = this folder. The engine lives in the sibling skill `../pixl-sortd/`.

## 1. Load what the sort produced

From the workspace (`<ws>`, ask if unclear; it's the folder containing `analysis/` and `SORTED/`):
- `analysis/labels.json`: categories, people, roles, **`edit_notes`** (the silent notes logged
  during sorting: hooks, soundbites, sequences, gaps). This is your starting material.
- `analysis/pixl_analysis.json`: shot timings, fps, motion, audio activity, transcripts.
- `SORTED/_index/shots.csv`: the quickest overview.
- Look at contact sheets in `analysis/sheets/` for any shot you plan to use as a hook or hero.

If `labels.json` doesn't exist, the footage hasn't been sorted: run the `pixl-sortd` skill first.

## 2. Brief (one message, only what's missing)

Goal (ad, reel, YouTube video, listing tour, highlight film, recap), platform + aspect
(9:16 / 16:9 / 1:1 / 4:5), target length, audience, tone, must-include shots or lines, CTA.
If the user just says "go", infer from the domain and make 2 versions: a 9:16 ≤30 s social cut
and a 16:9 60–90 s cut.

Read `references/edit-patterns.md` (structures by domain) and `references/platforms.md`.

## 3. Write the edit plan

For each version create `<ws>/edits/<slug>.json` following `references/edit-plan-schema.md`
(beats with shot ids, in/out seconds, purpose, on-screen text, VO). Rules:
- Open on the strongest `hook` note. First 1.5 s must show the subject, not a logo.
- Respect shot boundaries from the analysis; trim inside them. Use source `in`/`out` seconds.
- Pace: 0.6–1.5 s per B-roll beat for social, 2–4 s for 16:9 narrative; A-roll stays as long as the
  line needs. Use `slow-mo-source` shots for hero beats.
- Cover A-roll cuts with B-roll from `cover` notes; never jump-cut the same framing without cover.
- Close on an `ending` note or the CTA.

Then a human-readable doc `<ws>/edits/<slug>.md`:
1. **3 hook options** (visual + on-screen text + first spoken line)
2. **Structure**: beats with purpose
3. **Cut list**: table of # · shot id · in–out timecode · what's on screen · text/VO
4. **Script**: VO / on-screen text, timed
5. **Music & pace**: BPM range, where the drops/cuts land
6. **Pickups**: shots that would make it better (from `gap` notes)
7. **Fixes**: stabilize, grade, audio, reframe (from `fix` notes)

## 4. Export & preview

```bash
python3 SKILL_DIR/scripts/export_edl.py --workspace <ws> --plan <ws>/edits/<slug>.json
python3 SKILL_DIR/scripts/render_preview.py --workspace <ws> --plan <ws>/edits/<slug>.json
```

- `.edl` imports into Premiere / Resolve / Avid (relink to `<ws>/raw`); `.cutlist.csv` for anyone.
- The Remotion preview renders a labeled, captioned rough cut (`<slug>.preview.mp4`, half-res by
  default; `--scale 1 --no-labels` for a clean full-res draft). First render downloads Remotion's
  headless browser once; pass `--browser /path/to/chrome` to use an installed Chrome instead.
- To tweak visually: `cd ../pixl-sortd/remotion && npx remotion studio` opens the RoughCut
  composition in the browser.

## 5. Reply

Lead with the hook options and the preview path. Keep the rest in the .md file and link it.
Offer one next step (e.g. "want a 15 s cutdown or a version for YouTube?").
