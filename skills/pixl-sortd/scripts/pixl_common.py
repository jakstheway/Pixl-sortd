"""Shared helpers for Pixl-Sortd scripts.

Engine resolution order for ffmpeg / ffprobe:
  1. $PIXL_FFMPEG / $PIXL_FFPROBE (explicit override)
  2. Remotion's bundled binaries in skills/pixl-sortd/remotion/node_modules/@remotion/compositor-*/
  3. System ffmpeg / ffprobe on PATH

Remotion's binaries decode H.264, H.265, VP8, VP9, ProRes and AV1-free web formats. Anything else
(old MPEG-4 Part 2 phone clips, HEIC photos, etc.) automatically falls back to the system build.
"""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
REMOTION_DIR = SKILL_DIR / "remotion"
DEFAULT_FPS = 24.0
STANDARD_FPS = (23.976, 24.0, 25.0, 29.97, 30.0, 48.0, 50.0, 59.94, 60.0, 100.0, 119.88, 120.0, 240.0)

VIDEO_EXTS = {
    ".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi", ".mts", ".m2ts", ".mxf",
    ".3gp", ".wmv", ".flv", ".mpg", ".mpeg", ".ts", ".dv", ".insv", ".lrv",
}
IMAGE_EXTS = {
    ".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".tif", ".tiff",
    ".bmp", ".gif", ".dng", ".cr2", ".cr3", ".nef", ".arw", ".raf", ".orf", ".rw2",
}
AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".aif", ".aiff"}
ARCHIVE_EXTS = {".zip", ".tar", ".tgz", ".gz", ".bz2", ".xz", ".7z", ".rar"}


# Untrusted media hardening, applied before every "-i": local files only (no http/ftp/etc. that
# a crafted playlist or reference movie could reach for) and only real media demuxers
# (no hls / concat / other playlist formats that can pull in other files).
SAFE_DEMUXERS = ",".join([
    "mov", "mp4", "m4a", "3gp", "3g2", "mj2", "matroska", "webm", "avi", "mpegts", "mpegtsraw", "mpeg",
    "mpegvideo", "mxf", "flv", "live_flv", "asf", "dv", "h264", "hevc", "m4v", "ivf", "obu", "av1", "rm",
    "nut", "wtv", "mjpeg", "image2", "jpeg_pipe", "png_pipe", "webp_pipe", "bmp_pipe", "tiff_pipe",
    "gif", "gif_pipe", "jpegxl_pipe", "dng_pipe", "heif", "mp3", "wav", "w64", "aac", "ac3", "eac3",
    "flac", "ogg", "aiff", "caf", "amr", "amrnb", "amrwb", "ape", "wv", "dts", "truehd",
])


def guarded_input(path) -> list[str]:
    return ["-protocol_whitelist", "file,pipe", "-format_whitelist", SAFE_DEMUXERS, "-i", str(path)]


def log(msg: str) -> None:
    print(f"[pixl] {msg}", file=sys.stderr, flush=True)


def media_kind(path: Path) -> str | None:
    ext = path.suffix.lower()
    if ext in VIDEO_EXTS:
        return "video"
    if ext in IMAGE_EXTS:
        return "image"
    if ext in AUDIO_EXTS:
        return "audio"
    return None


_RUNNABLE: dict[str, bool] = {}


def _runnable(binary: str) -> bool:
    if binary not in _RUNNABLE:
        try:
            _RUNNABLE[binary] = subprocess.run([binary, "-version"], capture_output=True, timeout=20).returncode == 0
        except (OSError, subprocess.SubprocessError):
            _RUNNABLE[binary] = False
    return _RUNNABLE[binary]


def _remotion_binary(name: str) -> str | None:
    """Remotion installs one compositor package per platform (gnu, musl, darwin, win32...).
    npm may leave several on disk; return the first one that actually runs here."""
    exe = name + (".exe" if os.name == "nt" else "")
    hits = sorted(glob.glob(str(REMOTION_DIR / "node_modules" / "@remotion" / "compositor-*" / exe)),
                  key=lambda h: ("musl" in h, h))  # prefer glibc builds over musl on Linux
    return next((h for h in hits if _runnable(h)), None)


def engines(tool: str) -> list[tuple[str, str]]:
    """Return [(label, path)] candidates for 'ffmpeg' or 'ffprobe', best first."""
    out: list[tuple[str, str]] = []
    env = os.environ.get(f"PIXL_{tool.upper()}")
    if env:
        out.append(("env", env))
    rem = _remotion_binary(tool)
    if rem:
        out.append(("remotion", rem))
    sysbin = shutil.which(tool)
    if sysbin:
        out.append(("system", sysbin))
    return out


def require_engine(tool: str) -> list[tuple[str, str]]:
    found = engines(tool)
    if not found:
        log(f"No {tool} found. Run scripts/install.sh (installs Remotion, which bundles {tool}).")
        sys.exit(2)
    return found


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, **kw)


def run_with_fallback(tool: str, args: list[str], **kw) -> tuple[subprocess.CompletedProcess, str]:
    """Run ffmpeg/ffprobe with each engine until one succeeds. Returns (result, engine_label)."""
    last = None
    label = "none"
    for label, binary in require_engine(tool):
        last = run([binary, *args], **kw)
        if last.returncode == 0:
            return last, label
    return last, label  # type: ignore[return-value]


def parse_rate(rate: str | None) -> float | None:
    if not rate or rate in ("0/0", "0"):
        return None
    try:
        if "/" in rate:
            n, d = rate.split("/")
            return float(n) / float(d) if float(d) else None
        return float(rate)
    except ValueError:
        return None


def probe(path: Path) -> dict:
    """ffprobe a file and return a normalized metadata dict."""
    res, engine = run_with_fallback(
        "ffprobe",
        ["-v", "error", "-print_format", "json", "-show_format", "-show_streams",
         "-protocol_whitelist", "file,pipe", "-format_whitelist", SAFE_DEMUXERS, str(path)],
    )
    if res.returncode != 0:
        return {"ok": False, "error": res.stderr.decode(errors="replace")[-400:]}
    data = json.loads(res.stdout or b"{}")
    streams = data.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), None)
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fmt = data.get("format", {})
    fps = None
    fps_source = "default"
    if v:
        avg, base = parse_rate(v.get("avg_frame_rate")), parse_rate(v.get("r_frame_rate"))
        # r_frame_rate is the declared/base rate; avg drifts on concatenated or VFR files
        fps = base if (base and avg and abs(avg - base) / base < 0.02) else (avg or base)
        if fps and 1 <= fps <= 1000:
            fps_source = "stream"
            # snap jittery averages (concatenated / phone VFR clips) to the nearest standard rate
            nearest = min(STANDARD_FPS, key=lambda std: abs(fps - std))
            if abs(fps - nearest) / nearest < 0.015:
                fps = nearest
        else:
            fps = None
    if fps is None:
        fps = DEFAULT_FPS
    rotation = 0
    if v:
        for sd in v.get("side_data_list", []) or []:
            if "rotation" in sd:
                rotation = int(sd["rotation"])
        rotation = int((v.get("tags") or {}).get("rotate", rotation))
    w, h = (v or {}).get("width"), (v or {}).get("height")
    if w and h and abs(rotation) in (90, 270):
        w, h = h, w
    duration = float(fmt.get("duration") or (v or {}).get("duration") or 0)
    tags = {k.lower(): val for k, val in (fmt.get("tags") or {}).items()}
    return {
        "ok": True,
        "engine": engine,
        "codec": (v or {}).get("codec_name"),
        "width": w,
        "height": h,
        "orientation": ("vertical" if (w and h and h > w) else "horizontal" if (w and h and w > h) else "square"),
        "rotation": rotation,
        "fps": round(fps, 3),
        "fps_source": fps_source,
        "duration": round(duration, 3),
        "frames_estimate": int(duration * fps) if duration else None,
        "has_audio": a is not None,
        "audio_codec": (a or {}).get("codec_name"),
        "creation_time": tags.get("creation_time") or tags.get("com.apple.quicktime.creationdate"),
        "device": tags.get("com.apple.quicktime.model") or tags.get("model"),
        "size_bytes": int(fmt.get("size") or 0),
    }


def slugify(text: str, maxlen: int = 60) -> str:
    text = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE).strip().lower()
    text = re.sub(r"[\s_-]+", "-", text)
    return text[:maxlen].strip("-") or "item"


def unique_path(dest: Path) -> Path:
    if not dest.exists():
        return dest
    stem, suf = dest.stem, dest.suffix
    i = 2
    while True:
        cand = dest.with_name(f"{stem}__{i}{suf}")
        if not cand.exists():
            return cand
        i += 1


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def read_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def tc(seconds: float, fps: float) -> str:
    """Seconds -> HH:MM:SS:FF timecode."""
    fps_i = max(1, round(fps))
    total = int(round(seconds * fps_i))
    ff = total % fps_i
    s = total // fps_i
    return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}:{ff:02d}"
