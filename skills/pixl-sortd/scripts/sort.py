#!/usr/bin/env python3
"""Pixl-Sortd sort: turn analysis/labels.json into an editor-ready folder tree.

Usage:
  python sort.py --workspace ./my-shoot [--mode link|copy|move] [--split-shots] [--accurate]
                 [--out ./my-shoot/SORTED] [--dry-run]

--mode link     (default) symlinks, so nothing is duplicated; falls back to hardlink, then copy
--mode copy     real copies (use when handing the folder to someone else / uploading)
--mode move     moves the raw files (raw/ ends up empty)
--split-shots   multi-shot clips get cut into one file per shot, each filed by its own category
--accurate      frame-accurate re-encode when splitting (slower). Default is stream copy,
                which snaps to the nearest keyframe.

Writes:
  SORTED/<domain>/<category>/<sub>/C0007_mcu_static_IMG_1234.mov
  SORTED/a-roll/<person>/...        every talking take, per speaker
  SORTED/_selects/  _rejects/  _unsorted/  _photos/
  SORTED/_index/clips.csv, shots.csv, people.md, edit_notes.jsonl, TREE.md
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixl_common import guarded_input, log, read_json, run_with_fallback, slugify, unique_path, write_json  # noqa: E402

SIZE_ABBR = {
    "extreme-wide": "ews", "wide": "ws", "full": "fs", "medium-wide": "mws", "medium": "ms",
    "medium-close": "mcu", "close": "cu", "extreme-close": "ecu", "two-shot": "2s", "group": "grp",
    "over-the-shoulder": "ots", "insert-macro": "macro",
}


def clean_path(cat: str | None) -> str:
    if not cat:
        return "_unsorted"
    parts = [slugify(p, 40) for p in re.split(r"[/>\\]+", cat) if p.strip().strip(".")]
    return "/".join(parts[:4]) or "_unsorted"


def place(src: Path, dest: Path, mode: str, dry: bool) -> Path:
    dest = unique_path(dest)
    if dry:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    if mode == "move":
        shutil.move(str(src), dest)
    elif mode == "copy":
        shutil.copy2(src, dest)
    else:
        try:
            os.symlink(os.path.relpath(src.resolve(), dest.parent.resolve()), dest)
        except OSError:
            try:
                os.link(src, dest)
            except OSError:
                shutil.copy2(src, dest)
    return dest


def cut(src: Path, dest: Path, start: float, end: float, accurate: bool, dry: bool) -> Path:
    dest = unique_path(dest)
    if dry:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    if accurate:
        args = ["-v", "error", "-y", "-ss", f"{start:.3f}", *guarded_input(src), "-t", f"{end - start:.3f}",
                "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-c:a", "aac", "-b:a", "256k", str(dest)]
    else:
        args = ["-v", "error", "-y", "-ss", f"{start:.3f}", *guarded_input(src), "-t", f"{end - start:.3f}",
                "-c", "copy", "-avoid_negative_ts", "make_zero", str(dest)]
    res, _ = run_with_fallback("ffmpeg", args)
    if res.returncode != 0:
        log(f"cut failed for {src.name} {start}-{end}: {res.stderr.decode(errors='replace')[-200:]}")
    return dest


def fname(cid: str, lab: dict, orig: str, suffix: str = "") -> str:
    bits = [cid + suffix]
    if lab.get("shot_size"):
        bits.append(SIZE_ABBR.get(lab["shot_size"], slugify(lab["shot_size"], 8)))
    if lab.get("movement"):
        bits.append(slugify(lab["movement"], 12))
    if lab.get("talking"):
        bits.append("talk")
    return "_".join(bits) + "_" + orig


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workspace", "-w", required=True, type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--mode", choices=["link", "copy", "move"], default="link")
    ap.add_argument("--split-shots", action="store_true")
    ap.add_argument("--accurate", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    ws = a.workspace.expanduser().resolve()
    out = (a.out or ws / "SORTED").resolve()
    analysis = read_json(ws / "analysis" / "pixl_analysis.json")
    labels = read_json(ws / "analysis" / "labels.json")
    if not analysis or not labels:
        sys.exit("Need analysis/pixl_analysis.json and analysis/labels.json (fill labels.todo.json first).")
    raw_dir = (ws / "raw").resolve()
    protected = {Path.home().resolve(), Path("/").resolve(), ws, raw_dir, (ws / "analysis").resolve()}
    if out in protected or out in raw_dir.parents or raw_dir == out or raw_dir.is_relative_to(out):
        sys.exit(f"Refusing to use {out} as the output folder (it would contain or replace your source files).")
    if out.exists() and not a.dry_run:
        if any(out.iterdir()) and not (out / "_index" / "labels.snapshot.json").exists():
            sys.exit(f"{out} exists and is not a previous Pixl-Sortd output; refusing to overwrite.")
        shutil.rmtree(out)

    raw = ws / "raw"
    shots_rows, clip_rows = [], []
    counts: Counter[str] = Counter()
    unknown_ids = [cid for cid in labels.get("clips", {}) if cid not in {c["id"] for c in analysis["clips"]}]
    if unknown_ids:
        log(f"labels.json mentions unknown ids (ignored): {unknown_ids[:10]}")

    for clip in analysis["clips"]:
        cid, src = clip["id"], raw / clip["file"]
        lab = labels.get("clips", {}).get(cid) or {}
        if not src.exists():
            log(f"missing raw file for {cid}: {clip['file']}")
            continue
        is_photo = clip["kind"] == "image"
        keep = lab.get("keep")
        primary = clean_path(lab.get("primary"))
        if clip.get("error"):
            primary = "_unsorted"
        root = out / "_photos" if is_photo and primary not in ("_unsorted",) else out
        shot_labels = lab.get("shots") or {}
        first_shot = (shot_labels.get(clip["shots"][0]["id"]) if clip["shots"] else None) or {}
        clip_lab = {**first_shot, **{k: v for k, v in lab.items() if k in ("role", "shot_size", "angle", "movement", "talking", "people", "quality") and v not in (None, [])}}

        placed: list[str] = []
        if keep is False:
            placed.append(str(place(src, out / "_rejects" / fname(cid, clip_lab, clip["file"]), a.mode, a.dry_run).relative_to(out)))
        elif a.split_shots and len(clip["shots"]) > 1 and shot_labels:
            for s in clip["shots"]:
                sl = shot_labels.get(s["id"]) or {}
                dest_dir = out / clean_path(sl.get("category") or lab.get("primary"))
                if "junk" in (sl.get("quality") or []) or sl.get("category") == "junk":
                    dest_dir = out / "_rejects"
                d = cut(src, dest_dir / fname(cid, sl, Path(clip["file"]).stem + Path(clip["file"]).suffix, "-" + s["id"][-3:]),
                        s["start"], s["end"], a.accurate, a.dry_run)
                placed.append(str(d.relative_to(out)))
                counts[str(dest_dir.relative_to(out))] += 1
        else:
            d = place(src, root / primary / fname(cid, clip_lab, clip["file"]), a.mode if a.mode != "move" else "copy", a.dry_run)
            placed.append(str(d.relative_to(out)))
            counts[str((root / primary).relative_to(out))] += 1

        # a-roll per speaker (any talking shot), selects, all as links/copies of the source
        speakers = set()
        for s in clip["shots"]:
            sl = shot_labels.get(s["id"]) or (clip_lab if len(clip["shots"]) == 1 else {})
            if sl.get("talking"):
                speakers.update(sl.get("people") or lab.get("people") or ["unknown-speaker"])
        if not shot_labels and lab.get("talking"):
            speakers.update(lab.get("people") or ["unknown-speaker"])
        side_mode = "copy" if a.mode == "move" else a.mode
        for p in sorted(speakers):
            d = place(src, out / "a-roll" / slugify(p, 30) / fname(cid, clip_lab, clip["file"]), side_mode, a.dry_run)
            placed.append(str(d.relative_to(out)))
            counts[f"a-roll/{slugify(p, 30)}"] += 1
        tags = set(lab.get("tags") or [])
        for sl in shot_labels.values():
            tags.update(sl.get("quality") or [])
            if sl.get("role"):
                tags.add(sl["role"])
        if keep is not False and ({"hero", "best-take"} & tags):
            d = place(src, out / "_selects" / fname(cid, clip_lab, clip["file"]), side_mode, a.dry_run)
            placed.append(str(d.relative_to(out)))
            counts["_selects"] += 1

        clip_rows.append({
            "id": cid, "file": clip["file"], "kind": clip["kind"], "primary": primary, "keep": keep,
            "duration": clip.get("probe", {}).get("duration"), "fps": clip.get("probe", {}).get("fps"),
            "orientation": clip.get("probe", {}).get("orientation"), "shots": len(clip["shots"]),
            "people": ";".join(lab.get("people") or []), "tags": ";".join(sorted(tags)),
            "sender": (clip.get("origin") or {}).get("chat", {}).get("sender", ""),
            "origin_folder": (clip.get("origin") or {}).get("origin_folder", ""),
            "placed": " | ".join(placed),
        })
        for s in clip["shots"]:
            sl = shot_labels.get(s["id"]) or (clip_lab if len(clip["shots"]) == 1 else {})
            shots_rows.append({
                "shot": s["id"], "file": clip["file"], "in_tc": s.get("start_tc", ""), "out_tc": s.get("end_tc", ""),
                "start": s["start"], "end": s["end"], "duration": s["duration"],
                "category": clean_path(sl.get("category") or lab.get("primary")),
                "role": sl.get("role", ""), "shot_size": sl.get("shot_size", ""), "angle": sl.get("angle", ""),
                "movement": sl.get("movement") or s.get("motion_label", ""),
                "people": ";".join(sl.get("people") or []), "talking": sl.get("talking", ""),
                "quality": ";".join(sl.get("quality") or []), "exposure": s.get("exposure", ""),
                "sharpness": s.get("sharpness", ""), "audio_activity": s.get("audio_activity", ""),
                "speech": (s.get("speech") or "")[:200], "note": sl.get("note") or "",
            })

    idx = out / "_index"
    if a.dry_run:
        print(json.dumps(dict(counts.most_common()), indent=2))
        return
    idx.mkdir(parents=True, exist_ok=True)
    for name, rows in (("clips.csv", clip_rows), ("shots.csv", shots_rows)):
        if rows:
            with open(idx / name, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                w.writeheader()
                w.writerows(rows)
    people = labels.get("people") or {}
    (idx / "people.md").write_text(
        "# People registry\n\n" + "\n".join(f"- **{k}**: {v.get('desc', '') if isinstance(v, dict) else v}"
                                            + (f" (role: {v.get('role')})" if isinstance(v, dict) and v.get("role") else "")
                                            for k, v in people.items()) + "\n", encoding="utf-8")
    notes = labels.get("edit_notes") or []
    with open(idx / "edit_notes.jsonl", "w", encoding="utf-8") as f:
        for n in notes:
            f.write(json.dumps(n, ensure_ascii=False) + "\n")
    tree = ["# Pixl-Sortd output", "", f"{len(clip_rows)} items -> {len(counts)} folders", "", "| folder | items |", "|---|---|"]
    tree += [f"| `{k}/` | {v} |" for k, v in sorted(counts.items())]
    (idx / "TREE.md").write_text("\n".join(tree) + "\n", encoding="utf-8")
    write_json(idx / "labels.snapshot.json", labels)
    print("\n".join(tree))
    print(f"\nSorted into {out}")


if __name__ == "__main__":
    main()
