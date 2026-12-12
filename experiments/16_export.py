"""Phase 16 — build the release files."""
import json

from footprints.export import release

n_sandbox = release.export_sandbox()
n_coll = release.export_collisions()
n_link = release.export_link_scores()
print(json.dumps({"sandbox_episodes": n_sandbox, "collision_rows": n_coll,
                  "link_score_rows": n_link}, indent=1))
