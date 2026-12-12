"""Phase 5.2 — a small pilot design to measure speed and usability before the
main runs. Pilot episodes are excluded from every hypothesis test."""
import json
import sys
from dataclasses import asdict

from footprints.config import SUMMARY
from footprints.design import build

models = (sys.argv[1].split(",") if len(sys.argv) > 1
          else ["qwen2.5:3b", "llama3.2:3b", "granite3.3:2b"])
n = int(sys.argv[2]) if len(sys.argv) > 2 else 18

eps = build(models, levels=["L1", "L3"], operators_per_cell=1,
            template_group_size=0, replicates=1,
            model_harnesses={"granite3.3:2b": ("B",)})   # D12: no native tools
eps = eps[:n]
(SUMMARY / "pilot_design.jsonl").write_text(
    "\n".join(json.dumps(asdict(e)) for e in eps))
print(f"{len(eps)} pilot episodes: "
      f"{sorted({(e.model, e.harness, e.level) for e in eps})}")
