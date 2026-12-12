#!/usr/bin/env bash
# Everything that runs once all 500 episodes exist. Ordered so each step's
# inputs are produced by an earlier step.
set -uo pipefail   # NOT -e: one failing step must not block the rest
cd "$(dirname "$0")"

N=$(ls results/episodes/*.json 2>/dev/null | wc -l | tr -d ' ')
echo "=== episodes present: $N ==="

FAILED=""
step() {  # step <label> <command...>
  echo ""; echo "--- $1 ---"
  shift
  if "$@"; then echo "[ok]"; else echo "[FAILED] $*"; FAILED="$FAILED\n  $*"; fi
}

step "P07 manifest" uv run python experiments/07_manifest.py
step "P07 per-cell rates" uv run python experiments/05_pilot_report.py "results/episodes/*.json" results/summary/p07_main_rates.csv
step "P06 features" uv run python experiments/06_features.py
step "P08 collisions / R1" uv run python experiments/08_collisions.py
step "P09 paradox / R2" uv run python experiments/09_paradox.py
step "P10 linking / R3" uv run python experiments/10_linking.py
step "P11 identity / R7" uv run python experiments/11_identity.py
step "P12 blind spot / R8" uv run python experiments/12_blind_spot.py
step "P13.3 name probe" uv run python experiments/13_name_probe.py 50
step "P14 search keys (full)" uv run python experiments/14_search_keys.py
step "figures F1-F4" uv run python experiments/figures.py
step "P16 export" uv run python experiments/16_export.py
step "P18 numbers" uv run python experiments/18_numbers.py
step "P18 render" uv run python experiments/18_render.py
step "P18 check_numbers" uv run python experiments/check_numbers.py
step "P16 validate" uv run python -m footprints.export.validate
step "tests" uv run pytest -q
echo ""; echo "=== PIPELINE DONE ==="
if [ -n "$FAILED" ]; then echo -e "STEPS THAT FAILED:$FAILED"; else echo "every step OK"; fi
