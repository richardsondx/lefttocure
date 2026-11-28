# HANDOVER.md, LeftToCure Phases 1 and 2

Status: Phases 1 and 2 built locally. No push. No deploy. No Phase 3 to 5 work.
Brand: Tagline "Design proteins. Prove they work." See docs/BRAND.md.
Bottleneck: Trust in a binder claim blocks the whole goal, so the linter and mock workers must reject bad inputs with exact reasons before any GPU claim.
Novelty tier: Tier 1, a working local proof of the verification pipeline with deterministic mocks, not a new protein or a real GPU result.

## What was built

- apps/api, FastAPI control plane, SQLite fallback, in-process queue with Redis optional
- apps/web-preview/index.html, static brand preview, no backend
- workers/stage1-linter, deterministic Python linter plus 10 pytest cases
- workers/stage2-structure, mock co-fold worker, --mode mock default, --mode gpu refuses with no CUDA
- workers/stage3-physics, mock physics worker, same mode rules
- packages/schemas, contract loading and SHA-256 certificate helpers plus verify script
- packages/targets, 3 YAML contracts, each with a .sha256 hash file
- infra/postgres/schema.sql and docker-compose.yml, Postgres, Redis, MinIO
- docs/BRAND.md, brand system
- AGENT.md, stub only, Phase 3 builds the full protocol
- handover/stage1-package.md, First Principles ladder, 8 claims

## Contracts

- BIO-001-EGFR-D3, PDB 1IVO, hotspots from the brief
- BIO-002-SARSCOV2-S2, PDB 7R8L, hotspots provisional
- BIO-003-PCSK9, PDB 2P4E, hotspots provisional
- PDB files were not fetched in this build. pdb_file_sha256 is null in each contract.
- Contract hashes are in packages/targets/*.yaml.sha256

## Commands run and results

Commands and results are listed below. Fill each result from the actual run output.

### Stage 1 linter, system Python

Command: python3 -c "import sys; sys.path.insert(0, 'workers/stage1-linter'); from linter import lint_sequence; ..."
Result: Passing sequence, length 60, passed True, GRAVY -0.865, net charge -3.0, aggregation risk 3.6, Shannon 3.346.

### Stage 2 mock

Command: python3 workers/stage2-structure/stage2.py --target BIO-001-EGFR-D3 --seq "<60 aa passing sequence>" --mode mock --out /tmp/cert-stage2.json
Result: exit 0, passed True, pLDDT 90.94, ipTM 0.904, pAE 4.64, scRMSD 1.34, mock True.

### Stage 3 mock

Command: python3 workers/stage3-physics/stage3.py --target BIO-001-EGFR-D3 --seq "<60 aa passing sequence>" --mode mock --out /tmp/cert-stage3.json
Result: exit 0, passed True, ddG -16.53, dSASA 1403, H-bonds 7, BUNS 1, MD RMSD 1.63, mock True.

### Certificate verify

Command: python3 packages/schemas/verify_certificate.py /tmp/cert-stage3.json
Result: valid True, reason ok, exit 0.
Tamper test: changed ddG to -99.0 in a copy, verify returned valid False, reason signature mismatch, exit 1.

### GPU refusal

Command: python3 workers/stage2-structure/stage2.py --target BIO-001-EGFR-D3 --seq "<60 aa>" --mode gpu --out /tmp/cert-gpu.json
Result: exit 3, refusal recorded, "No CUDA device found, nvidia-smi is absent. No GPU result was produced."

### Force fail

Command: python3 workers/stage2-structure/stage2.py --target BIO-001-EGFR-D3 --seq "<60 aa>" --mode mock --force-fail --out /tmp/cert-fail.json
Result: exit 1, passed False.

### Pytest

Command: .venv/bin/python -m pytest workers/stage1-linter/tests -q
Result: 10 passed in 0.71s, exit 0.
Stdlib fallback: python3 workers/stage1-linter/run_tests.py, 10 passed, 0 failed, 10 total.

### API smoke test

Command: .venv/bin/uvicorn apps.api.main:app --port 8001 --host 127.0.0.1, then python3 apps/api/smoke_test.py --base http://127.0.0.1:8001
Result: SMOKE TEST PASSED, exit 0. Health ok, queue in-process. Targets ok, 3 listed in order BIO-001-EGFR-D3, BIO-002-SARSCOV2-S2, BIO-003-PCSK9. Submission ok, status stage3_mock_passed, id sub_fd1de9e42ec0, job log cpu-fast, gpu-cofold, gpu-md, Stage 2 and Stage 3 mock True. Get submission ok. Bad submission ok, status stage1_failed, failures GRAVY_OUT_OF_RANGE, CHARGE_TOO_HIGH, LOW_COMPLEXITY.
Note: plain curl to localhost goes through the egress proxy and fails here. Use curl --noproxy '*' or Python urllib, which worked.

### Preview

Command: parsed apps/web-preview/index.html with Python html.parser
Result: 1 html, 4 sections, 3 target cards, 1 leaderboard table with 4 rows, hero present. No backend needed.

## Deviations

- Certificate signing bug found and fixed in the same run: the signature was first computed before passed and failures were added, so verify failed on a good cert. Fix: build_certificate now takes extra fields and signs after they are added. Re-test passed.
- BIO-002 and BIO-003 hotspot lists are provisional. They need a PDB fetch and check before any real use.
- PyPI install was slow in this sandbox. The first pip run sat for 8 minutes with no output. A retry with --timeout 120 --retries 10 finished. Installed versions are fastapi 0.165.0, uvicorn 0.54.0, pydantic 2.14.4, PyYAML 6.0.4, pytest 9.2.0, httpx 0.29.0. requirements.txt now pins those versions.
- The first nohup uvicorn start on port 8000 did not listen, log empty, cause not found. A tracked background uvicorn on port 8001 started clean and passed the smoke test. Localhost curl needs --noproxy '*' in this sandbox.

## Follow-ups for Phases 3 to 5

- Phase 3: full AGENT.md, lefttocure CLI, MCP server, end to end agent loop.
- Phase 4: Next.js web platform, Mol* viewer, live leaderboard.
- Phase 5: wet lab batch export, BLI and SPR ingestion, rate limits, anti-gaming hardening.
- Before any real claim: fetch the three PDB files, record their SHA-256 values in the contracts, and confirm the BIO-002 and BIO-003 hotspots against the structures.
- Before production GPU work: pin Boltz-1, Chai-1, Rosetta, and OpenMM container digests and replace the mock workers.
