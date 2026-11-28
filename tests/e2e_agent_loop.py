"""End to end agent loop test, Phase 3.

Starts the real API on a local port with a temp database, then runs
the real CLI and the real MCP server against it. Exits 0 only when
every step passes. No network beyond localhost. Mock results only.

Usage:
  .venv/bin/python tests/e2e_agent_loop.py
"""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENV_PY = ROOT / ".venv" / "bin" / "python"
TARGET = "BIO-001-EGFR-D3"
PORT = 8003
BASE = f"http://127.0.0.1:{PORT}"
# Passes the linter, 80 percent identity to the known passing sequence.
PASS_SEQ = "AEKQTTDQGTAEKLASTVIS" * 3
BAD_SEQ = "KKKKRRRR" * 8

STEP = 0


def step(name, ok, detail=""):
    global STEP
    STEP += 1
    print(f"STEP {STEP} {'PASS' if ok else 'FAIL'}: {name} {detail}".rstrip())
    if not ok:
        raise SystemExit(1)


def http_get(path):
    req = urllib.request.Request(BASE + path, method="GET")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=30) as resp:
        return resp.status, resp.read().decode()


def run_cli(args, expect):
    venv_cli = ROOT / ".venv" / "bin" / "lefttocure"
    if venv_cli.exists():
        cmd = [str(venv_cli)]
    elif shutil.which("lefttocure"):
        cmd = ["lefttocure"]
    else:
        cmd = [str(VENV_PY), str(ROOT / "apps" / "cli" / "lefttocure.py")]
    env = dict(os.environ, LEFTOCURE_API_URL=BASE, no_proxy="127.0.0.1,localhost")
    proc = subprocess.run(cmd + args, capture_output=True, text=True, timeout=120, env=env, cwd=ROOT)
    ok = proc.returncode == expect
    step(f"CLI {' '.join(args[:2])} exit {proc.returncode}, want {expect}", ok, proc.stdout.strip().splitlines()[-1][:120] if proc.stdout.strip() else proc.stderr.strip()[:120])
    return proc


def frame(payload):
    body = json.dumps(payload).encode()
    return b"Content-Length: " + str(len(body)).encode() + b"\r\n\r\n" + body


def read_frame(proc):
    header = proc.stdout.readline()
    if not header:
        return None
    length = int(header.decode().split(":", 1)[1].strip())
    proc.stdout.readline()
    return json.loads(proc.stdout.read(length).decode())


def main():
    tmp = Path(tempfile.mkdtemp(prefix="lefttocure-e2e-"))
    db_path = tmp / "e2e.db"
    fasta_path = tmp / "design.fasta"
    fasta_path.write_text(">design-e2e\n" + PASS_SEQ + "\n", encoding="utf-8")
    env = dict(os.environ, LEFTOCURE_DB_PATH=str(db_path), no_proxy="127.0.0.1,localhost", PYTHONPATH=str(ROOT))
    server = subprocess.Popen(
        [str(VENV_PY), "-m", "uvicorn", "apps.api.main:app", "--port", str(PORT), "--host", "127.0.0.1"],
        cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    try:
        ok = False
        for _ in range(30):
            try:
                status, body = http_get("/health")
                ok = status == 200 and json.loads(body)["status"] == "ok"
                break
            except Exception:
                time.sleep(1)
        step("API health on port 8003", ok)

        status, body = http_get("/AGENT.md")
        step("GET /AGENT.md serves the protocol", status == 200 and "lefttocure targets list" in body and "FORBIDDEN_MOTIF" in body)

        run_cli(["targets", "list"], 0)
        out = run_cli(["targets", "pull", TARGET, "--out", str(tmp / "BIO-001.json")], 0)
        step("targets pull wrote a file", (tmp / "BIO-001.json").exists())

        run_cli(["lint", "--target", TARGET, "--seq", PASS_SEQ], 0)
        bad = run_cli(["lint", "--target", TARGET, "--seq", BAD_SEQ, "--json"], 1)
        data = json.loads(bad.stdout)
        codes = [f["code"] for f in data["failures"]]
        step("bad lint names CHARGE_TOO_HIGH with residues", "CHARGE_TOO_HIGH" in codes and any(f["residue_indices"] for f in data["failures"] if f["code"] == "CHARGE_TOO_HIGH"), str(codes))

        sub = run_cli(["submit", "--target", TARGET, "--fasta", str(fasta_path), "--wait", "--json"], 0)
        sub_data = json.loads(sub.stdout)
        step("submit reached stage3_mock_passed", sub_data["status"] == "stage3_mock_passed", sub_data["status"])
        step("stage 2 and 3 are labelled mock", sub_data["stage2"]["mock"] is True and sub_data["stage3"]["mock"] is True)
        sub_id = sub_data["submission_id"]

        got = run_cli(["inspect", sub_id, "--json"], 0)
        got_data = json.loads(got.stdout)
        step("inspect returns the same submission", got_data["submission_id"] == sub_id and got_data["status"] == "stage3_mock_passed")

        dup = run_cli(["submit", "--target", TARGET, "--fasta", str(fasta_path), "--json"], 1)
        dup_data = json.loads(dup.stdout)
        dup_codes = [f["code"] for f in dup_data["stage1"]["failures"]]
        step("duplicate submit fails with DUPLICATE_TOO_SIMILAR", dup_data["status"] == "stage1_failed" and "DUPLICATE_TOO_SIMILAR" in dup_codes, str(dup_codes))

        mcp = subprocess.Popen(
            [str(VENV_PY), str(ROOT / "apps" / "cli" / "mcp_server.py")],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=False, cwd=ROOT,
            env=dict(os.environ, LEFTOCURE_API_URL=BASE),
        )
        try:
            mcp.stdin.write(frame({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}))
            mcp.stdin.flush()
            resp = read_frame(mcp)
            step("MCP initialize", resp and resp["result"]["serverInfo"]["name"] == "lefttocure-mcp")
            mcp.stdin.write(frame({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}))
            mcp.stdin.flush()
            resp = read_frame(mcp)
            names = [t["name"] for t in resp["result"]["tools"]]
            step("MCP lists 5 tools", names == ["list_targets", "get_target", "lint_sequence", "submit_sequence", "inspect_submission"], str(names))
            mcp.stdin.write(frame({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "lint_sequence", "arguments": {"target_id": TARGET, "sequence": PASS_SEQ}}}))
            mcp.stdin.flush()
            resp = read_frame(mcp)
            lint_data = json.loads(resp["result"]["content"][0]["text"])
            step("MCP lint_sequence passes", lint_data["passed"] is True)
        finally:
            mcp.stdin.close()
            mcp.wait(timeout=10)

        print(f"E2E AGENT LOOP PASSED, {STEP} steps")
        return 0
    finally:
        server.send_signal(signal.SIGTERM)
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
