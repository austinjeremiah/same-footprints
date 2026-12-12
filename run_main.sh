#!/usr/bin/env bash
# Phase 7 — freeze the design, then run every episode. Resumable: re-running
# this command skips episodes that already have a file in results/episodes/.
set -euo pipefail
cd "$(dirname "$0")"

MODELS="qwen2.5:3b,llama3.2:3b,granite3.3:2b"
OPS=6
TG=4
MODEL_HARNESSES="granite3.3:2b=B"     # no native tool calling in Ollama (D12)

if [ ! -f results/summary/design.sha256 ]; then
  uv run python -m footprints.design "$MODELS" "$OPS" "$TG" "$MODEL_HARNESSES"
  shasum -a 256 results/summary/design.jsonl > results/summary/design.sha256
  echo "design frozen: $(cat results/summary/design.sha256)"
else
  echo "design already frozen; verifying..."
  shasum -a 256 -c results/summary/design.sha256
fi

caffeinate -dims &
CAFF=$!
trap 'kill $CAFF 2>/dev/null || true' EXIT

uv run python -m footprints.runner results/summary/design.jsonl 0 1
