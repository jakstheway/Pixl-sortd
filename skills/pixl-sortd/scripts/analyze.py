#!/usr/bin/env python3
"""Pixl-Sortd analyze: frame-accurate technical pass over every clip, ready for visual sorting.

Usage:
  python analyze.py --workspace ./my-shoot [--transcribe] [--jobs 2] [--sheet-cols 4]

What it does for each video in <workspace>/raw:
  1. Probes it with Remotion's bundled ffprobe (falls back to system ffprobe). Reads the native
     frame rate; if the file doesn't declare one, analysis runs at 24 fps.
  2. Decodes EVERY frame at that native rate (downscaled to 64x36) and computes per-frame
     luma difference + colour-histogram distance -> hard-cut detection, motion energy, exposure.
  3. Splits the clip into shots, grabs 3 keyframes per shot (15% / 50% / 85%), scores sharpness.
  4. Measures audio activity per shot (silencedetect) -> "someone is probably talking" signal.
  5. Optionally transcribes speech (--transcribe, needs faster-whisper).
  6. Builds contact sheets: one overview sheet per 20 clips, and per-clip shot sheets.
Photos get a thumbnail, sharpness/exposure, and land on photo contact sheets.

Outputs (in <workspace>/analysis/):
  pixl_analysis.json   everything above, one record per clip with its shots
  labels.todo.json     the skeleton Claude fills in during visual classification -> labels.json
  sheets/              contact sheets Claude looks at
  keyframes/           individual keyframes (for close inspection of a single shot)
  clips/               per-clip cache so re-runs skip finished files
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixl_common import (  # noqa: E402
    guarded_input, log, media_kind, probe, read_json, require_engine, run_with_fallback, tc, write_json,
)

SMALL_W, SMALL_H = 64, 36
THUMB_W = 320
SHOTS_PER_SHEET = 24
CLIPS_PER_OVERVIEW = 20


# --------------------------------------------------------------------------- frame features
def frame_features(path: Path, fps: float) -> tuple[np.ndarray, np.ndarray, np.ndarray, str]:
    """Decode every frame at native fps. Returns (luma_diff, hist_diff, luma_mean, engine)."""
    frame_bytes = SMALL_W * SMALL_H * 3
    for label, binary in require_engine("ffmpeg"):
        cmd = [binary, "-v", "error", *guarded_input(path), "-an", "-sn",
               "-vf", f"scale={SMALL_W}:{SMALL_H}:flags=area",
               # constant-frame-rate resample at the clip's native fps (24 if undeclared).
               # image2pipe+rawvideo works on Remotion's slim ffmpeg build (no rawvideo muxer / fps filter).
               "-fps_mode", "cfr", "-r", f"{fps:.6f}",
               "-c:v", "rawvideo", "-pix_fmt", "rgb24", "-f", "image2pipe", "-"]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        ld, hd, lm = [], [], []
        prev_l = prev_h = None
        while True:
            buf = proc.stdout.read(frame_bytes * 256)  # type: ignore[union-attr]
            if not buf:
                break
            usable = len(buf) - len(buf) % frame_bytes
            arr = np.frombuffer(buf[:usable], np.uint8).reshape(-1, SMALL_H, SMALL_W, 3)
            luma = (arr[..., 0].astype(np.uint16) * 77 + arr[..., 1].astype(np.uint16) * 150
                    + arr[..., 2].astype(np.uint16) * 29) >> 8
            q = (arr >> 5).astype(np.uint16)  # 8 levels per channel -> 512-bin colour histogram
            idx = (q[..., 0] << 6 | q[..., 1] << 3 | q[..., 2]).reshape(len(arr), -1)
            for i in range(len(arr)):
                l = luma[i].astype(np.int16)
                h = np.bincount(idx[i], minlength=512).astype(np.float32) / idx.shape[1]
                lm.append(float(l.mean()))
                if prev_l is None:
                    ld.append(0.0)
                    hd.append(0.0)
                else:
                    ld.append(float(np.abs(l - prev_l).mean()))
                    hd.append(float(0.5 * np.abs(h - prev_h).sum()))
                prev_l, prev_h = l, h
        proc.wait()
        if proc.returncode == 0 and lm:
            return np.array(ld), np.array(hd), np.array(lm), label
        log(f"  {label} ffmpeg couldn't decode {path.name}, trying next engine")
    return np.zeros(0), np.zeros(0), np.zeros(0), "none"


def detect_cuts(ld: np.ndarray, hd: np.ndarray, fps: float, min_shot_s: float = 0.6) -> list[int]:
    """Frame indices where a new shot starts (always includes 0)."""
    n = len(ld)
    if n == 0:
        return [0]
    score = 0.5 * (ld / 255.0) * 4 + 0.5 * hd  # both roughly 0..1, cuts typically > 0.35
    win = max(3, int(fps))
    cuts = [0]
    min_gap = max(1, int(min_shot_s * fps))
    for i in range(1, n):
        lo = max(0, i - win)
        local = np.median(score[lo:i]) if i > lo else 0.0
        if score[i] > max(0.30, local * 3 + 0.12) and i - cuts[-1] >= min_gap:
            cuts.append(i)
    return cuts


def motion_label(v: float) -> str:
    if v < 1.0:
        return "locked-off"
    if v < 3.5:
        return "subtle"
    if v < 9:
        return "moving"
    return "fast"


def exposure_label(luma: float) -> str:
    if luma < 35:
        return "dark"
    if luma > 215:
        return "blown"
    if luma < 70:
        return "low-key"
    if luma > 185:
        return "bright"
    return "normal"


# --------------------------------------------------------------------------- stills
def grab_frame(path: Path, t: float, out: Path) -> bool:
    out.parent.mkdir(parents=True, exist_ok=True)
    res, _ = run_with_fallback("ffmpeg", [
        "-v", "error", "-y", "-ss", f"{max(0, t):.3f}", *guarded_input(path), "-frames:v", "1",
        "-vf", f"scale='min({THUMB_W * 2},iw)':-2", "-q:v", "3", str(out)])
    return res.returncode == 0 and out.exists()


def sharpness(img: Image.Image) -> float:
    g = np.asarray(ImageOps.grayscale(img).resize((320, max(1, int(320 * img.height / max(1, img.width))))), np.float32)
    lap = g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    return float(lap.var())


def open_image(path: Path, out_jpg: Path) -> Image.Image | None:
    try:
        try:
            import pillow_heif  # type: ignore
            pillow_heif.register_heif_opener()
        except ImportError:
            pass
        img = ImageOps.exif_transpose(Image.open(path))
        img = img.convert("RGB")
        img.thumbnail((THUMB_W * 2, THUMB_W * 2))
        out_jpg.parent.mkdir(parents=True, exist_ok=True)
        img.save(out_jpg, quality=85)
        return img
    except Exception:  # noqa: BLE001
        if grab_frame(path, 0, out_jpg):
            return Image.open(out_jpg).convert("RGB")
    return None


# --------------------------------------------------------------------------- audio
def silence_intervals(path: Path) -> list[tuple[float, float]] | None:
    res, _ = run_with_fallback("ffmpeg", [
        "-v", "info", "-nostats", *guarded_input(path), "-vn", "-sn",
        "-af", "silencedetect=noise=-35dB:d=0.35", "-f", "null", "-"])
    if res.returncode != 0:
        return None
    txt = res.stderr.decode(errors="replace")
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", txt)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", txt)]
    out = []
    for i, s in enumerate(starts):
        out.append((s, ends[i] if i < len(ends) else float("inf")))
    return out


def activity(silences: list[tuple[float, float]] | None, a: float, b: float) -> float | None:
    if silences is None or b <= a:
        return None
    quiet = sum(max(0.0, min(b, e) - max(a, s)) for s, e in silences)
    return round(1 - quiet / (b - a), 2)


def transcribe(path: Path) -> list[dict] | None:
    try:
        from faster_whisper import WhisperModel  # type: ignore
    except ImportError:
        log("  --transcribe needs faster-whisper (pip install faster-whisper); skipping")
        return None
    model = getattr(transcribe, "_model", None) or WhisperModel("small", compute_type="int8")
    transcribe._model = model  # type: ignore[attr-defined]
    segs, _ = model.transcribe(str(path), vad_filter=True)
    return [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()} for s in segs]


# --------------------------------------------------------------------------- per-clip
def analyze_video(cid: str, path: Path, ws: Path, want_transcript: bool) -> dict:
    meta = probe(path)
    rec: dict = {"id": cid, "file": path.name, "kind": "video", "probe": meta, "shots": []}
    if not meta.get("ok"):
        rec["error"] = "unreadable"
        return rec
    fps = meta["fps"]
    ld, hd, lm, engine = frame_features(path, fps)
    rec["decode_engine"] = engine
    n = len(lm)
    rec["frames_analyzed"] = n
    if n == 0:
        rec["error"] = "could not decode frames"
        return rec
    cuts = detect_cuts(ld, hd, fps)
    bounds = cuts + [n]
    sil = silence_intervals(path) if meta.get("has_audio") else None
    kdir = ws / "analysis" / "keyframes" / cid
    for si in range(len(cuts)):
        f0, f1 = bounds[si], bounds[si + 1]
        t0, t1 = f0 / fps, f1 / fps
        inner = ld[f0 + 1:f1] if f1 - f0 > 1 else ld[f0:f1]
        mot = float(inner.mean()) if len(inner) else 0.0
        sid = f"{cid}-S{si + 1:02d}"
        picks = [0.5] if (t1 - t0) < 1.2 else [0.15, 0.5, 0.85]
        kfs, kf_tc = [], []
        sharp = None
        for p in picks:
            t = t0 + (t1 - t0) * p
            out = kdir / f"{sid}_{int(p * 100):02d}.jpg"
            if grab_frame(path, t, out):
                kfs.append(str(out.relative_to(ws)))
                kf_tc.append(tc(t, fps))
                if p == 0.5:
                    sharp = round(sharpness(Image.open(out)), 1)
        rec["shots"].append({
            "id": sid,
            "start": round(t0, 3), "end": round(t1, 3), "duration": round(t1 - t0, 3),
            "start_frame": f0, "end_frame": f1,
            "start_tc": tc(t0, fps), "end_tc": tc(t1, fps),
            "motion": round(mot, 2), "motion_label": motion_label(mot),
            "luma": round(float(lm[f0:f1].mean()), 1), "exposure": exposure_label(float(lm[f0:f1].mean())),
            "sharpness": sharp, "soft_focus": (sharp is not None and sharp < 40),
            "audio_activity": activity(sil, t0, t1),
            "keyframes": kfs, "keyframe_tc": kf_tc,
        })
    if want_transcript and meta.get("has_audio"):
        segs = transcribe(path)
        if segs is not None:
            rec["transcript"] = segs
            for s in rec["shots"]:
                s["speech"] = " ".join(x["text"] for x in segs if x["end"] > s["start"] and x["start"] < s["end"])
    return rec


def analyze_image(cid: str, path: Path, ws: Path) -> dict:
    out = ws / "analysis" / "keyframes" / cid / f"{cid}.jpg"
    img = open_image(path, out)
    rec: dict = {"id": cid, "file": path.name, "kind": "image", "shots": []}
    if img is None:
        rec["error"] = "unreadable (RAW/HEIC without decoder?)"
        return rec
    lum = float(np.asarray(ImageOps.grayscale(img)).mean())
    sharp = round(sharpness(img), 1)
    rec["probe"] = {"ok": True, "width": img.width, "height": img.height,
                    "orientation": "vertical" if img.height > img.width else "horizontal" if img.width > img.height else "square"}
    rec["shots"].append({"id": f"{cid}-S01", "start": 0, "end": 0, "duration": 0, "luma": round(lum, 1),
                         "exposure": exposure_label(lum), "sharpness": sharp, "soft_focus": sharp < 40,
                         "keyframes": [str(out.relative_to(ws))]})
    return rec


# --------------------------------------------------------------------------- contact sheets
def _font(size: int):
    for name in ("DejaVuSans-Bold.ttf", "Arial Bold.ttf", "Arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def make_sheet(items: list[tuple[str, str]], ws: Path, out: Path, cols: int, title: str) -> None:
    """items: [(keyframe_rel_path, caption)]"""
    tw, th = THUMB_W, int(THUMB_W * 9 / 16)
    cap_h, pad, head = 22, 6, 34
    rows = math.ceil(len(items) / cols)
    sheet = Image.new("RGB", (cols * (tw + pad) + pad, head + rows * (th + cap_h + pad) + pad), (18, 18, 20))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 8), title, fill=(255, 214, 10), font=_font(18))
    f = _font(13)
    for i, (rel, cap) in enumerate(items):
        x = pad + (i % cols) * (tw + pad)
        y = head + (i // cols) * (th + cap_h + pad)
        try:
            im = Image.open(ws / rel).convert("RGB")
            im = ImageOps.pad(im, (tw, th), color=(0, 0, 0))
            sheet.paste(im, (x, y))
        except Exception:  # noqa: BLE001
            d.rectangle([x, y, x + tw, y + th], outline=(90, 90, 90))
        d.text((x + 2, y + th + 3), cap[:46], fill=(235, 235, 235), font=f)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=88)


def mid_frame(shot: dict) -> str | None:
    k = shot.get("keyframes") or []
    return k[len(k) // 2] if k else None


def build_sheets(clips: list[dict], ws: Path, cols: int) -> dict:
    sd = ws / "analysis" / "sheets"
    for old in sd.glob("*.jpg"):
        old.unlink()
    result = {"overview": [], "per_clip": {}, "photos": []}
    vids = [c for c in clips if c["kind"] == "video" and c["shots"]]
    pics = [c for c in clips if c["kind"] == "image" and c["shots"]]
    for page in range(0, len(vids), CLIPS_PER_OVERVIEW):
        chunk = vids[page:page + CLIPS_PER_OVERVIEW]
        items = []
        for c in chunk:
            mid = c["shots"][len(c["shots"]) // 2]
            kf = mid_frame(mid)
            if kf:
                items.append((kf, f"{c['id']} {c['probe']['duration']:.0f}s {len(c['shots'])}sh {c['file'][:18]}"))
        out = sd / f"overview_{page // CLIPS_PER_OVERVIEW + 1:03d}.jpg"
        make_sheet(items, ws, out, cols, f"Pixl-Sortd overview {page + 1}-{page + len(chunk)} of {len(vids)} clips")
        result["overview"].append(str(out.relative_to(ws)))
    for c in vids:
        pages = []
        for page in range(0, len(c["shots"]), SHOTS_PER_SHEET):
            chunk = c["shots"][page:page + SHOTS_PER_SHEET]
            items = []
            for s in chunk:
                kfs = s["keyframes"]
                tcs = s.get("keyframe_tc") or [s["start_tc"]] * len(kfs)
                pairs = list(zip(kfs, tcs))
                if len(c["shots"]) > 8 and pairs:
                    pairs = [pairs[len(pairs) // 2]]
                for kf, ktc in pairs:
                    aud = s.get("audio_activity")
                    items.append((kf, f"{s['id'][-3:]} {ktc} {s['duration']:.1f}s {s['motion_label']}"
                                       + (f" a{aud:.1f}" if aud is not None else "")))
            out = sd / f"{c['id']}_{page // SHOTS_PER_SHEET + 1:02d}.jpg"
            make_sheet(items, ws, out, cols if len(items) > 3 else 3, f"{c['id']}  {c['file']}  {c['probe']['fps']}fps")
            pages.append(str(out.relative_to(ws)))
        result["per_clip"][c["id"]] = pages
    for page in range(0, len(pics), CLIPS_PER_OVERVIEW):
        chunk = pics[page:page + CLIPS_PER_OVERVIEW]
        items = [(c["shots"][0]["keyframes"][0], f"{c['id']} {c['file'][:30]}") for c in chunk]
        out = sd / f"photos_{page // CLIPS_PER_OVERVIEW + 1:03d}.jpg"
        make_sheet(items, ws, out, cols, f"Pixl-Sortd photos {page + 1}-{page + len(chunk)} of {len(pics)}")
        result["photos"].append(str(out.relative_to(ws)))
    return result


# --------------------------------------------------------------------------- labels skeleton
def labels_todo(clips: list[dict]) -> dict:
    return {
        "schema": "pixl-sortd/labels@1 (see references/labels-schema.md)",
        "project": {"domain": None, "domains_secondary": [], "summary": None},
        "people": {},
        "new_categories": {},
        "edit_notes": [],
        "clips": {
            c["id"]: {
                "file": c["file"],
                "primary": None,
                "role": None, "shot_size": None, "angle": None, "movement": None,
                "people": [], "talking": None, "quality": [], "tags": [],
                "keep": None, "note": None,
                "shots": {s["id"]: {"category": None, "role": None, "shot_size": None, "angle": None,
                                    "movement": None, "people": [], "talking": None, "quality": [], "note": None}
                          for s in c["shots"]} if c["kind"] == "video" and len(c["shots"]) > 1 else {},
            } for c in clips
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workspace", "-w", required=True, type=Path)
    ap.add_argument("--transcribe", action="store_true", help="speech-to-text with faster-whisper")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--sheet-cols", type=int, default=4)
    ap.add_argument("--force", action="store_true", help="ignore per-clip cache")
    a = ap.parse_args()

    ws = a.workspace.expanduser().resolve()
    raw = ws / "raw"
    files = sorted(p for p in raw.iterdir() if p.is_file() and media_kind(p) in ("video", "image")) if raw.exists() else []
    if not files:
        sys.exit(f"No media in {raw}. Run ingest.py first.")
    ingest = {f["file"]: f for f in read_json(ws / "pixl_ingest.json", {"files": []})["files"]}

    # stable ids: reuse previous assignment so labels survive re-runs
    prev = read_json(ws / "analysis" / "ids.json", {})
    ids: dict[str, str] = {}
    nv = max([int(v[1:]) for v in prev.values() if v.startswith("C")] + [0])
    np_ = max([int(v[1:]) for v in prev.values() if v.startswith("P")] + [0])
    for f in files:
        if f.name in prev:
            ids[f.name] = prev[f.name]
        elif media_kind(f) == "video":
            nv += 1
            ids[f.name] = f"C{nv:04d}"
        else:
            np_ += 1
            ids[f.name] = f"P{np_:04d}"
    write_json(ws / "analysis" / "ids.json", ids)

    cache_dir = ws / "analysis" / "clips"

    def work(f: Path) -> dict:
        cid = ids[f.name]
        cache = cache_dir / f"{cid}.json"
        st = f.stat()
        key = f"{st.st_size}-{int(st.st_mtime)}-{int(a.transcribe)}"
        hit = read_json(cache)
        if hit and hit.get("_key") == key and not a.force:
            return hit
        log(f"{cid} {f.name}")
        rec = analyze_video(cid, f, ws, a.transcribe) if media_kind(f) == "video" else analyze_image(cid, f, ws)
        rec["_key"] = key
        if f.name in ingest:
            rec["origin"] = {k: v for k, v in ingest[f.name].items() if k not in ("file", "kind")}
        write_json(cache, rec)
        return rec

    with ThreadPoolExecutor(max_workers=max(1, a.jobs)) as ex:
        clips = list(ex.map(work, files))

    sheets = build_sheets(clips, ws, a.sheet_cols)
    vids = [c for c in clips if c["kind"] == "video"]
    summary = {
        "clips": len(vids), "photos": len(clips) - len(vids),
        "shots": sum(len(c["shots"]) for c in vids),
        "footage_seconds": round(sum(c.get("probe", {}).get("duration", 0) for c in vids), 1),
        "frames_analyzed": sum(c.get("frames_analyzed", 0) for c in vids),
        "errors": [{"id": c["id"], "file": c["file"], "error": c["error"]} for c in clips if c.get("error")],
    }
    write_json(ws / "analysis" / "pixl_analysis.json", {"summary": summary, "sheets": sheets, "clips": clips})
    todo = ws / "analysis" / "labels.todo.json"
    write_json(todo, labels_todo(clips))
    print(json.dumps(summary, indent=2))
    print(f"\nLook at: {ws / 'analysis' / 'sheets'}\nFill:    {todo}  ->  save as analysis/labels.json")


if __name__ == "__main__":
    main()
