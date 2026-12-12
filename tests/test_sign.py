"""Phase 11 exit check: sign then verify passes; tampering fails."""
from footprints.identity.sign import new_key, sign, thumbprint, verify


def test_sign_then_verify_passes():
    k = new_key(1)
    h = sign(k, "honeypot.example", "https://agent.example", 1000)
    assert verify(k.public_key(), h, "honeypot.example")


def test_changed_authority_fails():
    k = new_key(1)
    h = sign(k, "honeypot.example", "https://agent.example", 1000)
    assert not verify(k.public_key(), h, "evil.example")


def test_another_key_fails():
    k, other = new_key(1), new_key(2)
    h = sign(k, "honeypot.example", "https://agent.example", 1000)
    assert not verify(other.public_key(), h, "honeypot.example")


def test_keyid_is_a_stable_jwk_thumbprint():
    assert thumbprint(new_key(7).public_key()) == thumbprint(new_key(7).public_key())
    assert thumbprint(new_key(7).public_key()) != thumbprint(new_key(8).public_key())


def test_tampered_signature_fails():
    k = new_key(1)
    h = sign(k, "honeypot.example", "https://agent.example", 1000)
    h["Signature-Agent"] = "https://someone-else.example"
    assert not verify(k.public_key(), h, "honeypot.example")
