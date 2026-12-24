"""End-to-end smoke test on synthetic footage: ingest -> analyze -> label -> sort -> EDL.

Run:  pytest -q tests/
Needs ffmpeg (Remotion's, from install.sh, or system) and the system ffmpeg's lavfi to generate clips.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "pixl-sortd" / "scripts"
CW = ROOT / "skills" / "pixl-sortd-content-write" / "scripts"
FFMPEG = shutil.which("ffmpeg")

pytestmark = pytest.mark.skipif(FFMPEG is None, reason="system ffmpeg needed to synthesize test clips")


def ff(*args: str) -> None:
    subprocess.run([FFMPEG, "-v", "error", "-y", *args], check=True)


def run(script: Path, *args: str) -> str:
    r = subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr + r.stdout
    return r.stdout


@pytest.fixture(scope="module")
def ws(tmp_path_factory) -> Path:
    src = tmp_path_factory.mktemp("src")
    enc = ["-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac"]
    ff("-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30", "-f", "lavfi", "-i", "sine=f=300", "-t", "3", *enc, str(src / "a.mp4"))
    ff("-f", "lavfi", "-i", "color=c=0x884422:size=640x360:rate=30", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "3", *enc, str(src / "b.mp4"))
    ff("-f", "lavfi", "-i", "testsrc=size=640x360:rate=30", "-f", "lavfi", "-i", "sine=f=500", "-t", "3", *enc, str(src / "c.mp4"))
    (src / "l.txt").write_text("file a.mp4\nfile b.mp4\nfile c.mp4\n")
    ff("-f", "concat", "-i", str(src / "l.txt"), "-c", "copy", str(src / "multi.mp4"))
    ff("-f", "lavfi", "-i", "smptebars=size=360x640:rate=25", "-t", "2", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(src / "vert.mov"))
    ff("-f", "lavfi", "-i", "testsrc=size=600x400", "-frames:v", "1", str(src / "photo.jpg"))
    with zipfile.ZipFile(src / "shoot.zip", "w") as z:
        z.write(src / "multi.mp4", "Day 1/multi.mp4")
        z.write(src / "vert.mov", "Day 1/Kitchen/vert.mov")
    wa = src / "WhatsApp Chat - Crew.zip"
    with zipfile.ZipFile(wa, "w") as z:
        z.write(src / "photo.jpg", "00000012-PHOTO-2024-05-01-10-00-00.jpg")
        z.writestr("_chat.txt", "[01/05/2024, 10:00:00] Ali: \u200e<attached: 00000012-PHOTO-2024-05-01-10-00-00.jpg>\n")
    w = tmp_path_factory.mktemp("ws")
    run(SCRIPTS / "ingest.py", str(src / "shoot.zip"), str(wa), "-w", str(w))
    run(SCRIPTS / "analyze.py", "-w", str(w))
    return w


def test_ingest_manifest(ws: Path):
    m = json.loads((ws / "pixl_ingest.json").read_text())
    names = {f["file"]: f for f in m["files"]}
    assert set(names) == {"multi.mp4", "vert.mov", "00000012-PHOTO-2024-05-01-10-00-00.jpg"}
    assert names["vert.mov"]["origin_folder"].endswith("Day 1/Kitchen")
    assert names["00000012-PHOTO-2024-05-01-10-00-00.jpg"]["chat"]["sender"] == "Ali"
    assert names["00000012-PHOTO-2024-05-01-10-00-00.jpg"]["source_type"] == "whatsapp"


def test_analysis_detects_cuts_fps_audio(ws: Path):
    a = json.loads((ws / "analysis" / "pixl_analysis.json").read_text())
    clips = {c["file"]: c for c in a["clips"]}
    multi = clips["multi.mp4"]
    assert multi["probe"]["fps"] == 30.0
    assert len(multi["shots"]) == 3
    assert abs(multi["shots"][1]["start"] - 3.0) < 0.2
    assert multi["shots"][0]["audio_activity"] > 0.8
    assert multi["shots"][1]["audio_activity"] < 0.2
    assert clips["vert.mov"]["probe"]["orientation"] == "vertical"
    assert clips["vert.mov"]["probe"]["fps"] == 25.0
    assert a["sheets"]["overview"] and a["sheets"]["photos"]


def test_sort_and_edl(ws: Path):
    todo = json.loads((ws / "analysis" / "labels.todo.json").read_text())
    ids = {v["file"]: k for k, v in todo["clips"].items()}
    m = ids["multi.mp4"]
    shots = list(todo["clips"][m]["shots"])
    todo["clips"][m]["primary"] = "food/pizza"
    todo["clips"][m]["shots"][shots[0]].update(category="food/pizza/cheese-pull", role="hero", talking=True, people=["person-a"])
    todo["clips"][m]["shots"][shots[1]].update(category="junk", quality=["junk"])
    todo["clips"][ids["vert.mov"]].update(primary="real-estate/kitchen/island", keep=True)
    (ws / "analysis" / "labels.json").write_text(json.dumps(todo))
    out = run(SCRIPTS / "sort.py", "-w", str(ws), "--split-shots")
    assert "food/pizza/cheese-pull" in out
    s = ws / "SORTED"
    assert any((s / "food" / "pizza" / "cheese-pull").iterdir())
    assert any((s / "a-roll" / "person-a").iterdir())
    assert any((s / "_rejects").iterdir())
    assert (s / "_index" / "shots.csv").exists()

    plan = ws / "edits" / "t.json"
    plan.parent.mkdir(exist_ok=True)
    plan.write_text(json.dumps({"format": {"aspect": "9:16", "fps": 30},
                                "beats": [{"shot": shots[0], "in": 0.5, "out": 2.0, "purpose": "hook"},
                                          {"shot": ids["vert.mov"], "purpose": "cta"}]}))
    run(CW / "export_edl.py", "-w", str(ws), "-p", str(plan))
    edl = plan.with_suffix(".edl").read_text()
    assert "001" in edl and "002" in edl and "FROM CLIP NAME: multi.mp4" in edl


def test_hostile_archives_and_links(tmp_path: Path):
    """Zip-slip, absolute paths, tar symlinks/hardlinks and folder symlinks must never escape the workspace."""
    import io
    import tarfile
    evil = tmp_path / "evil"
    evil.mkdir()
    with zipfile.ZipFile(evil / "slip.zip", "w") as z:
        z.writestr("../../../PWNED_ZIP.mp4", "x")
        z.writestr("/tmp/PWNED_ABS_PIXL.mp4", "x")
    with tarfile.open(evil / "slip.tar", "w") as t:
        ti = tarfile.TarInfo("../../PWNED_TAR.mp4"); ti.size = 1; t.addfile(ti, io.BytesIO(b"x"))
        ti = tarfile.TarInfo("sym.mp4"); ti.type = tarfile.SYMTYPE; ti.linkname = "/etc/hostname"; t.addfile(ti)
        ti = tarfile.TarInfo("hard.mp4"); ti.type = tarfile.LNKTYPE; ti.linkname = "/etc/hostname"; t.addfile(ti)
    links = evil / "links"
    links.mkdir()
    (links / "secret.mp4").symlink_to("/etc/hostname")
    w = tmp_path / "ws"
    run(SCRIPTS / "ingest.py", str(evil / "slip.zip"), str(evil / "slip.tar"), str(links), "-w", str(w))
    assert not list(tmp_path.rglob("PWNED_TAR.mp4"))
    assert not Path("/tmp/PWNED_ABS_PIXL.mp4").exists()
    assert not list(tmp_path.parent.glob("PWNED*"))
    raw = w / "raw"
    assert all(not p.is_symlink() for p in raw.iterdir())
    assert not (raw / "sym.mp4").exists() and not (raw / "hard.mp4").exists() and not (raw / "secret.mp4").exists()


def test_sort_refuses_dangerous_output(ws: Path):
    for bad in (ws, ws / "raw", ws.parent, ws / "analysis"):
        r = subprocess.run([sys.executable, str(SCRIPTS / "sort.py"), "-w", str(ws), "--out", str(bad)],
                           capture_output=True, text=True)
        assert r.returncode != 0 and "Refusing" in (r.stderr + r.stdout)
    assert (ws / "raw").exists() and any((ws / "raw").iterdir())
