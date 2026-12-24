# Silent edit notes

Written into `labels.json -> edit_notes` while sorting. Never presented unless
`pixl-sortd-content-write` is invoked. One note = one idea an editor would scribble on a log sheet.

```json
{"type": "hook", "shots": ["C0007-S02"], "note": "Cheese pull, slow-mo: strongest opener", "strength": 5}
```

| type | when to write one |
|---|---|
| `hook` | a frame/moment that would stop a scroll in the first 1–2 s |
| `soundbite` | a line worth building around (needs `--transcribe` or visible delivery); include `tc` |
| `sequence` | 3+ shots that cut together naturally (wide → medium → close of the same action) |
| `match-cut` | two shots with matching shape/motion/colour across locations |
| `transition` | whip, wipe, door, hand-over-lens moments |
| `cover` | B-roll that illustrates something said in A-roll (link both shot ids) |
| `reveal` | a move that unveils a space/product: good for chapter starts |
| `ending` | natural closers: walk-away, door close, sunset, smile to camera |
| `gap` | missing coverage an editor will want (no establishing shot, no close-ups of X) |
| `fix` | needs stabilization, grade, audio cleanup, reframing for vertical |

`strength` 1–5 is optional. Keep notes short and specific. Write them as you go; don't do a
separate pass.
