#!/usr/bin/env python3
"""Pixl-Sortd caption: describe every shot's keyframe with a local vision model, as text.

For agents/models that can't look at images themselves (text-only open-weight models, or
agents without an image-viewing tool). The agent then labels shots from
analysis/captions.json instead of the contact sheets.

Usage:
  # Ollama (default): ollama pull qwen2.5vl:7b
  python caption.py --workspace ./job --model qwen2.5vl:7b

  # Any OpenAI-compatible server: LM Studio, vLLM, llama.cpp server, Jan, LocalAI...
  python caption.py --workspace ./job --provider openai --base-url http://localhost:1234/v1 --model <name>

Footage stays on your machine as long as --base-url points at localhost (the default).
Resumable: shots already captioned are skipped unless --force.
"""
from __future__ import annotations

import argparse
import base64
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pixl_common import log, read_json, write_json  # noqa: E402

LOCAL = ("localhost", "127.0.0.1", "::1")

PROMPT = (
    "You are a video editor's assistant logging footage. Describe this frame in ONE line of JSON with keys: "
    '"subject" (what it shows, specific: e.g. "pizza cheese pull", "bathroom vanity with round mirror"), '
    '"setting" (where), "people" (number of visible people, 0 if none), '
    '"people_desc" (short look of each person: hair, clothing, age range; empty list if none), '
    '"mouth_open" (true if someone appears to be speaking), '
    '"shot_size" (extreme-wide|wide|full|medium-wide|medium|medium-close|close|extreme-close), '
    '"angle" (eye-level|high|low|overhead|birds-eye|pov|selfie|profile), '
    '"text_on_screen" (any readable signs or text, else ""), '
    '"quality" (list from: soft-focus, motion-blur, underexposed, overexposed, crooked-horizon, obstruction). '
    "Output only the JSON."
)


def post(url: str, payload: dict, timeout: int) -> dict:
    if urllib.parse.urlparse(url).scheme not in ("http", "https"):
        sys.exit("--base-url must be http(s)")
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    host = urllib.parse.urlparse(url).hostname or ""
    # never route a local model server through a system HTTP proxy
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({})) if host in LOCAL else urllib.request.build_opener()
    with opener.open(req, timeout=timeout) as r:  # noqa: S310 (scheme checked)
        return json.loads(r.read())


def ask(provider: str, base: str, model: str, img_b64: str, timeout: int) -> str:
    if provider == "ollama":
        out = post(base.rstrip("/") + "/api/generate",
                   {"model": model, "prompt": PROMPT, "images": [img_b64], "stream": False,
                    "options": {"temperature": 0}}, timeout)
        return out.get("response", "").strip()
    out = post(base.rstrip("/") + "/chat/completions", {
        "model": model, "temperature": 0,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": PROMPT},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}}]}],
    }, timeout)
    return out["choices"][0]["message"]["content"].strip()


def parse(text: str):
    s, e = text.find("{"), text.rfind("}")
    if s != -1 and e > s:
        try:
            return json.loads(text[s:e + 1])
        except json.JSONDecodeError:
            pass
    return {"raw": text[:500]}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workspace", "-w", required=True, type=Path)
    ap.add_argument("--provider", choices=["ollama", "openai"], default="ollama")
    ap.add_argument("--base-url", default=None, help="default: http://localhost:11434 (ollama) / http://localhost:1234/v1")
    ap.add_argument("--model", required=True)
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    base = a.base_url or ("http://localhost:11434" if a.provider == "ollama" else "http://localhost:1234/v1")
    host = urllib.parse.urlparse(base).hostname or ""
    if host not in LOCAL:
        log(f"warning: {host} is not local; keyframes from your footage will be sent there.")
    ws = a.workspace.expanduser().resolve()
    analysis = read_json(ws / "analysis" / "pixl_analysis.json")
    if not analysis:
        sys.exit("Run analyze.py first.")
    out_path = ws / "analysis" / "captions.json"
    caps = {} if a.force else read_json(out_path, {})
    todo = [(c, s) for c in analysis["clips"] for s in c["shots"] if s.get("keyframes") and s["id"] not in caps]
    log(f"{len(todo)} shots to caption with {a.model} via {a.provider}")
    for i, (c, s) in enumerate(todo, 1):
        kf = s["keyframes"][len(s["keyframes"]) // 2]
        img = base64.b64encode((ws / kf).read_bytes()).decode()
        try:
            caps[s["id"]] = {"file": c["file"], "start_tc": s.get("start_tc"), **parse(ask(a.provider, base, a.model, img, a.timeout))}
        except Exception as e:  # noqa: BLE001
            log(f"  {s['id']}: {e}")
            continue
        if i % 10 == 0 or i == len(todo):
            write_json(out_path, caps)
            log(f"  {i}/{len(todo)}")
    write_json(out_path, caps)
    print(f"Captions: {out_path} ({len(caps)} shots)")


if __name__ == "__main__":
    main()
