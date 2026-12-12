#!/usr/bin/env bash
# Everything that runs once all 500 episodes exist. Ordered so each step's
# inputs are produced by an earlier step.
set -euo pipefail
cd "$(dirname "$0")"

N=$(ls results/episodes/*.json 2>/dev/null | wc -l | tr -d ' ')
echo "=== episodes present: $N ==="

echo "--- P07 manifest ---";        uv run python experiments/07_manifest.py
echo "--- P07 per-cell rates ---";  uv run python experiments/05_pilot_report.py \
     "results/episodes/*.json" results/summary/p07_main_rates.csv | tail -30
echo "--- P06 features ---";        uv run python experiments/06_features.py
echo "--- P08 collisions / R1 ---"; uv run python experiments/08_collisions.py
echo "--- P09 paradox / R2 ---";    uv run python experiments/09_paradox.py
echo "--- P10 linking / R3 ---";    uv run python experiments/10_linking.py
echo "--- P11 identity / R7 ---";   uv run python experiments/11_identity.py
echo "--- P12 blind spot / R8 ---"; uv run python experiments/12_blind_spot.py
echo "--- P13.3 name probe ---";    uv run python experiments/13_name_probe.py 50
echo "--- P14 search keys (full) ---"; uv run python experiments/14_search_keys.py
echo "--- figures F1-F4 ---";       uv run python experiments/figures.py
echo "--- P16 export ---";          uv run python experiments/16_export.py
echo "--- P18 numbers ---";         uv run python experiments/18_numbers.py
echo "--- P18 render ---";          uv run python experiments/18_render.py
echo "--- P18 check_numbers ---";   uv run python experiments/check_numbers.py
echo "--- P16 validate ---";        uv run python -m footprints.export.validate
echo "--- tests ---";               uv run pytest -q
echo "=== ALL DONE ==="
