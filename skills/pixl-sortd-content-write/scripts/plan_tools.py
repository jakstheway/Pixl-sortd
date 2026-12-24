"""Shared helpers for pixl-sortd-content-write: load a workspace + edit plan, resolve beats."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ASPECTS = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080), "4:5": (1080, 1350), "4:3": (1440, 1080)}


def load(ws: Path, plan_path: Path) -> tuple[dict, dict, dict]:
    analysis = json.loads((ws / "analysis" / "pixl_analysis.json").read_text(encoding="utf-8"))
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    shots = {}
    for c in analysis["clips"]:
        for s in c["shots"]:
            shots[s["id"]] = {"clip": c, "shot": s}
        shots.setdefault(c["id"], {"clip": c, "shot": c["shots"][0] if c["shots"] else {"start": 0, "end": 0}})
    return analysis, plan, shots


def resolve_beats(ws: Path, plan: dict, shots: dict) -> list[dict]:
    """Each beat -> {file, kind, src_in, src_out, src_fps, shot, caption, purpose}. Seconds are file-absolute."""
    out = []
    for i, b in enumerate(plan.get("beats", [])):
        ref = b.get("shot") or b.get("clip")
        if ref not in shots:
            sys.exit(f"beat {i + 1}: unknown shot/clip id {ref!r}")
        c, s = shots[ref]["clip"], shots[ref]["shot"]
        if c["kind"] == "image":
            src_in, src_out = 0.0, float(b.get("hold", 2.0))
        else:
            src_in = float(b["in"]) if b.get("in") is not None else float(s["start"])
            src_out = float(b["out"]) if b.get("out") is not None else float(s["end"])
        if src_out <= src_in:
            sys.exit(f"beat {i + 1} ({ref}): out <= in")
        out.append({
            "n": i + 1, "ref": ref, "file": ws / "raw" / c["file"], "name": c["file"], "kind": c["kind"],
            "src_in": src_in, "src_out": src_out, "src_fps": (c.get("probe") or {}).get("fps") or 24,
            "caption": b.get("caption") or b.get("on_screen"), "purpose": b.get("purpose", ""),
            "vo": b.get("vo"), "muted": bool(b.get("muted", False)),
        })
    return out
