#!/usr/bin/env python3
"""Lint skills: SKILL.md frontmatter and taxonomy slugs."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
errors: list[str] = []

for skill in sorted((ROOT / "skills").iterdir()):
    md = skill / "SKILL.md"
    if not md.exists():
        continue
    text = md.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        errors.append(f"{md}: missing frontmatter")
        continue
    fm = dict(re.findall(r"^(\w+):\s*(.+)$", m.group(1), re.M))
    if fm.get("name") != skill.name:
        errors.append(f"{md}: name '{fm.get('name')}' != folder '{skill.name}'")
    if not re.fullmatch(r"[a-z0-9-]{1,64}", fm.get("name", "")):
        errors.append(f"{md}: name must be lowercase kebab-case")
    if not (20 <= len(fm.get("description", "")) <= 1024):
        errors.append(f"{md}: description must be 20-1024 chars")
    if len(text.splitlines()) > 300:
        errors.append(f"{md}: over 300 lines, move detail into references/")

slug = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
count = 0
for f in sorted((ROOT / "skills" / "pixl-sortd" / "references" / "taxonomy").glob("*.md")):
    if f.name in ("README.md", "universal.md", "general.md"):
        continue
    for ln, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
        m = re.match(r"^- (?:\*\*([^*]+)/\*\*\s*)?(.+)$", line)
        if not m:
            continue
        parts = ([m.group(1)] if m.group(1) else []) + [p.strip() for p in m.group(2).split(",")]
        for p in parts:
            count += 1
            if not slug.match(p):
                errors.append(f"{f.name}:{ln}: bad slug '{p}'")

if errors:
    print("\n".join(errors))
    sys.exit(1)
print(f"ok: skills valid, {count} taxonomy slugs")
