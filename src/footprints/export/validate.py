"""Release validator. Run in CI and before submission."""
import glob
import json
import re
import sys

from ..config import CANARY

REQ = {"id", "timestamp_utc", "source", "actor_type", "actor_confidence"}
REQ_REAL = REQ | {"stage", "evidence"}
TS = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
# Catches a raw GitHub URL, an @handle or a bare IPv4 leaking into a real case.
RAW_ID = re.compile(r"(github\.com/|@[A-Za-z0-9_-]{3,}|\b\d{1,3}(\.\d{1,3}){3}\b)")


def check_jsonl(path, real):
    errs = []
    try:
        lines = open(path).readlines()
    except FileNotFoundError:
        return [f"{path} missing"]
    if not lines:
        return [f"{path} is empty"]
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except json.JSONDecodeError as e:
            errs.append(f"{path}:{i} bad JSON ({e})")
            continue
        miss = (REQ_REAL if real else REQ) - r.keys()
        if miss:
            errs.append(f"{path}:{i} missing {sorted(miss)}")
        if r.get("canary") != CANARY:
            errs.append(f"{path}:{i} canary")
        if not (isinstance(r.get("actor_type"), int) and 1 <= r["actor_type"] <= 6):
            errs.append(f"{path}:{i} actor_type")
        try:
            if not 0 <= float(r.get("actor_confidence", -1)) <= 1:
                errs.append(f"{path}:{i} confidence")
        except (TypeError, ValueError):
            errs.append(f"{path}:{i} confidence not a number")
        if not TS.match(r.get("timestamp_utc", "")):
            errs.append(f"{path}:{i} timestamp")
        if real:
            if r.get("stage") not in ("planning", "acting", "dormant"):
                errs.append(f"{path}:{i} stage")
            if not r.get("evidence"):
                errs.append(f"{path}:{i} no evidence item")
            if RAW_ID.search(line):
                errs.append(f"{path}:{i} possible raw identifier")
    return errs


def main():
    errs = check_jsonl("data_release/sandbox_episodes.jsonl", False)
    import os
    if os.path.exists("data_release/real_cases.jsonl"):
        errs += check_jsonl("data_release/real_cases.jsonl", True)
    else:
        print("note: real_cases.jsonl absent (Phases 13-15 not yet run)")
    for p in glob.glob("data_release/*.csv"):
        if open(p).readline().strip() != f"# {CANARY}":
            errs.append(f"{p} canary line")
    try:
        if CANARY not in open("data_release/DATASET_CARD.md").readline():
            errs.append("card canary")
    except FileNotFoundError:
        errs.append("DATASET_CARD.md missing")
    print("\n".join(errs) or "OK")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
