# Edit plan schema (`edits/<slug>.json`)

```jsonc
{
  "title": "Tony's Pizza – 30s Reel",
  "format": {"aspect": "9:16", "fps": 30, "target_seconds": 30},
  "music": {"bpm": "100-115", "mood": "warm, upbeat", "notes": "drop on beat 4 (cheese pull)"},
  "beats": [
    {"shot": "C0007-S02", "in": 3.10, "out": 4.40, "purpose": "hook",
     "caption": "This pizza takes 72 hours", "vo": null},
    {"shot": "C0003",     "in": 12.0, "out": 16.5, "purpose": "soundbite",
     "caption": null, "vo": null},             // A-roll plays its own audio
    {"shot": "P0004",     "hold": 1.2, "purpose": "proof"},   // stills use hold seconds
    {"shot": "C0011-S01", "purpose": "cta", "caption": "Order link in bio", "muted": true}
  ]
}
```

- `shot` = a shot id (`C0007-S02`) or clip id (`C0007`, `P0004`).
- `in` / `out` = seconds in the **source file**. Omit both to use the whole shot.
- `purpose`: hook · setup · soundbite · cover · process · reveal · proof · payoff · transition · cta · ending
- `caption` = on-screen text burned into the preview. `vo` = narration line (script only).
- `muted: true` drops source audio for that beat in the preview.
