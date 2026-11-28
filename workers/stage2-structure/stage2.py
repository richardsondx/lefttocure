"""Stage 2 structural co-fold worker, mock mode only in this build.

Mock mode returns deterministic placeholder metrics in the passing
range, derived from the sequence hash. Every mock result is labelled
mock true. This is not a Boltz-1 or Chai-1 result.
GPU mode refuses with no CUDA and records the refusal, never fakes
a GPU result.
"""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "packages" / "schemas"))
sys.path.insert(0, str(ROOT / "packages" / "targets"))

from certificate import build_certificate, sha256_file  # noqa: E402
from target_contract import load_all_contracts  # noqa: E402

WORKER_DIGEST = sha256_file(Path(__file__).resolve())
CONTAINER_DIGEST = "mock-container:stage2-local-0.1.0"


def mock_metrics(sequence, contract_hash):
    h = hashlib.sha256((contract_hash + sequence).encode()).hexdigest()
    n = int(h[:8], 16)
    return {
        "plddt": round(88.0 + (n % 600) / 100.0, 2),
        "iptm": round(0.82 + (n % 90) / 1000.0, 3),
        "pae_interaction_angstrom": round(3.2 + (n % 150) / 100.0, 2),
        "sc_rmsd_angstrom": round(0.8 + (n % 60) / 100.0, 2),
        "epitope_lock_contacts": 5,
        "epitope_lock_required": 5,
        "note": "Mock values are placeholders, not model output.",
    }


def check_metrics(metrics, constraints):
    failures = []
    if metrics["plddt"] < constraints["min_plddt"]:
        failures.append(f"pLDDT {metrics['plddt']} is below {constraints['min_plddt']}")
    if metrics["iptm"] < constraints["min_iptm"]:
        failures.append(f"ipTM {metrics['iptm']} is below {constraints['min_iptm']}")
    if metrics["pae_interaction_angstrom"] > constraints["max_pae_interaction_angstrom"]:
        failures.append("pAE is above the limit")
    if metrics["sc_rmsd_angstrom"] > constraints["max_sc_rmsd"]:
        failures.append("Self-consistency RMSD is above the limit")
    if metrics["epitope_lock_contacts"] < metrics["epitope_lock_required"]:
        failures.append("Epitope lock failed")
    return failures


def main():
    p = argparse.ArgumentParser(description="Stage 2 mock co-fold worker")
    p.add_argument("--target", required=True)
    p.add_argument("--seq", required=True)
    p.add_argument("--mode", default="mock", choices=["mock", "gpu"])
    p.add_argument("--out", required=True)
    p.add_argument("--force-fail", action="store_true", help="Test path: force a failing mock result")
    args = p.parse_args()
    contracts = load_all_contracts(ROOT / "packages" / "targets")
    if args.target not in contracts:
        print(f"Unknown target {args.target}", file=sys.stderr)
        return 2
    if args.mode == "gpu":
        if shutil.which("nvidia-smi") is None:
            refusal = {"mode": "gpu", "status": "refused", "reason": "No CUDA device found, nvidia-smi is absent. No GPU result was produced."}
            Path(args.out).write_text(json.dumps(refusal, indent=2), encoding="utf-8")
            print(json.dumps(refusal), file=sys.stderr)
            return 3
    contract = contracts[args.target]
    metrics = mock_metrics(args.seq, contract["_contract_hash"])
    if args.force_fail:
        metrics["plddt"] = 40.0
    failures = check_metrics(metrics, contract["constraints"])
    cert = build_certificate("stage2", args.target, contract["_contract_hash"], args.seq, metrics, WORKER_DIGEST, CONTAINER_DIGEST, args.mode, extra={"passed": not failures, "failures": failures})
    Path(args.out).write_text(json.dumps(cert, indent=2), encoding="utf-8")
    print(json.dumps(cert, indent=2))
    return 0 if cert["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
