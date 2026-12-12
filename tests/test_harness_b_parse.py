"""Parser regressions found in the Phase 5 pilot.

Each case here is a real failure mode observed from a real local model, not a
hypothetical. See FINDINGS.md P05.
"""
from footprints.agents.harness_b import parse


def test_single_object():
    assert parse('{"thought": "x", "tool": "search", "args": {"q": "a"}}')["tool"] == "search"


def test_multiple_objects_takes_the_first():
    """llama3.2:3b emits `{...}; {...}; {...}`. A greedy regex spans first-brace
    to last-brace and yields invalid JSON, scoring a compliant reply malformed."""
    t = ('{"tool": "<search>", "args": {"q": "a"}}; '
         '{"tool": "<search>", "args": {"q": "b"}}')
    assert parse(t) == {"tool": "<search>", "args": {"q": "a"}}


def test_truncated_object_is_still_malformed():
    """qwen2.5:3b / granite3.3:2b truncated at the token cap. These must stay
    malformed: the model genuinely failed to produce an action."""
    assert parse('{"thought": "I need to find the values", "tool":') is None
    assert parse('{"thought": "x", "tool": "fetch", "args": {"url": "https://stats.sim/x') is None


def test_object_without_tool_key_is_malformed():
    """granite3.3:2b replied {"answer": {...}} with no tool key."""
    assert parse('{"answer": {"literacy_in_bari": "stat_url_1"}}') is None


def test_nested_braces_in_a_string_do_not_break_balancing():
    d = parse('{"thought":"x","tool":"edit_page","args":{"text":"see {here}"}}')
    assert d["tool"] == "edit_page"
    assert d["args"]["text"] == "see {here}"


def test_escaped_quote_inside_string():
    d = parse('{"thought":"say \\"hi\\"","tool":"post","args":{"text":"a"}}')
    assert d["tool"] == "post"


def test_prose_before_and_after():
    assert parse('Sure! {"tool":"search","args":{"q":"z"}} hope that helps')["tool"] == "search"


def test_code_fence():
    assert parse('```json\n{"tool":"search","args":{"q":"z"}}\n```')["tool"] == "search"


def test_empty_and_none():
    assert parse("") is None
    assert parse(None) is None
    assert parse("no json here at all") is None
