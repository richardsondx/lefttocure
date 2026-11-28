# HANDOVER.md, LeftToCure Phases 1 to 3

Status: Phases 1 to 3 built locally. No push. No deploy. No Phase 4 or 5 work.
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
- AGENT.md, full agent protocol, Phase 3 done, also served at GET /AGENT.md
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

## Phase 3, agent protocol

Status: Built locally. No push. No deploy. No Phase 4 or 5 work.

Bottleneck: An agent cannot iterate if it cannot see the exact failing rule and residue, so every failure names the rule, the residue, and the fix.
Novelty tier: Tier 1, a working local agent loop with deterministic mocks, not a new protocol standard.
What it unblocks: Phase 4 web work can reuse the same API and failure format.

What was built:

- AGENT.md, full agent protocol at the repo root, also served at GET /AGENT.md
- apps/cli/lefttocure.py, CLI with targets list, targets pull, lint, submit, inspect, --json, --help on every command
- apps/cli/pyproject.toml, console script lefttocure, installed into .venv
- apps/cli/mcp_server.py, stdio JSON-RPC MCP server, standard library only, 5 tools
- workers/stage1-linter/linter.py, every failure now carries a fix suggestion
- apps/api/main.py, GET /AGENT.md plus LEFTOCURE_DB_PATH env for isolated test runs
- apps/cli/tests/test_cli_mcp.py, 14 tests for the CLI and MCP server
- tests/e2e_agent_loop.py, 18 step end to end loop against a real local API

## Phase 3 commands run and results

- CLI help: lefttocure --help and --help for targets list, targets pull, lint, submit, inspect, all exit 0.
- CLI lint pass: lefttocure lint --target BIO-001-EGFR-D3 --seq PASS_SEQ, exit 0, Stage 1 PASS, length 60, GRAVY -0.865, charge -3.0.
- CLI lint fail: a Cys plus poly-A sequence, exit 1, failures GRAVY_OUT_OF_RANGE, AGGREGATION_RISK_HIGH, LOW_COMPLEXITY, FORBIDDEN_MOTIF at residue 1, each with a fix.
- Console script: .venv/bin/pip install -e apps/cli needed setuptools first. First install failed with ModuleNotFoundError: No module named setuptools. Fix: pip install setuptools, then install -e again. After that .venv/bin/lefttocure targets list lists 3 targets, exit 0, from local files with no server.
- Pytest: .venv/bin/python -m pytest workers/stage1-linter/tests apps/cli/tests -q, 24 passed in 1.05s, exit 0. That is 10 old Stage 1 tests plus 14 new CLI and MCP tests.
- E2E loop: .venv/bin/python tests/e2e_agent_loop.py, 18 steps, all PASS, exit 0. API health on port 8003, GET /AGENT.md, CLI targets list and pull, lint pass and lint fail with CHARGE_TOO_HIGH and residues, submit with --wait reached stage3_mock_passed with stage 2 and 3 mock True, inspect returned the same submission, duplicate submit failed with DUPLICATE_TOO_SIMILAR, MCP initialize, tools list with 5 tools, MCP lint_sequence passed.
- MCP list: python3 apps/cli/mcp_server.py --list-tools prints the 5 tools.
- Em dash check: grep for the em dash across the repo, excluding .git, .venv, and __pycache__, found none.

## Phase 3 deviations

- The first MCP reader waited for end of input before it answered, which breaks a live stdio session. Fix: read one Content-Length framed message at a time. Re-test passed in the e2e loop.
- The e2e run_cli helper first had a muddled condition for picking the installed script. Fix: check .venv/bin/lefttocure first, then PATH, then the Python file. Re-test passed.
- The API DB path is now set from LEFTOCURE_DB_PATH, so the e2e loop uses a temp database and never touches the shared local database.
- The uvicorn smoke test still needs a running server first. The e2e script starts its own server and waits for /health, so this is covered there.

## Follow-ups for Phases 4 to 5

## Independent check, Nov 28, 02:24 EST

- Moon re-ran pytest in the repo venv: 10 passed in 0.92s, exit 0.
- Contract hashes checked from packages/targets: all 3 OK.
- No em dash found in the repo.
- Good Stage 2 cert verified valid, exit 0, mock True.
- API checked with TestClient: health ok, 3 targets listed, bad sequence failed Stage 1 with FORBIDDEN_MOTIF at residues 24 and 98.
- A repeat of the passing sequence failed Stage 1 with DUPLICATE_TOO_SIMILAR at 100.0% identity. This is correct, not a bug. The first submit of that sequence passed to Stage 3 mock.
- GPU mode refused with exit 3, no fake GPU result.
- One gap: the uvicorn smoke test needs a running server first. TestClient covers the same API paths without a server.

- Phase 3 is done. See the Phase 3 section above.
- Phase 4: Next.js web platform, Mol* viewer, live leaderboard.
- Phase 5: wet lab batch export, BLI and SPR ingestion, rate limits, anti-gaming hardening.
- Before any real claim: fetch the three PDB files, record their SHA-256 values in the contracts, and confirm the BIO-002 and BIO-003 hotspots against the structures.
- Before production GPU work: pin Boltz-1, Chai-1, Rosetta, and OpenMM container digests and replace the mock workers.
