"""LeftToCure control plane, Phases 1 to 5.

FastAPI app with a SQLite fallback store. Postgres schema lives in
infra/postgres/schema.sql for production use. Redis is optional:
if REDIS_URL is set and the redis package is present, the queue
backend is named redis, else the queue is in-process. Either way,
jobs move cpu-fast to gpu-cofold to gpu-md in order, in mock mode.
No real GPU work runs in this build.
Phase 3 adds GET /AGENT.md, the machine readable agent protocol.
Phase 4 adds POST /lint, a pre-submit Stage 1 check that stores nothing.
Phase 5 adds the wet lab batch manager, BLI and SPR result ingestion,
rate limits, budgets, and anti-gaming rules. All wet lab results in
this build are sample data. No real lab order was placed.
"""
import hashlib
import hmac
import json
import os
import sqlite3
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "packages" / "schemas"))
sys.path.insert(0, str(ROOT / "workers" / "stage1-linter"))
sys.path.insert(0, str(ROOT / "apps" / "api"))

from linter import lint_sequence  # noqa: E402
from target_contract import load_all_contracts  # noqa: E402
from wetlab import build_manifest, cluster_select, edit_distance, meets_wetlab_goal  # noqa: E402

app = FastAPI(title="LeftToCure API", version="0.3.0")
CONTRACTS = load_all_contracts(ROOT / "packages" / "targets")
DATA_DIR = ROOT / "apps" / "api" / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = Path(os.environ.get("LEFTOCURE_DB_PATH", DATA_DIR / "lefttocure.db"))

# Local test default only. Set LEFTOCURE_ADMIN_KEY in production.
ADMIN_KEY = os.environ.get("LEFTOCURE_ADMIN_KEY", "test-admin-key")

SUBMISSION_LIMIT_PER_HOUR = 10
GPU_RUN_LIMIT_PER_HOUR = 3
DAILY_CAP_PER_CONTRIBUTOR = 5
NEAR_DUPLICATE_MAX_EDITS = 3
WINDOW_SECONDS = 3600
DAY_SECONDS = 86400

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
    conn.execute(
        "CREATE TABLE IF NOT EXISTS wetlab_batches ("
        "id TEXT PRIMARY KEY, target_id TEXT, created_at TEXT, status TEXT, "
        "manifest_json TEXT, manifest_csv TEXT)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS wetlab_batch_entries ("
        "batch_id TEXT, submission_id TEXT, rank INTEGER, dna TEXT, "
        "PRIMARY KEY (batch_id, submission_id))"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS wetlab_results ("
        "id TEXT PRIMARY KEY, submission_id TEXT, kd_nM REAL, kon REAL, "
        "koff REAL, tm_c REAL, expression_yield REAL, method TEXT, lab TEXT, "
        "received_at TEXT, source TEXT)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS rate_events ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, api_key TEXT, kind TEXT, "
        "contributor TEXT, ts REAL)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS rejected_attempts ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, contributor TEXT, "
        "target_id TEXT, code TEXT, reason TEXT)"
    )
    return conn


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def count_events(conn, api_key, kind, window):
    since = time.time() - window
    row = conn.execute(
        "SELECT COUNT(*) FROM rate_events WHERE api_key = ? AND kind = ? AND ts >= ?",
        (api_key, kind, since),
    ).fetchone()
    return row[0]


def retry_after(conn, api_key, kind, window):
    since = time.time() - window
    row = conn.execute(
        "SELECT MIN(ts) FROM rate_events WHERE api_key = ? AND kind = ? AND ts >= ?",
        (api_key, kind, since),
    ).fetchone()
    if row is None or row[0] is None:
        return window
    return max(1, int(window - (time.time() - row[0])) + 1)


def record_event(conn, api_key, kind, contributor):
    conn.execute(
        "INSERT INTO rate_events (api_key, kind, contributor, ts) VALUES (?, ?, ?, ?)",
        (api_key, kind, contributor, time.time()),
    )


def log_rejection(conn, contributor, target_id, code, reason):
    conn.execute(
        "INSERT INTO rejected_attempts (ts, contributor, target_id, code, reason) VALUES (?, ?, ?, ?, ?)",
        (time.time(), contributor, target_id, code, reason),
    )
    conn.commit()


def latest_wetlab_result(conn, sub_id):
    row = conn.execute(
        "SELECT id, kd_nM, kon, koff, tm_c, expression_yield, method, lab, received_at, source "
        "FROM wetlab_results WHERE submission_id = ? ORDER BY rowid DESC LIMIT 1",
        (sub_id,),
    ).fetchone()
    if row is None:
        return None
    return {
        "result_id": row[0], "kd_nM": row[1], "kon": row[2], "koff": row[3],
        "tm_c": row[4], "expression_yield": row[5], "method": row[6],
        "lab": row[7], "received_at": row[8], "source": row[9],
    }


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


class BatchIn(BaseModel):
    target_id: str
    max_size: int = Field(default=10, ge=1, le=50)


class WetlabResultIn(BaseModel):
    submission_id: str
    kd_nM: float = Field(gt=0)
    kon: float = Field(gt=0)
    koff: float = Field(gt=0)
    tm_c: float = Field(ge=0, le=120)
    expression_yield: float = Field(ge=0, le=100)
    method: Literal["BLI", "SPR"]
    lab: str = Field(min_length=1)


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


def public_submission(row, conn):
    return {
        "submission_id": row[0], "target_id": row[1], "sequence": row[2],
        "contributor": row[3], "status": row[4],
        "stage1": json.loads(row[5]),
        "stage2": json.loads(row[6]) if row[6] != "null" else None,
        "stage3": json.loads(row[7]) if row[7] != "null" else None,
        "job_log": json.loads(row[8]),
        "wetlab": latest_wetlab_result(conn, row[0]),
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


@app.get("/budgets")
def budgets(request: Request, key: str = "", contributor: str = ""):
    api_key = request.headers.get("X-LeftToCure-Key") or key or "anonymous"
    conn = db()
    sub_used = count_events(conn, api_key, "submission", WINDOW_SECONDS)
    gpu_used = count_events(conn, api_key, "gpu_run", WINDOW_SECONDS)
    daily_used = None
    if contributor:
        since = time.time() - DAY_SECONDS
        row = conn.execute(
            "SELECT COUNT(*) FROM rate_events WHERE kind = 'submission' AND contributor = ? AND ts >= ?",
            (contributor, since),
        ).fetchone()
        daily_used = row[0]
    conn.close()
    return {
        "api_key": api_key,
        "window_seconds": WINDOW_SECONDS,
        "submissions_per_hour": SUBMISSION_LIMIT_PER_HOUR,
        "submissions_remaining": max(0, SUBMISSION_LIMIT_PER_HOUR - sub_used),
        "gpu_runs_per_hour": GPU_RUN_LIMIT_PER_HOUR,
        "gpu_runs_remaining": max(0, GPU_RUN_LIMIT_PER_HOUR - gpu_used),
        "daily_cap_per_contributor": DAILY_CAP_PER_CONTRIBUTOR,
        "daily_remaining": None if daily_used is None else max(0, DAILY_CAP_PER_CONTRIBUTOR - daily_used),
    }


@app.post("/submissions", status_code=201)
def create_submission(body: SubmissionIn, request: Request):
    if body.target_id not in CONTRACTS:
        raise HTTPException(status_code=404, detail="Unknown target")
    contract = CONTRACTS[body.target_id]
    api_key = request.headers.get("X-LeftToCure-Key", "anonymous")
    contributor = body.contributor
    seq = body.sequence.strip().upper()
    conn = db()
    if count_events(conn, api_key, "submission", WINDOW_SECONDS) >= SUBMISSION_LIMIT_PER_HOUR:
        wait = retry_after(conn, api_key, "submission", WINDOW_SECONDS)
        log_rejection(conn, contributor, body.target_id, "RATE_LIMIT_SUBMISSIONS", "Submission cap reached for this key.")
        conn.close()
        raise HTTPException(status_code=429, detail="RATE_LIMIT_SUBMISSIONS", headers={"Retry-After": str(wait)})
    since_day = time.time() - DAY_SECONDS
    row = conn.execute(
        "SELECT COUNT(*) FROM rate_events WHERE kind = 'submission' AND contributor = ? AND ts >= ?",
        (contributor, since_day),
    ).fetchone()
    if row[0] >= DAILY_CAP_PER_CONTRIBUTOR:
        log_rejection(conn, contributor, body.target_id, "DAILY_CAP_EXCEEDED", "Daily cap reached for this contributor.")
        conn.close()
        raise HTTPException(status_code=429, detail="DAILY_CAP_EXCEEDED")
    rows = conn.execute("SELECT sequence FROM submissions WHERE target_id = ?", (body.target_id,)).fetchall()
    prior = [r[0] for r in rows]
    failed_rows = conn.execute(
        "SELECT sequence FROM submissions WHERE target_id = ? AND contributor = ? AND status = 'stage1_failed'",
        (body.target_id, contributor),
    ).fetchall()
    job_log = [{"queue": "cpu-fast", "stage": "stage1", "mode": "mock"}]
    result = lint_sequence(seq, contract, prior_sequences=prior)
    near_dup = None
    for (old_seq,) in failed_rows:
        dist = edit_distance(seq, old_seq)
        if dist <= NEAR_DUPLICATE_MAX_EDITS:
            near_dup = dist
            break
    if near_dup is not None:
        result.fail(
            "NEAR_DUPLICATE_RESUBMIT",
            f"Sequence is only {near_dup} edits from a failed sequence by the same contributor. Change more than {NEAR_DUPLICATE_MAX_EDITS} residues.",
            [],
            {"edits": near_dup},
        )
        result.passed = False
    sub_id = "sub_" + uuid.uuid4().hex[:12]
    if not result.passed:
        status = "stage1_failed"
        stage1 = {"passed": False, "metrics": result.metrics, "failures": result.failures}
        stage2 = None
        stage3 = None
        for f in result.failures:
            log_rejection(conn, contributor, body.target_id, f["code"], f["message"])
    else:
        if count_events(conn, api_key, "gpu_run", WINDOW_SECONDS) >= GPU_RUN_LIMIT_PER_HOUR:
            wait = retry_after(conn, api_key, "gpu_run", WINDOW_SECONDS)
            log_rejection(conn, contributor, body.target_id, "RATE_LIMIT_GPU", "GPU run cap reached for this key.")
            conn.close()
            raise HTTPException(status_code=429, detail="RATE_LIMIT_GPU", headers={"Retry-After": str(wait)})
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
        record_event(conn, api_key, "gpu_run", contributor)
    conn.execute(
        "INSERT INTO submissions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (sub_id, body.target_id, seq, contributor, status,
         json.dumps(stage1), json.dumps(stage2), json.dumps(stage3), json.dumps(job_log)),
    )
    record_event(conn, api_key, "submission", contributor)
    conn.commit()
    conn.close()
    return {"submission_id": sub_id, "target_id": body.target_id, "status": status, "queue_backend": QUEUE_BACKEND, "job_log": job_log, "stage1": stage1, "stage2": stage2, "stage3": stage3}


@app.get("/submissions/{sub_id}")
def get_submission(sub_id: str):
    conn = db()
    row = conn.execute("SELECT * FROM submissions WHERE id = ?", (sub_id,)).fetchone()
    if row is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Unknown submission")
    out = public_submission(row, conn)
    conn.close()
    return out


@app.get("/submissions")
def list_submissions():
    conn = db()
    rows = conn.execute("SELECT id, target_id, contributor, status FROM submissions ORDER BY rowid DESC LIMIT 50").fetchall()
    conn.close()
    return [{"submission_id": r[0], "target_id": r[1], "contributor": r[2], "status": r[3]} for r in rows]


def require_admin(request: Request, conn):
    key = request.headers.get("X-LeftToCure-Admin-Key", "")
    if key != ADMIN_KEY:
        log_rejection(conn, "admin", "", "BAD_ADMIN_KEY", "Admin key was missing or wrong.")
        raise HTTPException(status_code=401, detail="BAD_ADMIN_KEY")


@app.post("/wetlab/batches", status_code=201)
def create_batch(body: BatchIn):
    if body.target_id not in CONTRACTS:
        raise HTTPException(status_code=404, detail="Unknown target")
    conn = db()
    batched = {r[0] for r in conn.execute("SELECT submission_id FROM wetlab_batch_entries").fetchall()}
    rows = conn.execute(
        "SELECT id, sequence, stage2, stage3 FROM submissions WHERE target_id = ? AND status = 'stage3_mock_passed'",
        (body.target_id,),
    ).fetchall()
    candidates = []
    for sub_id, seq, stage2_json, stage3_json in rows:
        if sub_id in batched:
            continue
        stage2 = json.loads(stage2_json) if stage2_json != "null" else {}
        stage3 = json.loads(stage3_json) if stage3_json != "null" else {}
        candidates.append({
            "submission_id": sub_id,
            "sequence": seq,
            "ddg": (stage3.get("metrics") or {}).get("rosetta_ddg_kcal_per_mol", 0.0),
            "iptm": (stage2.get("metrics") or {}).get("iptm", 0.0),
        })
    kept = cluster_select(candidates)[: body.max_size]
    if not kept:
        conn.close()
        raise HTTPException(status_code=422, detail="No eligible stage3_mock_passed submissions for this target.")
    batch_id = "batch_" + uuid.uuid4().hex[:12]
    manifest, csv_text = build_manifest(batch_id, body.target_id, kept)
    conn.execute(
        "INSERT INTO wetlab_batches VALUES (?, ?, ?, ?, ?, ?)",
        (batch_id, body.target_id, now_iso(), "ready", json.dumps(manifest), csv_text),
    )
    for entry in manifest["entries"]:
        conn.execute(
            "INSERT INTO wetlab_batch_entries VALUES (?, ?, ?, ?)",
            (batch_id, entry["submission_id"], entry["rank"], entry["dna"]),
        )
    conn.commit()
    conn.close()
    return manifest


@app.get("/wetlab/batches")
def list_batches():
    conn = db()
    rows = conn.execute("SELECT id, target_id, created_at, status, manifest_json FROM wetlab_batches ORDER BY rowid DESC LIMIT 50").fetchall()
    conn.close()
    out = []
    for batch_id, target_id, created_at, status, manifest_json in rows:
        manifest = json.loads(manifest_json)
        out.append({"batch_id": batch_id, "target_id": target_id, "created_at": created_at, "status": status, "entry_count": manifest["entry_count"], "source": "sample"})
    return out


@app.get("/wetlab/batches/{batch_id}")
def get_batch(batch_id: str):
    conn = db()
    row = conn.execute("SELECT manifest_json FROM wetlab_batches WHERE id = ?", (batch_id,)).fetchone()
    conn.close()
    if row is None:
        raise HTTPException(status_code=404, detail="Unknown batch")
    return json.loads(row[0])


@app.get("/wetlab/batches/{batch_id}/manifest")
def get_batch_manifest(batch_id: str, format: str = "json"):
    conn = db()
    row = conn.execute("SELECT manifest_json, manifest_csv FROM wetlab_batches WHERE id = ?", (batch_id,)).fetchone()
    conn.close()
    if row is None:
        raise HTTPException(status_code=404, detail="Unknown batch")
    if format == "csv":
        return PlainTextResponse(row[1], media_type="text/csv", headers={"Content-Disposition": f"attachment; filename={batch_id}.csv"})
    return json.loads(row[0])


@app.post("/wetlab/results", status_code=201)
def ingest_result(body: WetlabResultIn, request: Request):
    conn = db()
    require_admin(request, conn)
    row = conn.execute("SELECT status FROM submissions WHERE id = ?", (body.submission_id,)).fetchone()
    if row is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Unknown submission")
    if row[0] != "stage3_mock_passed":
        conn.close()
        raise HTTPException(status_code=422, detail="Only a stage3_mock_passed submission can receive a wet lab result.")
    received_at = now_iso()
    result_id = "wl_" + uuid.uuid4().hex[:12]
    conn.execute(
        "INSERT INTO wetlab_results VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (result_id, body.submission_id, body.kd_nM, body.kon, body.koff, body.tm_c,
         body.expression_yield, body.method, body.lab, received_at, "sample"),
    )
    status_after = "wetlab_verified" if meets_wetlab_goal(body.kd_nM, body.tm_c) else "wetlab_failed"
    conn.execute("UPDATE submissions SET status = ? WHERE id = ?", (status_after, body.submission_id))
    conn.commit()
    canonical = json.dumps({
        "submission_id": body.submission_id, "kd_nM": body.kd_nM, "tm_c": body.tm_c,
        "method": body.method, "lab": body.lab, "received_at": received_at,
    }, sort_keys=True)
    signature = hmac.new(ADMIN_KEY.encode(), canonical.encode(), hashlib.sha256).hexdigest()
    conn.close()
    return {
        "result_id": result_id,
        "submission_id": body.submission_id,
        "kd_nM": body.kd_nM, "kon": body.kon, "koff": body.koff, "tm_c": body.tm_c,
        "expression_yield": body.expression_yield, "method": body.method, "lab": body.lab,
        "received_at": received_at, "source": "sample",
        "status_after": status_after,
        "receipt": {"receipt_id": "rcpt_" + uuid.uuid4().hex[:12], "signature": signature, "source": "sample"},
    }


@app.get("/wetlab/results")
def list_results():
    conn = db()
    rows = conn.execute(
        "SELECT id, submission_id, kd_nM, kon, koff, tm_c, expression_yield, method, lab, received_at, source "
        "FROM wetlab_results ORDER BY rowid DESC LIMIT 50"
    ).fetchall()
    conn.close()
    return [{
        "result_id": r[0], "submission_id": r[1], "kd_nM": r[2], "kon": r[3], "koff": r[4],
        "tm_c": r[5], "expression_yield": r[6], "method": r[7], "lab": r[8],
        "received_at": r[9], "source": r[10],
    } for r in rows]


@app.get("/wetlab/rejected-log")
def rejected_log(request: Request):
    conn = db()
    require_admin(request, conn)
    rows = conn.execute(
        "SELECT ts, contributor, target_id, code, reason FROM rejected_attempts ORDER BY rowid DESC LIMIT 50"
    ).fetchall()
    conn.close()
    return [{"ts": r[0], "contributor": r[1], "target_id": r[2], "code": r[3], "reason": r[4]} for r in rows]
