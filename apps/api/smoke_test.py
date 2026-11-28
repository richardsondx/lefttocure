"""API smoke test. Run against a local server, no network beyond localhost.

Usage: start the server first, then run:
  python apps/api/smoke_test.py --base http://127.0.0.1:8000
Exits 0 only when every check passes.
"""
import argparse
import json
import urllib.request

PASS_SEQ = "AEKQSTDQGSAEKLQSTVIGAEKQSTDQGSAEKLQSTVIGAEKQSTDQGSAEKLQSTVIG"


def call(base, method, path, body=None):
    req = urllib.request.Request(base + path, method=method)
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, data=data, timeout=30) as resp:
        return resp.status, json.loads(resp.read().decode())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--base", default="http://127.0.0.1:8000")
    args = p.parse_args()
    status, health = call(args.base, "GET", "/health")
    assert status == 200 and health["status"] == "ok", health
    print("health ok, queue:", health["queue_backend"])
    status, targets = call(args.base, "GET", "/targets")
    assert status == 200 and len(targets) == 3, targets
    assert [t["target_id"] for t in targets] == ["BIO-001-EGFR-D3", "BIO-002-SARSCOV2-S2", "BIO-003-PCSK9"]
    print("targets ok, 3 listed")
    status, sub = call(args.base, "POST", "/submissions", {"target_id": "BIO-001-EGFR-D3", "sequence": PASS_SEQ, "contributor": "smoke-test"})
    assert status == 201, sub
    assert sub["status"] == "stage3_mock_passed", sub
    assert [j["queue"] for j in sub["job_log"]] == ["cpu-fast", "gpu-cofold", "gpu-md"], sub["job_log"]
    assert sub["stage2"]["mock"] is True and sub["stage3"]["mock"] is True
    print("submission ok, status:", sub["status"], "id:", sub["submission_id"])
    status, got = call(args.base, "GET", f"/submissions/{sub['submission_id']}")
    assert status == 200 and got["status"] == "stage3_mock_passed", got
    print("get submission ok")
    status, bad = call(args.base, "POST", "/submissions", {"target_id": "BIO-001-EGFR-D3", "sequence": "KKKKRRRR" * 8, "contributor": "smoke-test"})
    assert status == 201 and bad["status"] == "stage1_failed", bad
    codes = [f["code"] for f in bad["stage1"]["failures"]]
    assert "CHARGE_TOO_HIGH" in codes, codes
    print("bad submission ok, failures:", codes)
    print("SMOKE TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
