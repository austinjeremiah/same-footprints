"""Stream A: read-only GitHub account census.

Hard rails, from the plan and the scope email:
- public documented API only, token must have NO write scopes
- <= 1 request/second per source, every rate-limit header honoured
- never post, comment, star, follow, open issues, or contact any account
- logins pseudonymised at ingestion; raw logins live only in secrets/
"""
import json
import os
import time

import httpx

from ..config import REALWORLD
from ..privacy import pseudo

API = "https://api.github.com"
CONTACT = os.getenv("RESEARCH_CONTACT", "")
MIN_INTERVAL = 2.1          # search API allows 30/min; stay well under


def _headers():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("Set GITHUB_TOKEN (read-only, no write scopes) in .env")
    ua = "same-footprints-research"
    if CONTACT:
        ua += f" (contact: {CONTACT})"
    return {"Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json", "User-Agent": ua}


def assert_token_is_readonly():
    """Refuse to run if the token carries write scopes."""
    r = httpx.get(f"{API}/user", headers=_headers(), timeout=30)
    scopes = (r.headers.get("x-oauth-scopes") or "").replace(" ", "")
    bad = [s for s in scopes.split(",")
           if s and not (s.startswith("read:") or s == "public_repo" or s == "repo:status")]
    if bad:
        raise RuntimeError(f"Token has non-read scopes {bad}; use a read-only token")
    return scopes or "(fine-grained token, scopes not reported)"


def get(url, params=None):
    while True:
        r = httpx.get(url, headers=_headers(), params=params, timeout=30)
        if r.status_code == 403 and r.headers.get("x-ratelimit-remaining") == "0":
            wait = max(5, int(r.headers["x-ratelimit-reset"]) - time.time() + 2)
            time.sleep(wait)
            continue
        time.sleep(MIN_INTERVAL)
        return r.json() if r.status_code == 200 else None


def search_users(q, pages=3):
    out = []
    for p in range(1, pages + 1):
        j = get(f"{API}/search/users", {"q": q, "per_page": 100, "page": p})
        if not j or not j.get("items"):
            break
        out += [i["login"] for i in j["items"]]
    return out


def profile_and_activity(login):
    u = get(f"{API}/users/{login}")
    if not u:
        return None
    ev = get(f"{API}/users/{login}/events/public", {"per_page": 100}) or []
    return {"account": pseudo(login, "gh"), "created_at": u["created_at"],
            "type": u["type"], "bio": (u.get("bio") or "")[:300],
            "public_repos": u["public_repos"], "followers": u["followers"],
            "events": [{"type": e["type"], "repo": pseudo(e["repo"]["name"], "repo"),
                        "t": e["created_at"]} for e in ev if e.get("repo")],
            "own_repo_events": sum(
                e["repo"]["name"].split("/")[0].lower() == login.lower()
                for e in ev if e.get("repo")),
            "n_events": len(ev)}


def run(keys, max_accounts=None):
    scopes = assert_token_is_readonly()
    print(f"token scopes: {scopes}")
    seen, rows = set(), []
    queries = ([f'"{p}" in:bio' for p in keys["bio_phrases"]]
               + [f"{k} in:login" for k in keys["name_keys"][:20]])
    coverage = []
    for q in queries:
        logins = search_users(q)
        coverage.append({"query": q, "accounts_returned": len(logins)})
        for login in logins:
            if login in seen:
                continue
            seen.add(login)
            rec = profile_and_activity(login)
            if rec:
                rec["matched_query"] = q
                rows.append(rec)
                with open(REALWORLD / "github_accounts.jsonl", "a") as f:
                    f.write(json.dumps(rec) + "\n")
            if max_accounts and len(rows) >= max_accounts:
                break
        if max_accounts and len(rows) >= max_accounts:
            break
    with open(REALWORLD / "github_coverage.json", "w") as f:
        json.dump({"queries": coverage, "unique_accounts": len(seen),
                   "records": len(rows)}, f, indent=1)
    return rows
