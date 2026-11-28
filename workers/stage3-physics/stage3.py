"""Stage 3 physics worker, mock mode only in this build.

Mock mode returns deterministic placeholder metrics in the passing
range, derived from the sequence hash. Every mock result is labelled
mock true. This is not a Rosetta or OpenMM result.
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

from certificate import build_certificate, sha256_file  # noqa: E402
from target_contract import load_all_contracts  # noqa: E402

WORKER_DIGEST = sha256_file(Path(__file__).resolve())
CONTAINER_DIGEST = "mock-container:stage3-local-0.1.0"


def mock_metrics(sequence, contract_hash):
    h = hashlib.sha256(("stage3:" + contract_hash + sequence).encode()).hexdigest()
    n = int(h[:8], 16)
    return {
        "rosetta_ddg_kcal_per_mol": round(-14.0 - (n % 500) / 100.0, 2),
        "delta_sasa_a2": round(1250 + (n % 400), 1),
        "interface_hbonds": 6 + (n % 4),
        "buns": n % 2,
        "shape_complementarity": round(0.68 + (n % 20) / 100.0, 2),
        "md_rmsd_20ns_angstrom": round(1.4 + (n % 90) / 100.0, 2),
        "note": "Mock values are placeholders, not physics output.",
    }


def check_metrics(metrics, constraints):
    failures = []
    if metrics["rosetta_ddg_kcal_per_mol"] > constraints["max_rosetta_ddg_kcal"]:
        failures.append("Rosetta ddG is above the limit")
    if metrics["delta_sasa_a2"] < constraints["min_delta_sasa_a2"]:
        failures.append("Buried surface area is below the limit")
    if metrics["interface_hbonds"] < constraints["min_interface_hbonds"]:
        failures.append("Interface hydrogen bonds are below the limit")
    if metrics["buns"] > constraints["max_buns"]:
        failures.append("Buried unsatisfied polar atoms are above the limit")
    if metrics["md_rmsd_20ns_angstrom"] > constraints["max_md_rmsd_20ns_angstrom"]:
        failures.append("MD RMSD is above the limit")
    return failures


def main():
    p = argparse.ArgumentParser(description="Stage 3 mock physics worker")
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
        metrics["rosetta_ddg_kcal_per_mol"] = -2.0
    failures = check_metrics(metrics, contract["constraints"])
    cert = build_certificate("stage3", args.target, contract["_contract_hash"], args.seq, metrics, WORKER_DIGEST, CONTAINER_DIGEST, args.mode, extra={"passed": not failures, "failures": failures})
    Path(args.out).write_text(json.dumps(cert, indent=2), encoding="utf-8")
    print(json.dumps(cert, indent=2))
    return 0 if cert["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
