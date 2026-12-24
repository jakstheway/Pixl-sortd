#!/usr/bin/env python3
"""Render a rough-cut preview of an edit plan with Remotion.

Usage:
  python render_preview.py --workspace ./my-shoot --plan ./my-shoot/edits/reel-30s.json \
      [--out ./my-shoot/edits/reel-30s.preview.mp4] [--scale 0.5] [--no-labels]

Needs the Remotion engine installed (skills/pixl-sortd/scripts/install.sh).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plan_tools import ASPECTS, load, resolve_beats  # noqa: E402

ENGINE = Path(__file__).resolve().parents[2] / "pixl-sortd" / "remotion"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", "-w", required=True, type=Path)
    ap.add_argument("--plan", "-p", required=True, type=Path)
    ap.add_argument("--out", "-o", type=Path)
    ap.add_argument("--scale", type=float, default=0.5, help="render scale, 1.0 = full resolution")
    ap.add_argument("--no-labels", action="store_true")
    ap.add_argument("--browser", default=os.environ.get("PIXL_BROWSER"),
                    help="path to a Chrome/Chromium binary (skips Remotion's one-time headless-shell download)")
    a = ap.parse_args()

    if not (ENGINE / "node_modules" / "remotion").exists():
        sys.exit(f"Remotion engine not installed. Run: bash {ENGINE.parent / 'scripts' / 'install.sh'}")
    ws = a.workspace.expanduser().resolve()
    _, plan, shots = load(ws, a.plan)
    beats = resolve_beats(ws, plan, shots)
    fmt = plan.get("format") or {}
    w, h = ASPECTS.get(fmt.get("aspect", "16:9"), ASPECTS["16:9"])
    fps = float(fmt.get("fps") or 30)

    pub = ENGINE / "public" / "pixl"
    shutil.rmtree(pub, ignore_errors=True)
    pub.mkdir(parents=True)
    segments = []
    for b in beats:
        link = pub / f"{b['n']:03d}_{b['ref']}{b['file'].suffix.lower()}"
        try:
            os.link(b["file"], link)
        except OSError:
            shutil.copy2(b["file"], link)
        segments.append({
            "src": f"pixl/{link.name}", "kind": b["kind"],
            "trimBefore": round(b["src_in"] * fps),
            "durationInFrames": max(1, round((b["src_out"] - b["src_in"]) * fps)),
            "label": f"{b['ref']} {b['purpose']}".strip(), "caption": b["caption"], "muted": b["muted"],
        })
    props = {"fps": fps, "width": w, "height": h, "showLabels": not a.no_labels,
             "title": plan.get("title"), "segments": segments}
    props_path = ENGINE / "preview.props.json"
    props_path.write_text(json.dumps(props), encoding="utf-8")
    out = (a.out or a.plan.with_suffix(".preview.mp4")).resolve()
    npx = shutil.which("npx")  # resolves npx.cmd on Windows, so no shell is needed
    if not npx:
        sys.exit("npx not found: install Node.js 18+ (https://nodejs.org)")
    cmd = [npx, "remotion", "render", "src/index.ts", "RoughCut", str(out),
           f"--props={props_path}", f"--scale={a.scale}", "--log=error"]
    if a.browser:
        cmd.append(f"--browser-executable={a.browser}")
    print("$ " + " ".join(cmd), file=sys.stderr)
    r = subprocess.run(cmd, cwd=ENGINE)  # noqa: S603 (fixed argv, no shell)
    shutil.rmtree(pub, ignore_errors=True)
    if r.returncode:
        sys.exit(r.returncode)
    total = sum(s["durationInFrames"] for s in segments) / fps
    print(f"Preview: {out}  ({len(segments)} beats, {total:.1f}s, {w}x{h} @ {a.scale}x)")


if __name__ == "__main__":
    main()
