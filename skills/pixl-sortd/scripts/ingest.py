#!/usr/bin/env python3
"""Pixl-Sortd ingest: pull footage from anywhere into one flat, analyzable folder.

Usage:
  python ingest.py <source> [<source> ...] --workspace ./my-shoot [--keep-downloads]

A <source> can be:
  - a local folder, file, or archive (.zip .tar .tgz .7z .rar)
  - Google Drive file or folder link            (gdown)
  - MEGA file or folder link                    (megatools: megadl)
  - Dropbox file or folder link                 (direct, folders arrive as .zip)
  - WeTransfer link (we.tl / wetransfer.com)    (transferwee)
  - OneDrive / SharePoint share link            (direct download=1, else rclone hint)
  - YouTube video or playlist, Vimeo, Instagram, TikTok, Facebook, X ... (yt-dlp)
  - any direct https link to a file or zip
  - a WhatsApp "Export chat > Attach media" zip or folder
  - a Telegram Desktop chat export folder (ChatExport_*/result.json)

Output:
  <workspace>/raw/               every photo/video/audio file, flat, collision-safe names
  <workspace>/pixl_ingest.json   one entry per file: origin, source URL, original folder path,
                                 and (for chat exports) sender + sent time
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixl_common import (  # noqa: E402
    ARCHIVE_EXTS, log, media_kind, read_json, slugify, unique_path, write_json,
)

UA = "Mozilla/5.0 (pixl-sortd ingest)"


# --------------------------------------------------------------------------- source detection
def _host_is(host: str, *domains: str) -> bool:
    """True if host is one of domains or a subdomain of one (no substring tricks)."""
    return any(host == d or host.endswith("." + d) for d in domains)


def classify(src: str) -> str:
    if not re.match(r"^https?://", src, re.I):
        return "local"
    host = (urllib.parse.urlparse(src).hostname or "").lower().rstrip(".")
    if _host_is(host, "drive.google.com", "docs.google.com", "drive.usercontent.google.com"):
        return "gdrive"
    if _host_is(host, "photos.google.com", "photos.app.goo.gl"):
        return "gphotos"
    if _host_is(host, "mega.nz", "mega.co.nz", "mega.io"):
        return "mega"
    if _host_is(host, "dropbox.com", "dropboxusercontent.com", "db.tt"):
        return "dropbox"
    if _host_is(host, "we.tl", "wetransfer.com"):
        return "wetransfer"
    if _host_is(host, "1drv.ms", "onedrive.live.com", "onedrive.com", "sharepoint.com"):
        return "onedrive"
    if _host_is(host, "icloud.com"):
        return "icloud"
    ytdlp_hosts = (
        "youtube.com", "youtu.be", "vimeo.com", "instagram.com", "tiktok.com",
        "facebook.com", "fb.watch", "x.com", "twitter.com", "twitch.tv", "dailymotion.com",
        "streamable.com", "loom.com", "reddit.com",
    )
    if _host_is(host, *ytdlp_hosts):
        return "ytdlp"
    return "direct"


def have_module(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def run_cli(cmd: list[str], cwd: Path | None = None) -> bool:
    log("$ " + " ".join(cmd))
    res = subprocess.run(cmd, cwd=cwd)
    return res.returncode == 0


# --------------------------------------------------------------------------- downloaders
def _safe_name(name: str) -> str:
    name = Path(name.replace("\\", "/")).name.strip().lstrip(".-")
    name = re.sub(r"[\x00-\x1f<>:\"|?*]", "_", name)
    return name[:180] or "download.bin"


def dl_direct(url: str, dest: Path) -> bool:
    if urllib.parse.urlparse(url).scheme not in ("http", "https"):
        log(f"refusing non-http(s) url: {url}")
        return False
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:  # noqa: S310 (scheme checked above)
            if urllib.parse.urlparse(r.geturl()).scheme not in ("http", "https"):
                log("redirected to a non-http(s) url; refusing")
                return False
            name = None
            cd = r.headers.get("Content-Disposition") or ""
            m = re.search(r"filename\*=UTF-8''([^;]+)", cd) or re.search(r'filename="?([^";]+)"?', cd)
            if m:
                name = urllib.parse.unquote(m.group(1))
            if not name:
                name = Path(urllib.parse.urlparse(r.geturl()).path).name or "download.bin"
            out = unique_path(dest / _safe_name(name))
            with open(out, "wb") as f:
                shutil.copyfileobj(r, f, length=1 << 20)
        log(f"downloaded {out.name}")
        return True
    except Exception as e:  # noqa: BLE001
        log(f"direct download failed: {e}")
        return False


def dl_gdrive(url: str, dest: Path) -> bool:
    if not have_module("gdown"):
        log("gdown missing. Run: pip install gdown   (or scripts/install.sh)")
        return False
    is_folder = "/folders/" in url or "drive/folders" in url
    cmd = [sys.executable, "-m", "gdown", "--fuzzy", url, "-O", str(dest) + "/"]
    if is_folder:
        cmd = [sys.executable, "-m", "gdown", "--folder", "--remaining-ok", url, "-O", str(dest)]
    ok = run_cli(cmd)
    if is_folder:
        log("note: gdown fetches max 50 files per folder level. For bigger folders either use the "
            "Drive web UI 'Download' (gives a zip) and pass the zip, or `rclone copy` with a drive remote.")
    return ok


def dl_mega(url: str, dest: Path) -> bool:
    if shutil.which("megadl"):
        return run_cli(["megadl", "--path", str(dest), "--", url])
    if shutil.which("mega-get"):  # MEGAcmd
        return run_cli(["mega-get", url, str(dest)])
    log("MEGA needs megatools (`brew install megatools` / `apt install megatools`) or MEGAcmd.")
    return False


def dl_dropbox(url: str, dest: Path) -> bool:
    p = urllib.parse.urlparse(url)
    q = dict(urllib.parse.parse_qsl(p.query))
    q["dl"] = "1"
    return dl_direct(urllib.parse.urlunparse(p._replace(query=urllib.parse.urlencode(q))), dest)


def dl_wetransfer(url: str, dest: Path) -> bool:
    if shutil.which("transferwee"):
        return run_cli(["transferwee", "download", url], cwd=dest)
    if have_module("transferwee"):
        return run_cli([sys.executable, "-m", "transferwee", "download", url], cwd=dest)
    log("WeTransfer needs transferwee: pip install transferwee")
    return False


def dl_onedrive(url: str, dest: Path) -> bool:
    sep = "&" if "?" in url else "?"
    if dl_direct(url + sep + "download=1", dest):
        return True
    log("OneDrive/SharePoint blocked a direct download. Use the web UI 'Download' (zip) or "
        "`rclone copy onedrive:<path>`, then pass the result here.")
    return False


def dl_ytdlp(url: str, dest: Path) -> bool:
    base = [sys.executable, "-m", "yt_dlp"] if have_module("yt_dlp") else (
        ["yt-dlp"] if shutil.which("yt-dlp") else None)
    if not base:
        log("yt-dlp missing. Run: pip install yt-dlp")
        return False
    return run_cli([
        *base,
        "-o", str(dest / "%(playlist_title|single)s" / "%(playlist_index|00)s - %(title).80s [%(id)s].%(ext)s"),
        "-f", "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",
        "--merge-output-format", "mp4",
        "--write-info-json", "--no-overwrites", "--ignore-errors",
        "--download-archive", str(dest.parent / "ytdlp-archive.txt"),
        "--", url,
    ])


def dl_unsupported(kind: str):
    def _f(url: str, dest: Path) -> bool:
        hints = {
            "gphotos": "Google Photos albums can't be bulk-pulled anonymously. Open the album, "
                       "use the 3-dot menu > 'Download all' (zip) or Google Takeout, then pass the zip.",
            "icloud": "iCloud shared albums/links: open in a browser, 'Download all' (zip), then pass the zip.",
        }
        log(hints.get(kind, f"{kind} is not supported yet."))
        return False
    return _f


DOWNLOADERS = {
    "gdrive": dl_gdrive, "mega": dl_mega, "dropbox": dl_dropbox, "wetransfer": dl_wetransfer,
    "onedrive": dl_onedrive, "ytdlp": dl_ytdlp, "direct": dl_direct,
    "gphotos": dl_unsupported("gphotos"), "icloud": dl_unsupported("icloud"),
}


# --------------------------------------------------------------------------- archives
def _safe_member(root: Path, name: str) -> Path | None:
    target = (root / name).resolve()
    return target if str(target).startswith(str(root.resolve())) else None


def _fits_on_disk(total_bytes: int, where: Path, arc: Path) -> bool:
    free = shutil.disk_usage(where).free
    if total_bytes > free * 0.9:
        log(f"{arc.name} would expand to {total_bytes / 1e9:.1f} GB but only {free / 1e9:.1f} GB is free; "
            "skipping (possible zip bomb, or free up space)")
        return False
    return True


def strip_links(root: Path) -> None:
    """Archives and copied folders may contain symlinks pointing outside the job; drop them."""
    for p in list(root.rglob("*")):
        if p.is_symlink():
            p.unlink()


def extract_archive(arc: Path, out: Path) -> bool:
    out.mkdir(parents=True, exist_ok=True)
    name = arc.name.lower()
    try:
        if name.endswith(".zip"):
            with zipfile.ZipFile(arc) as z:
                if not _fits_on_disk(sum(m.file_size for m in z.infolist()), out, arc):
                    return False
                for m in z.infolist():
                    if m.is_dir() or "__MACOSX" in m.filename or _safe_member(out, m.filename) is None:
                        continue
                    z.extract(m, out)
            return True
        if re.search(r"\.(tar|tgz|tar\.gz|tar\.bz2|tar\.xz)$", name):
            with tarfile.open(arc) as t:
                safe = [m for m in t.getmembers() if m.isfile() and _safe_member(out, m.name)]
                if not _fits_on_disk(sum(m.size for m in safe), out, arc):
                    return False
                if hasattr(tarfile, "data_filter"):
                    t.extractall(out, members=safe, filter="data")
                else:  # Python < 3.12: members already restricted to regular files inside out/
                    t.extractall(out, members=safe)  # noqa: S202
            return True
        if name.endswith(".7z") or name.endswith(".rar"):
            for tool in ("7z", "7zz", "unar"):
                if shutil.which(tool):
                    cmd = [tool, "x", "-y", f"-o{out}", str(arc)] if tool != "unar" else [tool, "-o", str(out), str(arc)]
                    return run_cli(cmd)
            if name.endswith(".7z") and have_module("py7zr"):
                import py7zr  # type: ignore
                with py7zr.SevenZipFile(arc) as z:
                    names = [n for n in z.getnames() if _safe_member(out, n)]
                    z.extract(out, targets=names)
                return True
            log(f"need 7-Zip or unar to open {arc.name}")
            return False
    except Exception as e:  # noqa: BLE001
        log(f"failed to extract {arc.name}: {e}")
    return False


def explode_archives(root: Path, depth: int = 3) -> None:
    for _ in range(depth):
        found = [p for p in root.rglob("*") if p.is_file() and (
            p.suffix.lower() in ARCHIVE_EXTS or p.name.lower().endswith((".tar.gz", ".tar.bz2", ".tar.xz")))]
        if not found:
            return
        for arc in found:
            dest = arc.with_name(arc.name + "__x")
            if extract_archive(arc, dest):
                arc.unlink(missing_ok=True)
                strip_links(dest)


# --------------------------------------------------------------------------- chat exports
WA_LINE = re.compile(
    r"^\[?(?P<date>\d{1,4}[./-]\d{1,2}[./-]\d{1,4}),?\s+(?P<time>\d{1,2}:\d{2}(?::\d{2})?\s*(?:[AaPp]\.?[Mm]\.?)?)\]?"
    r"\s*(?:-\s*)?(?P<sender>[^:]{1,80}):\s*(?P<body>.*)$"
)
WA_ATTACH = [
    re.compile(r"<attached:\s*([^>]+)>"),                       # iOS
    re.compile(r"^\u200e?(.+?\.\w{2,5})\s+\((?:file attached|archivo adjunto|fichier joint|Datei angehängt)\)"),  # Android
]


def parse_whatsapp(folder: Path) -> dict[str, dict]:
    """Map attachment filename -> {sender, sent_at, caption} from a WhatsApp export."""
    chats = [p for p in folder.rglob("*.txt") if p.name == "_chat.txt" or p.name.lower().startswith("whatsapp chat")]
    meta: dict[str, dict] = {}
    for chat in chats:
        for line in chat.read_text(encoding="utf-8", errors="replace").splitlines():
            m = WA_LINE.match(line.strip().lstrip("\u200e"))
            if not m:
                continue
            body = m.group("body").strip().lstrip("\u200e")
            for pat in WA_ATTACH:
                a = pat.search(body)
                if a:
                    fname = a.group(1).strip()
                    meta[fname] = {
                        "sender": m.group("sender").strip(),
                        "sent_at": f"{m.group('date')} {m.group('time')}",
                        "chat": chat.stem,
                    }
                    break
    return meta


def parse_telegram(folder: Path) -> dict[str, dict]:
    meta: dict[str, dict] = {}
    for rj in folder.rglob("result.json"):
        data = read_json(rj, {})
        for msg in data.get("messages", []):
            f = msg.get("file") or msg.get("photo")
            if f:
                cap = msg.get("text")
                meta[Path(f).name] = {
                    "sender": msg.get("from"),
                    "sent_at": msg.get("date"),
                    "caption": cap if isinstance(cap, str) else None,
                    "chat": data.get("name"),
                }
    return meta


# --------------------------------------------------------------------------- collect
def collect(staging: Path, raw: Path, source: str, kind: str, entries: list[dict]) -> int:
    wa, tg = parse_whatsapp(staging), parse_telegram(staging)
    chat_meta = {**tg, **wa}
    flavor = "whatsapp" if wa else "telegram" if tg else kind
    n = 0
    for p in sorted(staging.rglob("*")):
        if p.is_symlink() or not p.is_file() or p.name.startswith("._"):
            continue
        k = media_kind(p)
        if not k:
            continue
        rel = p.relative_to(staging)
        origin_folder = "/".join(part.replace("__x", "") for part in rel.parts[:-1])
        dest = unique_path(raw / p.name)
        shutil.move(str(p), dest)
        info = read_json(p.with_suffix(".info.json"), None) if kind == "ytdlp" else None
        entry = {
            "file": dest.name,
            "kind": k,
            "source_type": flavor,
            "source": source,
            "origin_folder": origin_folder,
            "original_name": p.name,
        }
        if p.name in chat_meta:
            entry["chat"] = chat_meta[p.name]
        if info:
            entry["web"] = {k2: info.get(k2) for k2 in ("title", "uploader", "upload_date", "webpage_url", "playlist_title", "description")}
        entries.append(entry)
        n += 1
    return n


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sources", nargs="+")
    ap.add_argument("--workspace", "-w", required=True, type=Path)
    ap.add_argument("--keep-downloads", action="store_true", help="keep _downloads/ staging after collecting")
    a = ap.parse_args()

    ws = a.workspace.expanduser().resolve()
    raw = ws / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    manifest_path = ws / "pixl_ingest.json"
    manifest = read_json(manifest_path, {"version": 1, "sources": [], "files": []})

    for i, src in enumerate(a.sources):
        kind = classify(src)
        staging = ws / "_downloads" / f"{len(manifest['sources']) + 1:02d}-{kind}-{slugify(src, 30)}"
        staging.mkdir(parents=True, exist_ok=True)
        log(f"source {i + 1}/{len(a.sources)}: {kind} -> {src}")
        ok = True
        if kind == "local":
            p = Path(src).expanduser().resolve()
            if not p.exists():
                log(f"not found: {p}")
                ok = False
            elif p.is_dir():
                shutil.copytree(p, staging / p.name, symlinks=True, dirs_exist_ok=True)
                strip_links(staging)
            elif p.is_file():
                shutil.copy2(p, staging / p.name)
        else:
            ok = DOWNLOADERS[kind](src, staging)
        explode_archives(staging)
        added = collect(staging, raw, src, kind, manifest["files"]) if staging.exists() else 0
        manifest["sources"].append({
            "source": src, "type": kind, "ok": ok and added > 0, "files_added": added,
            "at": dt.datetime.now().isoformat(timespec="seconds"),
        })
        log(f"  +{added} media files")
        if not a.keep_downloads:
            shutil.rmtree(staging, ignore_errors=True)

    write_json(manifest_path, manifest)
    if not a.keep_downloads:
        shutil.rmtree(ws / "_downloads", ignore_errors=True)
    counts: dict[str, int] = {}
    for f in manifest["files"]:
        counts[f["kind"]] = counts.get(f["kind"], 0) + 1
    print(f"Ingested into {raw}: " + ", ".join(f"{v} {k}s" for k, v in counts.items()) or "nothing")
    failed = [s["source"] for s in manifest["sources"] if not s["ok"]]
    if failed:
        print("Sources with problems (see log above):\n  " + "\n  ".join(failed))


if __name__ == "__main__":
    main()
