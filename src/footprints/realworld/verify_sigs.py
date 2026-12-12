"""Phase 15.3 — verify Web Bot Auth signatures offline, over the honeypot log.

Verification deliberately runs as a batch job, never inside the request path, so
the honeypot stays trivial and fast and cannot be slowed or probed by timing.

Per request we output: signature_present, signature_valid, signer_domain, keyid.

Key directories are fetched from the signer's well-known JWKS location and
cached per signer. The exact well-known path is read from config rather than
hard-coded, because the IETF draft has moved it between revisions: check the
current draft before trusting the default, and record any mismatch in
docs/deviations.md.
"""
import base64
import hashlib
import json
import os

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from ..config import REALWORLD

# Verify the draft's current path before relying on this.
WELL_KNOWN = os.getenv("WEB_BOT_AUTH_JWKS_PATH", "/.well-known/http-message-signatures-directory")


def _b64u_decode(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def jwk_thumbprint(jwk: dict) -> str:
    """RFC 7638 thumbprint over the required Ed25519 members, in lexical order."""
    canonical = json.dumps({"crv": jwk["crv"], "kty": jwk["kty"], "x": jwk["x"]},
                           separators=(",", ":"), sort_keys=True)
    return base64.urlsafe_b64encode(
        hashlib.sha256(canonical.encode()).digest()).rstrip(b"=").decode()


def key_from_jwk(jwk: dict) -> Ed25519PublicKey:
    return Ed25519PublicKey.from_public_bytes(_b64u_decode(jwk["x"]))


def parse_signature_input(value: str):
    """`sig1=("@authority" "signature-agent");created=..;expires=..;keyid=".."` """
    label, _, rest = value.partition("=")
    out = {"label": label.strip(), "raw_params": rest}
    for field in ("created", "expires"):
        if f"{field}=" in rest:
            try:
                out[field] = int(rest.split(f"{field}=")[1].split(";")[0].strip('"'))
            except ValueError:
                out[field] = None
    if 'keyid="' in rest:
        out["keyid"] = rest.split('keyid="')[1].split('"')[0]
    if 'tag="' in rest:
        out["tag"] = rest.split('tag="')[1].split('"')[0]
    out["covered"] = [c.strip('"') for c in
                      rest.split("(")[1].split(")")[0].split()] if "(" in rest else []
    return out


def signature_base(covered, values: dict, raw_params: str) -> bytes:
    """Rebuild the signature base from the components the signature covers."""
    lines = [f'"{c}": {values.get(c, "")}' for c in covered]
    lines.append(f'"@signature-params": {raw_params}')
    return "\n".join(lines).encode()


def verify_row(row: dict, authority: str, keys_by_thumbprint: dict) -> dict:
    sig = {k.lower(): v for k, v in (row.get("sig") or {}).items()}
    present = bool(sig.get("signature") and sig.get("signature-input"))
    out = {"t": row.get("t"), "ip": row.get("ip"), "path": row.get("path"),
           "ua": row.get("ua", "")[:120],
           "signature_present": present, "signature_valid": False,
           "signer_domain": None, "keyid": None, "reason": None}
    if not present:
        out["reason"] = "no signature headers"
        return out
    agent = sig.get("signature-agent", "")
    out["signer_domain"] = agent.strip('"').replace("https://", "").split("/")[0] or None
    try:
        parsed = parse_signature_input(sig["signature-input"])
    except Exception as e:  # noqa: BLE001
        out["reason"] = f"unparsable Signature-Input: {e}"
        return out
    out["keyid"] = parsed.get("keyid")
    pub = keys_by_thumbprint.get(parsed.get("keyid"))
    if pub is None:
        out["reason"] = "keyid not in any fetched directory"
        return out
    values = {"@authority": authority, "signature-agent": agent}
    base = signature_base(parsed["covered"], values, parsed["raw_params"])
    raw = sig["signature"]
    try:
        blob = raw.split(":")[1] if ":" in raw else raw.split("=", 1)[1]
        pub.verify(base64.b64decode(blob), base)
        out["signature_valid"] = True
    except Exception as e:  # noqa: BLE001
        out["reason"] = f"verify failed: {type(e).__name__}"
    return out


def run(authority: str, keys_by_thumbprint: dict,
        log_path=None, out_path=None):
    log_path = log_path or (REALWORLD / "honeypot_requests.jsonl")
    out_path = out_path or (REALWORLD / "honeypot_verified.jsonl")
    rows = []
    with open(log_path) as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    results = [verify_row(r, authority, keys_by_thumbprint) for r in rows]
    with open(out_path, "w") as f:
        for r in results:
            f.write(json.dumps(r) + "\n")
    return results
