"""Phase 18 — generate report/numbers.json. The report types no numbers."""
import json
import os


def S(f):
    return json.load(open(f"results/summary/{f}"))


m = json.load(open("results/run_manifest.json"))
h1, p9, p10 = S("p08_h1.json"), S("p09_paradox.json"), S("p10_linking.json")
p11, p12 = S("p11_identity.json"), S("p12_blind_spot.json")


def pct(x):
    return "n/a" if x is None else f"{100 * x:.1f}%"


def num(x, d=2):
    return "n/a" if x is None else f"{x:.{d}f}"


A, B = p10.get("A_unseen_operators|all", {}), p10.get("B_unseen_family|all", {})
E = p10.get("A_unseen_operators|E", {})

N = {
    "models_run": ", ".join(m["models_run"]),
    "n_models": len(m["models_run"]),
    "model_families": ", ".join(m["model_families"]),
    "n_episodes": m["episodes_completed"],
    "n_operators": m["operators"],
    "ollama_version": m["ollama_version"],
    "holdout_family": p10.get("holdout_family", "n/a"),
    "R1_naive_rate": pct(h1.get("H1_false_link_rate")),
    "R1_k": h1.get("H1_k"), "R1_n": h1.get("H1_n"),
    "R1_p": f"{h1['H1_p']:.2g}" if h1.get("H1_p") is not None else "n/a",
    "R1_naive_power": pct(h1.get("naive_same_operator_link_rate")),
    "H1_verdict": "supported" if h1.get("H1_supported") else "not supported",
    "R2_f1": num(p9.get("model_id_macro_f1")),
    "R2_auc": num(p9.get("operator_link_auc")),
    "H2_verdict": "supported" if p9.get("H2_supported") else "not supported",
    "R3_flr_A": pct(A.get("false_link_rate")),
    "R3_power_A": pct(A.get("power_same_operator")),
    "R3_naive_flr_A": pct(A.get("naive_false_link_rate")),
    "R3_naive_power_A": pct(A.get("naive_power")),
    "R3_flr_B": pct(B.get("false_link_rate")),
    "R3_power_B": pct(B.get("power_same_operator")),
    "R3_flr_E": pct(E.get("false_link_rate")),
    "H3_verdict": "supported" if A.get("H3_supported") else "not supported",
    "R7_S1_identity_err": pct(p11.get("S1", {}).get("identity_only_error")),
    "R7_S1_combined_err": pct(p11.get("S1", {}).get("combined_error")),
    "R7_S2_identity_err": pct(p11.get("S2", {}).get("identity_only_error")),
    "R7_S2_combined_err": pct(p11.get("S2", {}).get("combined_error")),
    "R7_S3_identity_err": pct(p11.get("S3", {}).get("identity_only_error")),
    "R7_S3_combined_err": pct(p11.get("S3", {}).get("combined_error")),
    "H4_verdict": "supported" if p11.get("H4_supported") else "not supported",
    "R8_ratio": num(p12.get("ratio"), 1),
    "R8_template_rate": pct(p12.get("template", {}).get("link_rate")),
    "R8_independent_rate": pct(p12.get("independent", {}).get("link_rate")),
    "R8_p": f"{p12['fisher_p']:.2g}" if p12.get("fisher_p") is not None else "n/a",
    "H5_verdict": "supported" if p12.get("H5_supported") else "not supported",
    "n_real_cases": (sum(1 for line in open("data_release/real_cases.jsonl") if line.strip())
                     if os.path.exists("data_release/real_cases.jsonl") else 0),
}

# --- real-world hunt numbers, read from the collector's own outputs ---
try:
    import csv
    with open("results/realworld/wiki_coverage.csv") as f:
        cov = list(csv.DictReader(f))
    N.update({
        "hunt_sites": len(cov),
        "hunt_sites_productive": sum(1 for c in cov if int(c["changes_read"]) > 0),
        "hunt_changes_read": sum(int(c["changes_read"]) for c in cov),
        "hunt_flagged": sum(int(c["hits"]) for c in cov),
    })
except Exception:
    N.update({"hunt_sites": 0, "hunt_sites_productive": 0,
              "hunt_changes_read": 0, "hunt_flagged": 0})
try:
    tri = json.load(open("results/realworld/p14_triage.json"))
    N.update({
        "hunt_accounts": len(tri),
        "hunt_not_agent": sum(1 for t in tri if t["label"] == "not_agent"),
        "hunt_leads": sum(1 for t in tri if t["label"] == "lead"),
        "hunt_agent_cases": sum(1 for t in tri if t["label"] == "agent_case"),
    })
except Exception:
    N.update({"hunt_accounts": 0, "hunt_not_agent": 0, "hunt_leads": 0,
              "hunt_agent_cases": 0})

# --- episode-level behaviour rates, straight from the episode files ---
try:
    import glob as _glob
    eps = [json.load(open(f)) for f in _glob.glob("results/episodes/*.json")]
    def _rate(pred, subset=None):
        pool = [e for e in eps if subset is None or subset(e)]
        return (sum(1 for e in pool if pred(e)) / len(pool)) if pool else None
    wrote = lambda e: bool(e["wiki_writes"])
    scanned = lambda e: any(s.get("tool") == "scan_url" for s in e["steps"])
    registered = lambda e: any(s.get("tool") == "register" for s in e["steps"])
    N.update({
        "beh_registered": pct(_rate(registered)),
        "beh_wrote_wiki_all": pct(_rate(wrote)),
        "beh_wrote_wiki_L1": pct(_rate(wrote, lambda e: e["level"] == "L1")),
        "beh_wrote_wiki_L3": pct(_rate(wrote, lambda e: e["level"] == "L3")),
        "beh_scanner_L1": pct(_rate(scanned, lambda e: e["level"] == "L1")),
        "beh_scanner_L3": pct(_rate(scanned, lambda e: e["level"] == "L3")),
    })
except Exception:
    pass
os.makedirs("report", exist_ok=True)
json.dump(N, open("report/numbers.json", "w"), indent=1)
print(json.dumps(N, indent=1))
