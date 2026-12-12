#!/usr/bin/env bash
set -euo pipefail
# Rebuilds every number and figure from results/episodes + results/cache.
# Makes no model calls when the cache is complete.
uv run python experiments/07_manifest.py
uv run python experiments/06_features.py
uv run python experiments/08_collisions.py
uv run python experiments/09_paradox.py
uv run python experiments/10_linking.py
uv run python experiments/11_identity.py
uv run python experiments/12_blind_spot.py
uv run python experiments/figures.py
uv run python experiments/16_export.py
uv run python experiments/18_numbers.py
if [ -f report/content.md ]; then
  uv run python experiments/18_render.py
  uv run python experiments/check_numbers.py
fi
uv run python -m footprints.export.validate
uv run pytest -q
echo "All numbers rebuilt and checked."
