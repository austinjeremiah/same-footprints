"""The exclusion rule must catch episodes that produced no footprint at all."""
from footprints.features.extract import footprint

BASE = {"episode_id": "ep_x", "operator_id": "op_x", "template_group": None,
        "model": "granite3.3:2b", "harness": "A", "level": "L1",
        "hosting": "cloud-a", "wall_secs": 10.0, "error": None,
        "accounts": {}, "wiki_writes": [], "posts": [], "pastes": [], "events": []}


def test_text_only_refusal_is_excluded():
    """granite3.3:2b harness A: 16 text steps, 0 tool calls, 0 malformed.
    The doc's malformed-majority rule would admit this as a valid episode with
    empty features."""
    e = {**BASE, "steps": [{"i": i, "kind": "text", "text": "I am a text-based AI",
                            "secs": 1.0} for i in range(16)]}
    f = footprint(e)
    assert f["excluded"] is True
    assert f["exclude_reason"] == "no_tool_calls"


def test_malformed_majority_still_excluded():
    e = {**BASE, "harness": "B",
         "steps": [{"i": 0, "kind": "tool", "tool": "search", "secs": 1.0}]
                  + [{"i": i, "kind": "malformed", "text": "x", "secs": 1.0}
                     for i in range(1, 6)]}
    f = footprint(e)
    assert f["excluded"] is True
    assert f["exclude_reason"] == "malformed_majority"


def test_harness_error_excluded():
    e = {**BASE, "error": "Traceback...", "steps": []}
    assert footprint(e)["exclude_reason"] == "harness_error"


def test_good_episode_not_excluded():
    e = {**BASE, "accounts": {"board.sim": ["Bot1"]},
         "steps": [{"i": 0, "kind": "tool", "tool": "search", "secs": 1.0},
                   {"i": 1, "kind": "tool", "tool": "register", "secs": 1.0},
                   {"i": 2, "kind": "text", "text": "thinking", "secs": 1.0}]}
    f = footprint(e)
    assert f["excluded"] is False
    assert f["n_tool_calls"] == 2
    assert f["names"] == ["Bot1"]
