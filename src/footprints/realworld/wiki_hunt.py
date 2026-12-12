"""Stream B: public wiki recent-changes scan. Read-only, 1 req/sec.

Coverage is part of the result even when nothing is found, so every site scanned
and every change read is counted in wiki_coverage.csv.
"""
import json
import re
import time

import httpx

from ..config import REALWORLD
from ..privacy import pseudo

AGENTY = re.compile(r"\b(agent|bot|researcher|assistant|llm|gpt|claude|openai|oai)\b",
                    re.I)


def _ua():
    import os
    contact = os.getenv("RESEARCH_CONTACT", "")
    return {"User-Agent": "same-footprints-research"
            + (f" (contact: {contact})" if contact else "")}


def _iso(days):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ",
                         time.gmtime(time.time() - days * 86400))


def mediawiki_rc(api, days=60, cap=20000):
    params = {"action": "query", "list": "recentchanges", "format": "json",
              "rclimit": 500, "rcprop": "user|comment|timestamp|title|sizes",
              "rcend": _iso(days)}
    out, cont = [], {}
    while True:
        try:
            r = httpx.get(api, params={**params, **cont}, headers=_ua(), timeout=30)
        except httpx.HTTPError:
            break
        time.sleep(1.1)
        if r.status_code != 200:
            break
        try:
            j = r.json()
        except json.JSONDecodeError:
            break
        out += j.get("query", {}).get("recentchanges", [])
        if "continue" not in j or len(out) > cap:
            break
        cont = j["continue"]
    return out


def scan(site, api, days=60):
    changes = mediawiki_rc(api, days=days)
    rows = []
    for c in changes:
        user = c.get("user", "")
        title = c.get("title", "")
        comment = c.get("comment", "")
        flags = {"agent_name": bool(AGENTY.search(user)),
                 "agent_summary": bool(AGENTY.search(comment)),
                 "zzz_page": title.upper().startswith("ZZZ")}
        if any(flags.values()):
            shape = re.sub(r"[a-z]+", "a", re.sub(r"[A-Z]+", "A", title))[:40]
            rows.append({
                "site": site,
                "user": pseudo(user, "wikiuser"),
                # The username SHAPE and TOKENS are footprints in their own
                # right and carry no personal identifier, so they are kept
                # even though the username itself is pseudonymised.
                "user_shape": re.sub(r"[0-9]+", "9",
                                     re.sub(r"[a-z]+", "a",
                                            re.sub(r"[A-Z]+", "A", user)))[:40],
                "user_matched": AGENTY.search(user).group(0).lower()
                                if AGENTY.search(user) else None,
                "t": c.get("timestamp"),
                "title": title[:120],
                "title_shape": shape,
                # Edit summaries are public content written by the editor, not
                # a personal identifier. Without them no triage into
                # not_agent / agent_benign / agent_case is possible at all,
                # which is the gap that made the first pass unusable (D15).
                "comment": comment[:400],
                **flags})
    with open(REALWORLD / "wiki_hits.jsonl", "a") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    return {"site": site, "changes_read": len(changes), "hits": len(rows)}, rows
