#!/usr/bin/env python3
"""Export an edit plan as a CMX3600 EDL (Premiere, DaVinci Resolve, Avid, Final Cut via import)
plus a plain CSV cut list.

Usage:
  python export_edl.py --workspace ./my-shoot --plan ./my-shoot/edits/reel-30s.json [--fps 30]

Import in Resolve: File > Import > Timeline > EDL, then point the media pool at <workspace>/raw.
Import in Premiere: File > Import > select the .edl, relink to <workspace>/raw.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plan_tools import load, resolve_beats  # noqa: E402


def tc(frames: int, fps: int) -> str:
    s, f = divmod(frames, fps)
    return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}:{f:02d}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", "-w", required=True, type=Path)
    ap.add_argument("--plan", "-p", required=True, type=Path)
    ap.add_argument("--fps", type=int)
    a = ap.parse_args()
    ws = a.workspace.expanduser().resolve()
    _, plan, shots = load(ws, a.plan)
    beats = resolve_beats(ws, plan, shots)
    fps = a.fps or round(float((plan.get("format") or {}).get("fps") or 30))
    title = (plan.get("title") or a.plan.stem)[:60]
    lines = [f"TITLE: {title}", "FCM: NON-DROP FRAME", ""]
    rec = 3600 * fps  # timeline starts at 01:00:00:00
    rows = []
    for b in beats:
        sin, sout = round(b["src_in"] * fps), round(b["src_out"] * fps)
        dur = sout - sin
        reel = (Path(b["name"]).stem.replace(" ", "_")[:8] or "AX").upper()
        lines.append(f"{b['n']:03d}  {reel:<8} AA/V  C        {tc(sin, fps)} {tc(sout, fps)} {tc(rec, fps)} {tc(rec + dur, fps)}")
        lines.append(f"* FROM CLIP NAME: {b['name']}")
        if b["caption"]:
            lines.append(f"* COMMENT: {b['caption'][:120]}")
        lines.append("")
        rows.append({"#": b["n"], "shot": b["ref"], "file": b["name"], "src_in": tc(sin, fps), "src_out": tc(sout, fps),
                     "rec_in": tc(rec, fps), "rec_out": tc(rec + dur, fps), "seconds": round(dur / fps, 2),
                     "purpose": b["purpose"], "caption": b["caption"] or "", "vo": b["vo"] or ""})
        rec += dur
    edl = a.plan.with_suffix(".edl")
    edl.write_text("\n".join(lines), encoding="utf-8")
    with open(a.plan.with_suffix(".cutlist.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"EDL: {edl}\nCut list: {a.plan.with_suffix('.cutlist.csv')}\nRuntime: {(rec - 3600 * fps) / fps:.1f}s")


if __name__ == "__main__":
    main()
