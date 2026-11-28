"""Signed certificate helpers. Pure Python, no network.

A certificate is hash bound, not signed with a private key.
signature = SHA-256 over the canonical JSON of contract hash,
sequence hash, worker digest, container digest, metrics, and mode.
Any change to those fields breaks the signature.
"""
import hashlib
import json


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def build_certificate(stage, target_id, contract_hash, sequence, metrics, worker_digest, container_digest, mode, extra=None):
    payload = {
        "stage": stage,
        "target_id": target_id,
        "contract_hash": contract_hash,
        "sequence_sha256": sha256_text(sequence),
        "sequence_length": len(sequence),
        "metrics": metrics,
        "worker_digest": worker_digest,
        "container_digest": container_digest,
        "mode": mode,
        "mock": mode == "mock",
    }
    if extra:
        payload.update(extra)
    payload["signature"] = sha256_text(canonical(payload))
    return payload


def verify_certificate(cert):
    """Return (ok, reason). ok is False on any tamper or missing mock label."""
    cert = dict(cert)
    sig = cert.pop("signature", None)
    if sig is None:
        return False, "missing signature"
    if cert.get("mode") == "mock" and cert.get("mock") is not True:
        return False, "mock mode must carry mock true"
    if cert.get("mode") != "mock" and cert.get("mock") is True:
        return False, "mock flag does not match mode"
    expected = sha256_text(canonical(cert))
    if sig != expected:
        return False, "signature mismatch, cert was changed"
    return True, "ok"
