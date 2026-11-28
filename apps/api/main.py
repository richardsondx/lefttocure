"""LeftToCure control plane, Phases 1 to 3.

FastAPI app with a SQLite fallback store. Postgres schema lives in
infra/postgres/schema.sql for production use. Redis is optional:
if REDIS_URL is set and the redis package is present, the queue
backend is named redis, else the queue is in-process. Either way,
jobs move cpu-fast to gpu-cofold to gpu-md in order, in mock mode.
No real GPU work runs in this build.
Phase 3 adds GET /AGENT.md, the machine readable agent protocol.
Phase 4 adds POST /lint, a pre-submit Stage 1 check that stores nothing.
"""
import json
import os
import sqlite3
import subprocess
import sys
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "packages" / "schemas"))
sys.path.insert(0, str(ROOT / "workers" / "stage1-linter"))

from linter import lint_sequence  # noqa: E402
from target_contract import load_all_contracts  # noqa: E402

app = FastAPI(title="LeftToCure API", version="0.2.0")
CONTRACTS = load_all_contracts(ROOT / "packages" / "targets")
DATA_DIR = ROOT / "apps" / "api" / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = Path(os.environ.get("LEFTOCURE_DB_PATH", DATA_DIR / "lefttocure.db"))

QUEUE_BACKEND = "in-process"
if os.environ.get("REDIS_URL"):
    try:
        import redis  # noqa: F401
        QUEUE_BACKEND = "redis"
    except ImportError:
        QUEUE_BACKEND = "in-process"


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS submissions ("
        "id TEXT PRIMARY KEY, target_id TEXT, sequence TEXT, contributor TEXT, "
        "status TEXT, stage1 TEXT, stage2 TEXT, stage3 TEXT, job_log TEXT)"
    )
    return conn


def run_worker(script, target_id, seq):
    out = DATA_DIR / f"cert-{uuid.uuid4().hex[:8]}.json"
    cmd = [sys.executable, str(script), "--target", target_id, "--seq", seq, "--mode", "mock", "--out", str(out)]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if out.exists():
        return json.loads(out.read_text(encoding="utf-8")), proc.returncode
    return {"passed": False, "failures": [proc.stderr or "worker produced no output"]}, proc.returncode


class SubmissionIn(BaseModel):
    target_id: str
    sequence: str
    contributor: str = Field(default="anonymous")


def public_target(c):
    return {
        "target_id": c["target_id"],
        "name": c["name"],
        "area": c["area"],
        "pdb_id": c["pdb_source"]["pdb_id"],
        "epitope_hotspots": c["epitope_hotspots"],
        "contract_hash": c["_contract_hash"],
        "constraints": c["constraints"],
        "wetlab_goal": c["wetlab_goal"],
    }


@app.get("/health")
def health():
    return {"status": "ok", "queue_backend": QUEUE_BACKEND, "targets": len(CONTRACTS), "mode": "mock"}


@app.get("/AGENT.md", response_class=PlainTextResponse)
def agent_md():
    path = ROOT / "AGENT.md"
    return PlainTextResponse(path.read_text(encoding="utf-8"))


@app.get("/targets")
def list_targets():
    return [public_target(c) for c in CONTRACTS.values()]


@app.get("/targets/{target_id}")
def get_target(target_id: str):
    if target_id not in CONTRACTS:
        raise HTTPException(status_code=404, detail="Unknown target")
    return public_target(CONTRACTS[target_id])


@app.post("/lint")
def lint_only(body: SubmissionIn):
    if body.target_id not in CONTRACTS:
        raise HTTPException(status_code=404, detail="Unknown target")
    seq = body.sequence.strip().upper()
    result = lint_sequence(seq, CONTRACTS[body.target_id])
    return {"target_id": body.target_id, "passed": result.passed, "metrics": result.metrics, "failures": result.failures}


@app.post("/submissions", status_code=201)
def create_submission(body: SubmissionIn):
    if body.target_id not in CONTRACTS:
        raise HTTPException(status_code=404, detail="Unknown target")
    contract = CONTRACTS[body.target_id]
    conn = db()
    rows = conn.execute("SELECT sequence FROM submissions WHERE target_id = ?", (body.target_id,)).fetchall()
    prior = [r[0] for r in rows]
    seq = body.sequence.strip().upper()
    job_log = [{"queue": "cpu-fast", "stage": "stage1", "mode": "mock"}]
    result = lint_sequence(seq, contract, prior_sequences=prior)
    sub_id = "sub_" + uuid.uuid4().hex[:12]
    if not result.passed:
        status = "stage1_failed"
        stage1 = {"passed": False, "metrics": result.metrics, "failures": result.failures}
        stage2 = None
        stage3 = None
    else:
        stage1 = {"passed": True, "metrics": result.metrics, "failures": []}
        job_log.append({"queue": "gpu-cofold", "stage": "stage2", "mode": "mock"})
        stage2, _rc2 = run_worker(ROOT / "workers" / "stage2-structure" / "stage2.py", body.target_id, seq)
        if not stage2.get("passed"):
            status = "stage2_mock_failed"
            stage3 = None
        else:
            job_log.append({"queue": "gpu-md", "stage": "stage3", "mode": "mock"})
            stage3, _rc3 = run_worker(ROOT / "workers" / "stage3-physics" / "stage3.py", body.target_id, seq)
            status = "stage3_mock_passed" if stage3.get("passed") else "stage3_mock_failed"
    conn.execute(
        "INSERT INTO submissions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (sub_id, body.target_id, seq, body.contributor, status,
         json.dumps(stage1), json.dumps(stage2), json.dumps(stage3), json.dumps(job_log)),
    )
    conn.commit()
    conn.close()
    return {"submission_id": sub_id, "target_id": body.target_id, "status": status, "queue_backend": QUEUE_BACKEND, "job_log": job_log, "stage1": stage1, "stage2": stage2, "stage3": stage3}


@app.get("/submissions/{sub_id}")
def get_submission(sub_id: str):
    conn = db()
    row = conn.execute("SELECT * FROM submissions WHERE id = ?", (sub_id,)).fetchone()
    conn.close()
    if row is None:
        raise HTTPException(status_code=404, detail="Unknown submission")
    return {"submission_id": row[0], "target_id": row[1], "sequence": row[2], "contributor": row[3], "status": row[4], "stage1": json.loads(row[5]), "stage2": json.loads(row[6]) if row[6] != "null" else None, "stage3": json.loads(row[7]) if row[7] != "null" else None, "job_log": json.loads(row[8])}


@app.get("/submissions")
def list_submissions():
    conn = db()
    rows = conn.execute("SELECT id, target_id, contributor, status FROM submissions ORDER BY rowid DESC LIMIT 50").fetchall()
    conn.close()
    return [{"submission_id": r[0], "target_id": r[1], "contributor": r[2], "status": r[3]} for r in rows]
