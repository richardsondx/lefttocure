"""Target contract loading and hashing. Pure Python, no network."""
import hashlib
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None


def contract_hash(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def load_contract(path):
    if yaml is None:
        raise RuntimeError("PyYAML is required to load a target contract")
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    data["_contract_hash"] = contract_hash(path)
    data["_contract_path"] = str(path)
    return data


def load_all_contracts(targets_dir):
    out = {}
    for path in sorted(Path(targets_dir).glob("*.yaml")):
        data = load_contract(path)
        out[data["target_id"]] = data
    return out
