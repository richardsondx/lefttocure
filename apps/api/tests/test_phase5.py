"""Phase 5 tests: wet lab batches, results, rate limits, anti-gaming.

Runs against a temp SQLite database, set before the app is imported.
Each test uses its own API key and contributor, so rate limits and
daily caps never leak between tests.
"""
import importlib.util
import os
import sys
import tempfile
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
DB = Path(tempfile.gettempdir()) / f"ltc-p5-test-{uuid.uuid4().hex[:8]}.db"
os.environ["LEFTOCURE_DB_PATH"] = str(DB)
os.environ["LEFTOCURE_ADMIN_KEY"] = "test-admin-key-5"

sys.path.insert(0, str(ROOT / "apps" / "api"))
from phase5_fixtures import SEQS, failing_sequences, near_duplicate  # noqa: E402
from wetlab import build_manifest, cluster_select, codon_optimize, edit_distance  # noqa: E402

spec = importlib.util.spec_from_file_location("api_main_p5", ROOT / "apps" / "api" / "main.py")
main = importlib.util.module_from_spec(spec)
spec.loader.exec_module(main)

from fastapi.testclient import TestClient  # noqa: E402

client = TestClient(main.app)
ADMIN = {"X-LeftToCure-Admin-Key": "test-admin-key-5"}
TARGET = "BIO-001-EGFR-D3"


def key():
    return {"X-LeftToCure-Key": "key-" + uuid.uuid4().hex[:8]}


def contributor():
    return "tester-" + uuid.uuid4().hex[:8]


def submit(seq, contrib=None, headers=None):
    body = {"target_id": TARGET, "sequence": seq, "contributor": contrib or contributor()}
    return client.post("/submissions", json=body, headers=headers or key())


def submit_passing(seq, contrib=None):
    headers = key()
    resp = submit(seq, contrib=contrib, headers=headers)
    assert resp.status_code == 201, resp.text
    assert resp.json()["status"] == "stage3_mock_passed", resp.text
    return resp.json()["submission_id"]


def test_codon_optimize_is_deterministic_dna():
    dna = codon_optimize("ACDE")
    assert dna == "GCTTGTGATGAA" + "TAA"
    assert set(dna) <= set("ACGT")
    assert len(codon_optimize(SEQS[0])) == 3 * 60 + 3


def test_edit_distance_counts_changes():
    assert edit_distance("AAA", "AAA") == 0
    assert edit_distance("AAA", "AAT") == 1
    assert edit_distance("AAA", "TTT") == 3


def test_cluster_select_keeps_one_per_cluster():
    cands = [
        {"submission_id": "a", "sequence": SEQS[0], "ddg": -18.0, "iptm": 0.9},
        {"submission_id": "b", "sequence": near_duplicate(SEQS[0]), "ddg": -19.0, "iptm": 0.95},
        {"submission_id": "c", "sequence": SEQS[1], "ddg": -15.0, "iptm": 0.85},
    ]
    kept = cluster_select(cands)
    ids = [k["submission_id"] for k in kept]
    assert ids == ["b", "c"]


def test_build_manifest_has_dna_and_csv():
    manifest, csv_text = build_manifest("batch_x", TARGET, [
        {"submission_id": "s1", "sequence": SEQS[0], "ddg": -16.0, "iptm": 0.9},
    ])
    assert manifest["entry_count"] == 1
    assert manifest["entries"][0]["dna"].startswith("AAA")
    assert csv_text.splitlines()[0].startswith("rank,submission_id")
    assert "s1" in csv_text


def test_batch_picks_three_diverse_not_the_near_duplicate():
    contrib = contributor()
    ids = [submit_passing(s, contrib=contrib) for s in SEQS[:3]]
    dup = submit(near_duplicate(SEQS[0]), contrib=contrib)
    assert dup.status_code == 201
    assert dup.json()["status"] == "stage1_failed"
    assert any(f["code"] == "DUPLICATE_TOO_SIMILAR" for f in dup.json()["stage1"]["failures"])
    resp = client.post("/wetlab/batches", json={"target_id": TARGET, "max_size": 10})
    assert resp.status_code == 201, resp.text
    batch = resp.json()
    assert batch["entry_count"] == 3
    assert {e["submission_id"] for e in batch["entries"]} == set(ids)
    assert all(e["dna"] for e in batch["entries"])
    got = client.get(f"/wetlab/batches/{batch['batch_id']}/manifest?format=csv")
    assert got.status_code == 200
    assert got.text.count("\n") == 4
    listed = client.get("/wetlab/batches")
    assert any(b["batch_id"] == batch["batch_id"] for b in listed.json())


def test_batch_rejects_unknown_target_and_empty_target():
    resp = client.post("/wetlab/batches", json={"target_id": "BIO-999"})
    assert resp.status_code == 404
    resp = client.post("/wetlab/batches", json={"target_id": "BIO-003-PCSK9"})
    assert resp.status_code == 422


def test_results_ingest_promotes_passing_and_fails_weak():
    good_id = submit_passing(SEQS[3])
    bad = {"submission_id": good_id, "kd_nM": 5.0, "kon": 1e5, "koff": 1e-3, "tm_c": 70.0, "expression_yield": 80.0, "method": "BLI", "lab": "Sample Lab"}
    resp = client.post("/wetlab/results", json=bad)
    assert resp.status_code == 401
    resp = client.post("/wetlab/results", json=bad, headers=ADMIN)
    assert resp.status_code == 201, resp.text
    assert resp.json()["status_after"] == "wetlab_verified"
    assert resp.json()["receipt"]["signature"]
    assert resp.json()["source"] == "sample"
    got = client.get(f"/submissions/{good_id}")
    assert got.json()["status"] == "wetlab_verified"
    assert got.json()["wetlab"]["kd_nM"] == 5.0
    weak_id = submit_passing(SEQS[4])
    weak = dict(bad, submission_id=weak_id, kd_nM=500.0, tm_c=50.0)
    resp = client.post("/wetlab/results", json=weak, headers=ADMIN)
    assert resp.status_code == 201
    assert resp.json()["status_after"] == "wetlab_failed"
    got = client.get(f"/submissions/{weak_id}")
    assert got.json()["status"] == "wetlab_failed"


def test_results_reject_bad_numbers_and_wrong_stage():
    good_id = submit_passing(SEQS[5])
    bad = {"submission_id": good_id, "kd_nM": -1.0, "kon": 1e5, "koff": 1e-3, "tm_c": 70.0, "expression_yield": 80.0, "method": "BLI", "lab": "Sample Lab"}
    resp = client.post("/wetlab/results", json=bad, headers=ADMIN)
    assert resp.status_code == 422
    failed = submit(failing_sequences(1)[0])
    assert failed.json()["status"] == "stage1_failed"
    bad2 = dict(bad, submission_id=failed.json()["submission_id"], kd_nM=5.0)
    resp = client.post("/wetlab/results", json=bad2, headers=ADMIN)
    assert resp.status_code == 422
    resp = client.post("/wetlab/results", json=dict(bad, submission_id="sub_missing", kd_nM=5.0), headers=ADMIN)
    assert resp.status_code == 404


def test_gpu_rate_limit_trips_on_fourth_passing_run():
    headers = key()
    contrib = contributor()
    for seq in SEQS[6], SEQS[7], SEQS[8]:
        resp = submit(seq, contrib=contrib, headers=headers)
        assert resp.status_code == 201, resp.text
    resp = submit(SEQS[9], contrib=contrib, headers=headers)
    assert resp.status_code == 429
    assert resp.json()["detail"] == "RATE_LIMIT_GPU"
    assert resp.headers.get("Retry-After")


def test_submission_rate_limit_trips_after_ten():
    headers = key()
    for i, seq in enumerate(failing_sequences(10)):
        resp = submit(seq, contrib=f"rate-sub-{i}", headers=headers)
        assert resp.status_code == 201, resp.text
    resp = submit(failing_sequences(11)[10], contrib="rate-sub-10", headers=headers)
    assert resp.status_code == 429
    assert resp.json()["detail"] == "RATE_LIMIT_SUBMISSIONS"
    assert resp.headers.get("Retry-After")


def test_daily_cap_trips_on_sixth_submission():
    contrib = contributor()
    for seq in failing_sequences(5):
        resp = submit(seq, contrib=contrib, headers=key())
        assert resp.status_code == 201, resp.text
    resp = submit(failing_sequences(6)[5], contrib=contrib, headers=key())
    assert resp.status_code == 429
    assert resp.json()["detail"] == "DAILY_CAP_EXCEEDED"


def test_near_duplicate_resubmit_is_rejected():
    contrib = contributor()
    first = "C" + SEQS[0][1:]
    resp = submit(first, contrib=contrib)
    assert resp.json()["status"] == "stage1_failed"
    fixed = "S" + SEQS[0][1:]
    fixed = fixed[:10] + ("A" if fixed[10] != "A" else "G") + fixed[11:]
    resp = submit(fixed, contrib=contrib)
    assert resp.status_code == 201
    assert resp.json()["status"] == "stage1_failed"
    assert any(f["code"] == "NEAR_DUPLICATE_RESUBMIT" for f in resp.json()["stage1"]["failures"])


def test_budgets_show_remaining_quota():
    headers = key()
    resp = client.get("/budgets", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["submissions_remaining"] == 10
    assert resp.json()["gpu_runs_remaining"] == 3
    resp = client.get("/budgets?contributor=nobody", headers=headers)
    assert resp.json()["daily_remaining"] == 5


def test_rejected_log_needs_admin_key():
    resp = client.get("/wetlab/rejected-log")
    assert resp.status_code == 401
    resp = client.get("/wetlab/rejected-log", headers=ADMIN)
    assert resp.status_code == 200
    assert any(e["code"] == "DAILY_CAP_EXCEEDED" for e in resp.json())
