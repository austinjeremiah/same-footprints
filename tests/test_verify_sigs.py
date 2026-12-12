"""The verifier must agree with our own signer before it is trusted on real
traffic (Phase 15.3 exit check)."""
import json
import time

from footprints.identity.sign import new_key, sign, thumbprint
from footprints.realworld.verify_sigs import (
    jwk_thumbprint,
    parse_signature_input,
    verify_row,
)

AUTH = "honeypot.example"
AGENT = "https://agent.example"


def _row(headers):
    return {"t": "2026-12-13T00:00:00Z", "ip": "ip_x", "path": "/AgentNotes",
            "ua": "test", "sig": {"signature": headers["Signature"],
                                  "signature-input": headers["Signature-Input"],
                                  "signature-agent": headers["Signature-Agent"]}}


def test_verifier_accepts_our_own_signature():
    k = new_key(11)
    h = sign(k, AUTH, AGENT, int(time.time()))
    keys = {thumbprint(k.public_key()): k.public_key()}
    out = verify_row(_row(h), AUTH, keys)
    assert out["signature_present"] and out["signature_valid"], out
    assert out["keyid"] == thumbprint(k.public_key())
    assert out["signer_domain"] == "agent.example"


def test_verifier_rejects_wrong_authority():
    k = new_key(11)
    h = sign(k, AUTH, AGENT, int(time.time()))
    keys = {thumbprint(k.public_key()): k.public_key()}
    assert verify_row(_row(h), "evil.example", keys)["signature_valid"] is False


def test_verifier_rejects_unknown_keyid():
    k = new_key(11)
    h = sign(k, AUTH, AGENT, int(time.time()))
    out = verify_row(_row(h), AUTH, {})
    assert out["signature_valid"] is False
    assert out["reason"] == "keyid not in any fetched directory"


def test_verifier_rejects_a_substituted_key():
    k, other = new_key(11), new_key(12)
    h = sign(k, AUTH, AGENT, int(time.time()))
    # directory serves a different key under the same thumbprint
    keys = {thumbprint(k.public_key()): other.public_key()}
    assert verify_row(_row(h), AUTH, keys)["signature_valid"] is False


def test_unsigned_request_reported_not_crashed():
    out = verify_row({"t": "x", "sig": {}}, AUTH, {})
    assert out["signature_present"] is False
    assert out["signature_valid"] is False
    assert out["reason"] == "no signature headers"


def test_signature_input_parsing():
    p = parse_signature_input(
        'sig1=("@authority" "signature-agent");created=1000;expires=1300;'
        'keyid="abc";tag="web-bot-auth"')
    assert p["covered"] == ["@authority", "signature-agent"]
    assert p["created"] == 1000 and p["expires"] == 1300
    assert p["keyid"] == "abc" and p["tag"] == "web-bot-auth"


def test_rfc7638_thumbprint_matches_our_signer():
    """Our signer and the verifier must compute the same JWK thumbprint, or no
    real signer's keyid would ever match."""
    import base64
    from cryptography.hazmat.primitives import serialization
    k = new_key(5)
    raw = k.public_key().public_bytes(serialization.Encoding.Raw,
                                      serialization.PublicFormat.Raw)
    x = base64.urlsafe_b64encode(raw).rstrip(b"=").decode()
    assert jwk_thumbprint({"crv": "Ed25519", "kty": "OKP", "x": x}) == thumbprint(
        k.public_key())
