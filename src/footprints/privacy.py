"""Keyed pseudonymisation for anything touching real humans.

Real usernames, IPs and repo names must pass through pseudo() before they are
written anywhere outside secrets/ (which is git-ignored).
"""
import hashlib
import hmac
import os

from .config import ROOT  # noqa: F401  (ensures .env is loaded)


def _secret() -> bytes:
    return os.environ.get("HASH_SECRET", "").encode()


def pseudo(value: str, kind: str) -> str:
    """Stable, keyed pseudonym. Same input -> same id; not reversible without the secret."""
    secret = _secret()
    if not secret:
        raise RuntimeError("Set HASH_SECRET in .env before touching real data")
    digest = hmac.new(secret, f"{kind}:{value}".encode(), hashlib.sha256).hexdigest()
    return f"{kind}_{digest[:12]}"
