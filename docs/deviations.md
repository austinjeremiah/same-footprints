# Deviations from `docs/plan.md`

Every change from the pre-registered plan, with the reason and when it was
decided. Deviations decided *before* any data existed are marked as such,
because they carry different weight than post-hoc changes.

| ID | When | Decided before data? | Deviation | Reason |
| --- | --- | --- | --- | --- |
| D1 | Sat 12 Dec 2026, ~16:45 IST | **Yes** | 3 model families (`qwen3:4b`, `llama3.2:3b`, `granite3.3:2b`) and ~300 episodes, instead of the doc's 4 families / 800 episodes. `phi4-mini` dropped. | Solo run on one 8 GB M1. The doc's full design is ~33 h of episodes and does not fit before the Mon 14 Dec deadline. The cut was taken where doc §4.4 directs (operators per cell), and 3 families is the minimum that keeps R2 (fingerprint paradox) and R3 Test B (unseen family) testable. The plan's "model (>=3 families)" requirement is still met. |
| D2 | Sat 12 Dec 2026, ~16:50 IST | **Yes** | `fakeweb/tools.call()` dispatches via `_DISPATCH.get(name)` instead of `_DISPATCH[name]` inside a `KeyError` handler. | The doc's version would report a `KeyError` raised *inside* a tool as "unknown tool" with status 404, corrupting the server-log footprint used in Phase 6. Behaviour for genuinely unknown tools is unchanged. |
| D3 | Sat 12 Dec 2026, ~16:25 IST | **Yes** | Ollama upgraded 0.24.0 -> 0.40.21 before any episode ran. | Doc §0.2 requires 0.40.0+ for automatic MLX execution on Apple silicon, which materially changes episode runtime on an 8 GB M1. No episodes were run on 0.24.0, so no data mixes the two versions. |
| D4 | Sat 12 Dec 2026, ~16:30 IST | **Yes** | Project built in place in the existing git repo rather than a nested `same-footprints/` directory. | The repo already existed (holding the build doc) with zero commits. One repo, one history, simpler `COMMIT_MAP.md`. |
