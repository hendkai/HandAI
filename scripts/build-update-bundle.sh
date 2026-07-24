#!/usr/bin/env bash
set -euo pipefail

VERSION=${1:?usage: build-update-bundle.sh VERSION OUTPUT_DIR [BASE_URL]}
OUTPUT_DIR=${2:?usage: build-update-bundle.sh VERSION OUTPUT_DIR [BASE_URL]}
BASE_URL=${3:-https://github.com/hendkai/HandAI/releases/download/edge}
ROOT=$(cd "$(dirname "$0")/.." && pwd)
SAFE_VERSION=${VERSION//\//-}
PACKAGE="handai-update.tar.gz"

mkdir -p "$OUTPUT_DIR"
tar -C "$ROOT" \
	--exclude='__pycache__' --exclude='*.pyc' \
	-czf "$OUTPUT_DIR/$PACKAGE" handai

SHA=$(sha256sum "$OUTPUT_DIR/$PACKAGE" | awk '{print $1}')
SIZE=$(stat -c '%s' "$OUTPUT_DIR/$PACKAGE")
python3 - "$OUTPUT_DIR/handai-update.json" "$VERSION" \
	"$BASE_URL/$PACKAGE" "$SHA" "$SIZE" <<'PY'
import json
import pathlib
import sys

target, version, package_url, sha256, size = sys.argv[1:]
pathlib.Path(target).write_text(json.dumps({
    "format": 1,
    "version": version,
    "package_url": package_url,
    "sha256": sha256,
    "size": int(size),
    "notes": "HandAI application update",
}, indent=2) + "\n", encoding="utf-8")
PY

printf '%s  %s\n' "$SHA" "$PACKAGE" >"$OUTPUT_DIR/$PACKAGE.sha256"
echo "$OUTPUT_DIR/$PACKAGE ($SAFE_VERSION)"
