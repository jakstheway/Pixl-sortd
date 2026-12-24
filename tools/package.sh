#!/usr/bin/env bash
# Build upload-ready zips for claude.ai / Claude Desktop (Settings > Capabilities > Skills).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$ROOT/dist"
cd "$ROOT/skills"
for s in pixl-sortd pixl-sortd-content-write; do
  rm -f "$ROOT/dist/$s.zip"
  zip -qr "$ROOT/dist/$s.zip" "$s" -x "*/node_modules/*" "*/__pycache__/*" "*/.pixl-ready" "*/public/pixl/*" "*.props.json"
  echo "dist/$s.zip"
done
