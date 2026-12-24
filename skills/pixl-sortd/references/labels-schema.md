# labels.json schema (`pixl-sortd/labels@1`)

`analyze.py` writes `analysis/labels.todo.json` with every id pre-filled. Copy it to
`analysis/labels.json` and fill it in. Unknown keys are ignored, so add notes freely.

```jsonc
{
  "project": {
    "domain": "food",                       // main domain from references/taxonomy
    "domains_secondary": ["people"],
    "summary": "Pizza shop promo: kitchen process, owner interview, customers"
  },
  "people": {
    "person-a": {"desc": "man, 40s, white chef coat, grey beard", "role": "chef", "name": null},
    "person-b": {"desc": "woman, 20s, green apron, ponytail", "role": "staff"}
  },
  "new_categories": {
    "food/pizza/burrata-tear": "tearing a burrata over a finished pie"
  },
  "edit_notes": [                           // silent notes, see edit-notes.md
    {"type": "hook", "shots": ["C0007-S02"], "note": "Cheese pull in slow-mo: strongest opener"}
  ],
  "clips": {
    "C0007": {
      "file": "IMG_1234.MOV",
      "primary": "food/pizza/cheese-pull",   // folder path for the whole clip
      "role": "hero",                       // universal role (single-shot clips)
      "shot_size": "close",
      "angle": "eye-level",
      "movement": "slow-motion",
      "people": [],
      "talking": false,
      "quality": ["slow-mo-source"],
      "tags": ["best-take"],                // hero / best-take -> _selects/
      "keep": true,                         // false -> _rejects/, "maybe" stays in tree
      "note": "Hand enters frame at 00:00:01:10",
      "shots": {                            // only present for multi-shot clips
        "C0007-S01": {"category": "food/pizza/oven-pull", "role": "process", "shot_size": "medium",
                       "angle": "eye-level", "movement": "handheld", "people": ["person-a"],
                       "talking": false, "quality": [], "note": null}
      }
    }
  }
}
```

Field values for `role`, `shot_size`, `angle`, `movement`, `quality` come from
`taxonomy/universal.md`. Category paths come from the domain files (or are coined and listed in
`new_categories`).
