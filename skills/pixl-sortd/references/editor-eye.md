# The editor's eye: how to classify fast and right

## Order of questions for every shot
1. **Is it usable?** Junk, accidental, duplicate → `keep: false`. Soft but unique → keep, flag.
2. **Is someone talking to us or to an interviewer?** → A-roll. Note who and roughly what.
3. **What is it of?** → domain category, as deep as the taxonomy goes.
4. **How was it shot?** → shot size, angle, movement. These decide *where* in an edit it can go.
5. **Is it special?** → hero, best-take, transition candidate, reveal, reaction.

## Visual cues → labels

| You see | Label it |
|---|---|
| Face fills 40–70% of height, eyes near top third, steady, mouth moving, audio_activity ≥0.4 | `talking-head` / `a-roll`, `medium-close` |
| Eyeline off-lens to one side, consistent across takes | `interview` |
| Looking into lens, phone-held, arm visible | `piece-to-camera` + `selfie` angle |
| Same framing repeated 3+ times in a row | multiple takes → mark the cleanest `best-take`, others `near-duplicate` |
| Wide exterior or skyline at start of a sequence | `establishing` |
| Hands doing something in close-up | `insert` or `process` |
| Top-down, table fills frame | `overhead` angle, often `flat-lay` |
| Very smooth float with parallax | `gimbal-glide`; very high & smooth → `drone-fly` |
| motion_label `fast` + horizontal blur | `whip` → `transition` candidate |
| Clip ≥50 fps source | `slow-mo-source` (cuts beautifully at 40–50% speed) |
| exposure `dark` / `blown` | `underexposed` / `overexposed` |
| soft_focus true on all keyframes | `soft-focus`, or `missed-focus` if the subject is sharp-able |
| Ground, pocket, lens cap, <0.5 s | `junk` |
| Vertical frame | tag `vertical` (Reels/TikTok-ready) |

## People: Person A vs Person B
- Match by face shape, hair, skin tone, build, glasses, beard. Clothing helps within one day only.
- In a two-person interview, the person framed left is not always A; decide once, stay consistent.
- Mouth moving + audio but two people in frame → mark the one whose mouth moves; `two-shot`.
- Group/crowd faces you won't see again → don't register them; use `crowd`.

## Domain hints from metadata
- `origin_folder` like `Unit 4B/Bath` → use it. Shooters often pre-sort by location.
- WhatsApp `sender` → a field shooter; their clips often share a location/time.
- yt-dlp `web.title` / `description` → topic hints for YouTube sources.
- `creation_time` clustering → same scene/location.

## Speed rules for big jobs (500+ clips)
- First pass: overview sheets only, assign `primary` + `keep` for every clip.
- Second pass: per-clip sheets only for multi-shot clips, A-roll, and anything you flagged `maybe`.
- Don't open single keyframes unless two categories are genuinely close.
