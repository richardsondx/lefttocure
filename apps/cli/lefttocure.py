"""LeftToCure CLI, Phase 3.

Commands:
  lefttocure targets list
  lefttocure targets pull BIO-001-EGFR-D3
  lefttocure lint --target BIO-001-EGFR-D3 --seq "..."
  lefttocure lint --target BIO-001-EGFR-D3 --fasta design.fasta
  lefttocure submit --target BIO-001-EGFR-D3 --fasta design.fasta
  lefttocure inspect <submission_id>

Lint works offline. It reads local contract files when they exist,
or it fetches the contract from the API. Submit and inspect need the
API. The API base URL comes from LEFTOCURE_API_URL, default
http://127.0.0.1:8001. Localhost calls bypass the proxy.

Exit codes: 0 means worked and passed, 1 means a check failed or
a submission ended in a failed stage, 2 means the API, target, or
input file was bad.
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

CLI_DIR = Path(__file__).resolve().parent
REPO_ROOT = CLI_DIR.parents[1]

sys.path.insert(0, str(REPO_ROOT / "workers" / "stage1-linter"))
sys.path.insert(0, str(REPO_ROOT / "packages" / "schemas"))

try:
    from linter import lint_sequence  # noqa: E402
except ImportError:  # pragma: no cover, lint needs the repo checkout
    lint_sequence = None

try:
    from target_contract import load_all_contracts  # noqa: E402
except ImportError:  # pragma: no cover
    load_all_contracts = None

DEFAULT_API_URL = "http://127.0.0.1:8001"
PASS_SEQ = "AEKQSTDQGSAEKLQSTVIGAEKQSTDQGSAEKLQSTVIGAEKQSTDQGSAEKLQSTVIG"
TERMINAL_STATUSES = {"stage1_failed", "stage2_mock_failed", "stage3_mock_failed", "stage3_mock_passed"}


class ApiError(Exception):
    """Raised when the API cannot be reached or returns an error."""


class InputError(Exception):
    """Raised when the target, sequence, or file is bad."""


def api_url():
    return os.environ.get("LEFTOCURE_API_URL", DEFAULT_API_URL).rstrip("/")


def _opener():
    # Bypass the proxy for localhost, as plain localhost calls fail here.
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


def api_get(path):
    try:
        req = urllib.request.Request(api_url() + path, method="GET")
        with _opener().open(req, timeout=30) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        try:
            detail = json.loads(exc.read().decode()).get("detail", str(exc))
        except Exception:
            detail = str(exc)
        raise ApiError(f"API returned {exc.code}: {detail}")
    except (urllib.error.URLError, OSError) as exc:
        raise ApiError(f"Cannot reach the API at {api_url()}: {exc}")


def api_post(path, body):
    try:
        data = json.dumps(body).encode()
        req = urllib.request.Request(api_url() + path, method="POST", data=data)
        req.add_header("Content-Type", "application/json")
        with _opener().open(req, timeout=120) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        try:
            detail = json.loads(exc.read().decode()).get("detail", str(exc))
        except Exception:
            detail = str(exc)
        raise ApiError(f"API returned {exc.code}: {detail}")
    except (urllib.error.URLError, OSError) as exc:
        raise ApiError(f"Cannot reach the API at {api_url()}: {exc}")


def local_contracts():
    targets_dir = os.environ.get("LEFTOCURE_TARGETS_DIR", str(REPO_ROOT / "packages" / "targets"))
    if load_all_contracts is None:
        return {}
    try:
        return load_all_contracts(Path(targets_dir))
    except Exception:
        return {}


def get_contract(target_id):
    contracts = local_contracts()
    if target_id in contracts:
        return contracts[target_id]
    target = api_get(f"/targets/{target_id}")
    return {"target_id": target["target_id"], "constraints": target["constraints"]}


def list_targets():
    try:
        return api_get("/targets")
    except ApiError:
        contracts = local_contracts()
        if not contracts:
            raise
        return [
            {
                "target_id": c["target_id"],
                "name": c["name"],
                "area": c["area"],
                "pdb_id": c["pdb_source"]["pdb_id"],
                "epitope_hotspots": c["epitope_hotspots"],
                "contract_hash": c["_contract_hash"],
                "constraints": c["constraints"],
                "wetlab_goal": c["wetlab_goal"],
            }
            for c in contracts.values()
        ]


def parse_fasta(path):
    text = Path(path).read_text(encoding="utf-8")
    lines = [line.strip() for line in text.splitlines() if line.strip() and not line.strip().startswith(">")]
    if not lines:
        raise InputError(f"No sequence found in {path}.")
    return "".join(lines).upper()


def read_sequence(seq_arg, fasta_arg):
    if seq_arg:
        return seq_arg.strip().upper()
    if fasta_arg:
        try:
            return parse_fasta(fasta_arg)
        except FileNotFoundError:
            raise InputError(f"FASTA file not found: {fasta_arg}")
        except OSError as exc:
            raise InputError(f"Cannot read FASTA file {fasta_arg}: {exc}")
    raise InputError("Give a sequence with --seq or a file with --fasta.")


def lint_local(target_id, sequence):
    if lint_sequence is None:
        raise InputError("Local linter is not available. Run the CLI from the repo checkout.")
    contract = get_contract(target_id)
    result = lint_sequence(sequence, contract)
    return {
        "passed": result.passed,
        "sequence": result.sequence,
        "metrics": result.metrics,
        "failures": result.failures,
    }


def format_failure(failure):
    residues = failure.get("residue_indices") or []
    shown = ", ".join(str(i + 1) for i in residues) if residues else "none"
    lines = [
        f"  {failure.get('code')}: {failure.get('message')}",
        f"  Residues: {shown}",
        f"  Fix: {failure.get('fix', 'Change the sequence and run the linter again.')}",
    ]
    return "\n".join(lines)


def format_lint(result, target_id):
    lines = [f"Target: {target_id}"]
    if result["passed"]:
        lines.append("Stage 1: PASS")
    else:
        lines.append("Stage 1: FAIL")
    metrics = result.get("metrics") or {}
    if metrics:
        lines.append(
            "Metrics: length {length}, GRAVY {gravy}, charge {net_charge_ph74}, "
            "aggregation {aggregation_risk}, complexity {shannon_complexity_bits}".format(
                length=metrics.get("length"),
                gravy=metrics.get("gravy"),
                net_charge_ph74=metrics.get("net_charge_ph74"),
                aggregation_risk=metrics.get("aggregation_risk"),
                shannon_complexity_bits=metrics.get("shannon_complexity_bits"),
            )
        )
    for failure in result.get("failures") or []:
        lines.append(format_failure(failure))
    return "\n".join(lines)


def format_stage(name, block):
    if block is None:
        return f"{name}: not run"
    mock = "mock" if block.get("mock") else "real"
    passed = block.get("passed")
    lines = [f"{name}: {'PASS' if passed else 'FAIL'} ({mock})"]
    metrics = block.get("metrics") or {}
    if metrics:
        shown = {k: v for k, v in metrics.items() if k != "note"}
        lines.append("  Metrics: " + ", ".join(f"{k}={v}" for k, v in shown.items()))
        if "note" in metrics:
            lines.append("  Note: " + str(metrics["note"]))
    for failure in block.get("failures") or []:
        if isinstance(failure, dict):
            lines.append(format_failure(failure))
        else:
            lines.append(f"  {failure}")
    return "\n".join(lines)


def format_inspect(sub):
    lines = [
        f"Submission: {sub.get('submission_id')}",
        f"Target: {sub.get('target_id')}",
        f"Status: {sub.get('status')}",
    ]
    stage1 = sub.get("stage1") or {}
    if stage1:
        lines.append(f"Stage 1: {'PASS' if stage1.get('passed') else 'FAIL'}")
        for failure in stage1.get("failures") or []:
            lines.append(format_failure(failure))
    lines.append(format_stage("Stage 2", sub.get("stage2")))
    lines.append(format_stage("Stage 3", sub.get("stage3")))
    job_log = sub.get("job_log") or []
    if job_log:
        lines.append("Queue: " + " -> ".join(j["queue"] for j in job_log))
    return "\n".join(lines)


def cmd_targets_list(args):
    try:
        targets = list_targets()
    except ApiError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(targets, indent=2))
        return 0
    for t in targets:
        print(f"{t['target_id']}  {t['name']}  {t['area']}  PDB {t['pdb_id']}")
    return 0


def cmd_targets_pull(args):
    try:
        target = api_get(f"/targets/{args.target_id}")
    except ApiError:
        contracts = local_contracts()
        if args.target_id not in contracts:
            print(f"Error: unknown target {args.target_id}", file=sys.stderr)
            return 2
        c = contracts[args.target_id]
        target = {
            "target_id": c["target_id"], "name": c["name"], "area": c["area"],
            "pdb_id": c["pdb_source"]["pdb_id"], "epitope_hotspots": c["epitope_hotspots"],
            "contract_hash": c["_contract_hash"], "constraints": c["constraints"],
            "wetlab_goal": c["wetlab_goal"],
        }
    text = json.dumps(target, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        print(text)
    return 0


def cmd_lint(args):
    try:
        sequence = read_sequence(args.seq, args.fasta)
        result = lint_local(args.target, sequence)
    except (InputError, ApiError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(format_lint(result, args.target))
    return 0 if result["passed"] else 1


def cmd_submit(args):
    try:
        sequence = read_sequence(args.seq, args.fasta)
        status, sub = api_post("/submissions", {"target_id": args.target, "sequence": sequence, "contributor": args.contributor})
    except (InputError, ApiError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    sub_id = sub.get("submission_id")
    if args.wait:
        deadline = time.time() + 120
        while sub.get("status") not in TERMINAL_STATUSES and time.time() < deadline:
            time.sleep(1)
            try:
                sub = api_get(f"/submissions/{sub_id}")
            except ApiError as exc:
                print(f"Error: {exc}", file=sys.stderr)
                return 2
    if args.json:
        print(json.dumps(sub, indent=2))
    else:
        print(format_inspect(sub))
    return 0 if sub.get("status") == "stage3_mock_passed" else 1


def cmd_inspect(args):
    try:
        sub = api_get(f"/submissions/{args.submission_id}")
    except ApiError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(sub, indent=2))
    else:
        print(format_inspect(sub))
    return 0 if sub.get("status") == "stage3_mock_passed" else 1


def build_parser():
    p = argparse.ArgumentParser(prog="lefttocure", description="LeftToCure agent CLI. Design proteins. Prove they work.")
    sub = p.add_subparsers(dest="command", required=True)

    t = sub.add_parser("targets", help="List or pull target contracts.")
    tsub = t.add_subparsers(dest="targets_command", required=True)
    tl = tsub.add_parser("list", help="List the open targets.")
    tl.add_argument("--json", action="store_true", help="Print JSON.")
    tl.set_defaults(func=cmd_targets_list)
    tp = tsub.add_parser("pull", help="Pull one target contract.")
    tp.add_argument("target_id", help="Target id, such as BIO-001-EGFR-D3.")
    tp.add_argument("--out", help="Write the contract JSON to this file.")
    tp.add_argument("--json", action="store_true", help="Print JSON.")
    tp.set_defaults(func=cmd_targets_pull)

    li = sub.add_parser("lint", help="Run the local Stage 1 linter. Works offline.")
    li.add_argument("--target", required=True, help="Target id, such as BIO-001-EGFR-D3.")
    li.add_argument("--seq", help="Candidate sequence.")
    li.add_argument("--fasta", help="FASTA file with one candidate sequence.")
    li.add_argument("--json", action="store_true", help="Print JSON.")
    li.set_defaults(func=cmd_lint)

    su = sub.add_parser("submit", help="Submit a sequence to the API.")
    su.add_argument("--target", required=True, help="Target id, such as BIO-001-EGFR-D3.")
    su.add_argument("--seq", help="Candidate sequence.")
    su.add_argument("--fasta", help="FASTA file with one candidate sequence.")
    su.add_argument("--contributor", default="anonymous", help="Contributor name.")
    su.add_argument("--wait", action="store_true", help="Poll inspect until the submission reaches a terminal status.")
    su.add_argument("--json", action="store_true", help="Print JSON.")
    su.set_defaults(func=cmd_submit)

    ins = sub.add_parser("inspect", help="Inspect one submission.")
    ins.add_argument("submission_id", help="Submission id, such as sub_0123456789ab.")
    ins.add_argument("--json", action="store_true", help="Print JSON.")
    ins.set_defaults(func=cmd_inspect)

    return p


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
