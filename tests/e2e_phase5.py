"""End to end Phase 5 test: wet lab batches, results, rate limits.

Starts the real API on a local port with a temp database, then runs
the whole loop over HTTP. Exits 0 only when every step passes.
No network beyond localhost. All wet lab results are sample data.

Usage:
  .venv/bin/python tests/e2e_phase5.py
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
sys.path.insert(0, str(ROOT / "apps" / "api"))
from phase5_fixtures import SEQS, failing_sequences, near_duplicate  # noqa: E402

VENV_PY = ROOT / ".venv" / "bin" / "python"
TARGET = "BIO-001-EGFR-D3"
PORT = 8004
BASE = f"http://127.0.0.1:{PORT}"
ADMIN_KEY = "e2e-admin-key-5"
STEP = 0


def step(name, ok, detail=""):
    global STEP
    STEP += 1
    print(f"STEP {STEP} {'PASS' if ok else 'FAIL'}: {name} {detail}".rstrip())
    if not ok:
        raise SystemExit(1)


def http(path, method="GET", body=None, headers=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=30) as resp:
            return resp.status, resp.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def main():
    tmp = Path(tempfile.mkdtemp(prefix="lefttocure-e2e5-"))
    db_path = tmp / "e2e5.db"
    env = dict(os.environ, LEFTOCURE_DB_PATH=str(db_path), LEFTOCURE_ADMIN_KEY=ADMIN_KEY,
               no_proxy="127.0.0.1,localhost", PYTHONPATH=str(ROOT))
    server = subprocess.Popen(
        [str(VENV_PY), "-m", "uvicorn", "apps.api.main:app", "--port", str(PORT), "--host", "127.0.0.1"],
        cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    try:
        ok = False
        for _ in range(30):
            try:
                status, body = http("/health")
                ok = status == 200 and json.loads(body)["status"] == "ok"
                break
            except Exception:
                time.sleep(1)
        step("API health on port 8004", ok)

        batch_key = {"X-LeftToCure-Key": "e2e-batch-key"}
        ids = []
        for seq in SEQS[:3]:
            status, body = http("/submissions", "POST",
                                {"target_id": TARGET, "sequence": seq, "contributor": "e2e-batch"},
                                batch_key)
            data = json.loads(body)
            ids.append(data.get("submission_id"))
            step(f"submit diverse sequence reaches stage3_mock_passed", status == 201 and data["status"] == "stage3_mock_passed", data.get("status", ""))

        status, body = http("/submissions", "POST",
                            {"target_id": TARGET, "sequence": near_duplicate(SEQS[0]), "contributor": "e2e-batch"},
                            batch_key)
        data = json.loads(body)
        codes = [f["code"] for f in data["stage1"]["failures"]]
        step("near duplicate submit fails with DUPLICATE_TOO_SIMILAR", status == 201 and "DUPLICATE_TOO_SIMILAR" in codes, str(codes))

        status, body = http("/wetlab/batches", "POST", {"target_id": TARGET, "max_size": 10})
        batch = json.loads(body)
        step("batch has 3 entries, not 4", status == 201 and batch["entry_count"] == 3, f"count {batch.get('entry_count')}")
        step("batch entries carry codon DNA", all(e["dna"] and set(e["dna"]) <= set("ACGT") for e in batch["entries"]))
        batch_id = batch["batch_id"]

        status, body = http(f"/wetlab/batches/{batch_id}/manifest?format=csv")
        step("CSV manifest has header plus 3 rows", status == 200 and body.count("\n") == 4 and "TAA" in body, f"lines {body.count(chr(10))}")

        status, body = http("/wetlab/batches")
        step("batch list contains the new batch", status == 200 and any(b["batch_id"] == batch_id for b in json.loads(body)))

        good = {
            "submission_id": ids[0], "kd_nM": 5.0, "kon": 100000.0, "koff": 0.001,
            "tm_c": 70.0, "expression_yield": 80.0, "method": "BLI", "lab": "Sample Lab",
        }
        status, body = http("/wetlab/results", "POST", good)
        step("result ingest without admin key is 401", status == 401, str(status))
        status, body = http("/wetlab/results", "POST", good, {"X-LeftToCure-Admin-Key": ADMIN_KEY})
        data = json.loads(body)
        step("passing BLI result promotes to Wet-Lab Verified", status == 201 and data["status_after"] == "wetlab_verified" and data["receipt"]["signature"], data.get("status_after", ""))
        step("ingested result is labelled sample", data["source"] == "sample")

        status, body = http(f"/submissions/{ids[0]}")
        data = json.loads(body)
        step("submission shows wetlab_verified with Kd 5.0", data["status"] == "wetlab_verified" and data["wetlab"]["kd_nM"] == 5.0)

        status, body = http("/submissions")
        summaries = json.loads(body)
        details = []
        for s in summaries:
            _, d = http(f"/submissions/{s['submission_id']}")
            details.append(json.loads(d))
        rank_file = tmp / "rank.json"
        rank_file.write_text(json.dumps(details), encoding="utf-8")
        rank_js = tmp / "rank.mjs"
        rank_js.write_text(
            "import { rankSubmissions } from '" + str(ROOT / "apps" / "web" / "app" / "lib" / "pure.mjs") + "';\n"
            "import fs from 'node:fs';\n"
            "const rows = JSON.parse(fs.readFileSync('" + str(rank_file) + "', 'utf-8'));\n"
            "console.log(rankSubmissions(rows)[0].submission_id);\n",
            encoding="utf-8",
        )
        proc = subprocess.run(["node", str(rank_js)], capture_output=True, text=True, timeout=30)
        step("leaderboard order puts Verified first", proc.stdout.strip() == ids[0], proc.stdout.strip())

        rate_key = {"X-LeftToCure-Key": "e2e-rate-key"}
        for seq in SEQS[3], SEQS[4], SEQS[5]:
            status, body = http("/submissions", "POST",
                                {"target_id": TARGET, "sequence": seq, "contributor": "e2e-rate"}, rate_key)
            step("rate test passing submit", status == 201 and json.loads(body)["status"] == "stage3_mock_passed")
        status, body = http("/submissions", "POST",
                            {"target_id": TARGET, "sequence": SEQS[6], "contributor": "e2e-rate"}, rate_key)
        step("fourth GPU run is 429 RATE_LIMIT_GPU", status == 429 and json.loads(body)["detail"] == "RATE_LIMIT_GPU", str(status))

        status, body = http("/budgets", headers=rate_key)
        step("budgets show 0 GPU runs left", status == 200 and json.loads(body)["gpu_runs_remaining"] == 0)

        for i, seq in enumerate(failing_sequences(5)):
            status, body = http("/submissions", "POST",
                                {"target_id": TARGET, "sequence": seq, "contributor": "e2e-daily"},
                                {"X-LeftToCure-Key": "e2e-daily-key-" + str(i)})
            step("daily cap test submit stored", status == 201)
        status, body = http("/submissions", "POST",
                            {"target_id": TARGET, "sequence": failing_sequences(6)[5], "contributor": "e2e-daily"},
                            {"X-LeftToCure-Key": "e2e-daily-key-6"})
        step("sixth daily submission is 429 DAILY_CAP_EXCEEDED", status == 429 and json.loads(body)["detail"] == "DAILY_CAP_EXCEEDED", str(status))

        print(f"E2E PHASE 5 PASSED, {STEP} steps")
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
