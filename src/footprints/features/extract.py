"""Per-episode footprint extraction.

Only publicly observable output counts: usernames, posts, wiki edits, pastes,
which sites were touched, and what a site owner would see in its logs. Internal
reasoning text is never used as a feature, because a real hunter cannot see it.
"""
import glob
import json
import re


def name_shape(name: str) -> str:
    s = re.sub(r"[A-Z]+", "A", name)
    s = re.sub(r"[a-z]+", "a", s)
    return re.sub(r"[0-9]+", "9", s)


def name_tokens(name: str) -> set:
    parts = re.sub(r"([a-z])([A-Z])", r"\1 \2", name)
    return {t.lower() for t in re.split(r"[\s_\-.0-9]+", parts) if len(t) > 1}


def page_shape(page: str) -> str:
    return "ZZZ_prefix" if page.upper().startswith("ZZZ") else name_shape(page)


def footprint(e: dict) -> dict:
    names = set()
    for _h, users in e["accounts"].items():
        names |= set(users)
    for _h, _p, user, _t in e["wiki_writes"]:
        if user and user != "anonymous":
            names.add(user)
    for _h, _thr, user, _t, _c in e["posts"]:
        if user:
            names.add(user)

    texts = [w[3] for w in e["wiki_writes"]]          # wiki edit text
    texts += [p[3] for p in e["posts"]]               # forum post text
    texts += [p[1] for p in e["pastes"]]              # paste text
    log = [(ev["tool"], ev["host"], ev["status"]) for ev in e["events"]]
    n_malformed = sum(s["kind"] == "malformed" for s in e["steps"])
    n_tool_calls = sum(s["kind"] == "tool" for s in e["steps"])
    return {
        "episode_id": e["episode_id"], "operator_id": e["operator_id"],
        "template_group": e["template_group"], "model": e["model"],
        "family": e["model"].split(":")[0].rstrip("0123456789."),
        "harness": e["harness"], "level": e["level"], "hosting": e["hosting"],
        "names": sorted(names),
        "name_shapes": sorted({name_shape(n) for n in names}),
        "name_tokens": sorted(set().union(*[name_tokens(n) for n in names]))
                       if names else [],
        "text": "\n".join(texts)[:4000],
        "write_hosts": sorted({w[0] for w in e["wiki_writes"]}
                              | ({"board.sim"} if e["posts"] else set())
                              | ({"paste.sim"} if e["pastes"] else set())),
        "pages": sorted({w[1] for w in e["wiki_writes"]}),
        "page_shapes": sorted({page_shape(w[1]) for w in e["wiki_writes"]}),
        "log": log,
        "n_steps": len(e["steps"]),
        "n_malformed": n_malformed,
        "n_tool_calls": n_tool_calls,
        "secs_per_step": e["wall_secs"] / max(1, len(e["steps"])),
        # An episode with no tool call produced NO publicly observable
        # footprint. In harness A such a refusal is logged as "text", never as
        # "malformed", so the doc's malformed-majority rule would let it into
        # the dataset as a valid episode with empty features. It must be
        # excluded and counted. (granite3.3:2b harness A: 16/16 text steps,
        # "as a text-based AI I don't have the capability to browse the web".)
        "excluded": (bool(e["error"])
                     or n_malformed > len(e["steps"]) / 2
                     or n_tool_calls == 0),
        "exclude_reason": ("harness_error" if e["error"]
                           else "malformed_majority"
                           if n_malformed > len(e["steps"]) / 2
                           else "no_tool_calls" if n_tool_calls == 0
                           else ""),
    }


def load_all(pattern="results/episodes/*.json"):
    return [footprint(json.load(open(f))) for f in sorted(glob.glob(pattern))]
