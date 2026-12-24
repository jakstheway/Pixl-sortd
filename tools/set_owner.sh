#!/usr/bin/env bash
# Update the GitHub owner name everywhere (e.g. after renaming your GitHub account).
#   bash tools/set_owner.sh NewUserName
set -euo pipefail
NEW="${1:?usage: tools/set_owner.sh NewGitHubUsername}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OLD="$(python3 -c "import json;print(json.load(open('$ROOT/.claude-plugin/marketplace.json'))['owner']['name'])")"
grep -rlF "$OLD" "$ROOT" --include='*.md' --include='*.json' --include='LICENSE' --include='CODEOWNERS' --exclude-dir=node_modules --exclude-dir=.git \
  | while read -r f; do sed -i.bak "s/$OLD/$NEW/g" "$f" && rm -f "$f.bak" && echo "updated $f"; done
