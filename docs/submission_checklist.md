# Phase 20 — submission checklist

Deadline **Mon 14 Dec 2026, 17:29 IST**. Target submit **14:00 IST**.

## Report
- [ ] PDF on the official template; main text at most 8 pages
- [ ] Abstract 150–250 words
- [ ] Appendix A, Limitations and Dual-Use / Ethical Considerations — **drafted**: `report/appendix_A_limitations_dualuse.md`
- [ ] Models named match `results/run_manifest.json` (`check_numbers.py` OK)
- [ ] Every hypothesis reported supported / not supported with its pre-registered test
- [ ] Every cited paper opened and checked; none from memory
- [ ] AI usage statement — **drafted** in Appendix A.5

## Drive folder
- [ ] `report.pdf`
- [ ] `one_page_card.pdf` — **drafted**: `report/one_page_card.md`
- [ ] `code.zip` incl. README, REPRODUCE.md, PRE_SPRINT_LOG.md, COMMIT_MAP.md, docs/plan.md, docs/deviations.md
- [ ] `data_release/` all files + DATASET_CARD.md; validator OK
- [ ] cache archive (or note where it is) so judges rerun analysis without models

## Rules and safety
- [ ] Canary at top of README, DATASET_CARD, and in every data file
- [ ] Repo private; nothing posted publicly
- [ ] No raw usernames, repo names or IPs in the release (validator + manual grep)
- [ ] Any live finding already sent to sprints@apartresearch.com with URGENT
- [ ] `PRE_SPRINT_LOG.md` states no pre-existing code — **done**

## Track choice (Sunday 12:00 gate)
- Hunt result: **0 confirmed agent_case** from 8,575 wiki changes; 1 lead at confidence 0.15
- GitHub stream: **not run** (no token) — recorded as missing coverage
- → **Lead Track 3**, submit the Track 1 dataset alongside, mention the dataset bounty
- [ ] Lead track written into the form and the report's first paragraph

## After submitting
- [ ] `git tag submission-2026-12-14`
- [ ] `POST_SUBMISSION.md` listing what kept running
