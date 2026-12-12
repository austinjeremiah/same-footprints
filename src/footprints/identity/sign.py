"""Minimal Web Bot Auth-style signing. Sandbox only, synthetic keys.

Follows the IETF draft's shape (signed @authority and signature-agent, created,
expires, keyid as a JWK thumbprint, tag="web-bot-auth"). It does not need to
interoperate: Phase 15 uses a standard library for real traffic.
"""
import base64
import hashlib
import json

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)


def b64u(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def new_key(seed: int) -> Ed25519PrivateKey:
    """Deterministic synthetic key. Never used for anything real."""
    return Ed25519PrivateKey.from_private_bytes(
        hashlib.sha256(f"synthetic-{seed}".encode()).digest())


def thumbprint(pub: Ed25519PublicKey) -> str:
    raw = pub.public_bytes(serialization.Encoding.Raw,
                           serialization.PublicFormat.Raw)
    jwk = json.dumps({"crv": "Ed25519", "kty": "OKP", "x": b64u(raw)},
                     separators=(",", ":"), sort_keys=True)
    return b64u(hashlib.sha256(jwk.encode()).digest())


def base(authority, agent, created, expires, keyid):
    params = (f'("@authority" "signature-agent");created={created};'
              f'expires={expires};keyid="{keyid}";tag="web-bot-auth"')
    msg = (f'"@authority": {authority}\n'
           f'"signature-agent": {agent}\n'
           f'"@signature-params": {params}')
    return msg, params


def sign(key: Ed25519PrivateKey, authority: str, agent: str, created: int) -> dict:
    kid = thumbprint(key.public_key())
    msg, params = base(authority, agent, created, created + 300, kid)
    return {"Signature-Input": f"sig1={params}",
            "Signature": f"sig1=:{base64.b64encode(key.sign(msg.encode())).decode()}:",
            "Signature-Agent": agent, "keyid": kid}


def verify(pub: Ed25519PublicKey, headers: dict, authority: str) -> bool:
    try:
        params = headers["Signature-Input"].split("=", 1)[1]
        created = int(params.split("created=")[1].split(";")[0])
        expires = int(params.split("expires=")[1].split(";")[0])
        msg, _ = base(authority, headers["Signature-Agent"], created, expires,
                      headers["keyid"])
        sig = base64.b64decode(headers["Signature"].split(":")[1])
        pub.verify(sig, msg.encode())
        return True
    except Exception:  # noqa: BLE001
        return False
