# HANDOVER.md, LeftToCure Phases 1 to 5

Status: Phases 1 to 5 built and pushed to GitHub at richardsondx/lefttocure. No deploy. Project done locally, live on GitHub.

## Push to GitHub, Nov 28, 04:53 EST

- Repo created public at richardsondx/lefttocure, main branch.
- Topics step failed with 403, token lacks topics scope. Repo has no topics yet.
- Push used gh_replay.py, 9 commits, each tree_match True, new head 50f73a4.
- First apply run timed out at 180s after 2 commits, resume state replayed the rest in a second run, 450s total.
- Live check: README reads "Design proteins. Prove they work." and the tree lists the repo files.
- README status line updated to say pushed, committed after the push, see the next commit.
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
- apps/web, Phase 4 Next.js platform, 6 page groups, submit flow, inspector with SVG plots
- apps/api/main.py, Phase 4 adds POST /lint, a pre-submit Stage 1 check that stores nothing
- apps/api/wetlab.py and apps/api/main.py, Phase 5 wet lab batch manager, BLI and SPR ingestion, rate limits, budgets, anti-gaming rules
- apps/web/app/wetlab/page.tsx, Phase 5 wet lab page, batches, manifests, results, Verified badges only with measured Kd and Tm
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

- Phase 4 is done. See the Phase 4 section below.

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
- Phase 5: wet lab batch export, BLI and SPR ingestion, rate limits, anti-gaming hardening.
- Before any real claim: fetch the three PDB files, record their SHA-256 values in the contracts, and confirm the BIO-002 and BIO-003 hotspots against the structures.
- Before production GPU work: pin Boltz-1, Chai-1, Rosetta, and OpenMM container digests and replace the mock workers.

## Independent check, Phase 3, Nov 28, 03:02 EST

- Moon re-ran pytest: 24 passed in 2.49s, exit 0.
- CLI offline lint passed a good sequence and failed a cysteine sequence with FORBIDDEN_MOTIF at residue 1 and a fix.
- Moon re-ran the e2e loop: 18 steps, all pass, exit 0.
- The loop served AGENT.md, listed targets, submitted to stage3_mock_passed, and rejected a duplicate.
- No em dash found in the repo.

## Phase 4, web platform and scientific inspector

Status: Built locally. No push. No deploy. No Phase 5 work.

Bottleneck: A visitor must see in 10 seconds what is verified and what is still mock, so every mock number and every sample row carries its label on the page.
Novelty tier: Tier 1, a working local web proof with deterministic mocks, not a production site.
What it unblocks: Phase 5 can reuse the same pages for wet lab results.

What was built:

- apps/web, Next.js 14.2.35 App Router, TypeScript, Tailwind, React 18
- Pages: home, /targets, /targets/[id], /submissions, /submissions/[id], /submit
- app/lib/api.ts, API fetch helpers with live and sample fallback, plus pure.mjs for testable helpers
- components/ui.tsx, nav, footer, Mock, Sample, and Live badges, pipeline strip
- components/viewer.tsx, Mol* attempt with webpackIgnore, 2D contact diagram, plain note when no PDB file is present
- components/inspector.tsx, failure list with residues and fixes, SVG metric plots for Stage 2 and 3
- apps/web/tests/web.test.mjs, 8 node tests
- apps/web/tests/render-check.md, curl render evidence for live and sample modes
- apps/web/README.md, run instructions and honesty rules
- apps/api/main.py, POST /lint added, stores nothing, used by the submit flow pre-check

## Phase 4 commands run and results

- Node tests: npm test in apps/web, 8 passed, 0 failed.
- Old tests: .venv/bin/python -m pytest workers/stage1-linter/tests apps/cli/tests -q, 24 passed in 2.39s, exit 0.
- Install: npm install in apps/web, 107 packages added. Next first installed at 14.2.18, then raised to 14.2.35 after npm warned 14.2.18 has a security vulnerability.
- Build: npm run build, exit 0. Final build 3m37s on the first pass, 2m38s on the rebuild. Routes: /, /submissions, /submissions/[id], /submit, /targets, /targets/[id]. First Load JS 96 to 99 kB.
- Live pages, API on 8001 with temp DB /tmp/ltc-p4.db, web on 3000: / 200, /targets 200, /targets/BIO-001-EGFR-D3 200, /targets/BIO-002-SARSCOV2-S2 200, /targets/BIO-003-PCSK9 200, /submissions 200, /submit 200.
- Home content: Design proteins, Live leaderboard, BIO-001, BIO-002, BIO-003, Stage 1 lint, Mock.
- Submit flow: POST /lint passed a 60 aa sequence, GRAVY -0.865, charge -3.0. POST /submissions returned sub_76ca0100b416, status stage3_mock_passed, stage 2 and 3 mock true.
- Inspector: /submissions/sub_76ca0100b416 200, 28921 bytes. Has Stage 1 lint, Stages 2 and 3, Mock, GRAVY, pLDDT, Rosetta ddG, Epitope contact diagram, No PDB file is present, No verified badge.
- Submissions table lists the new submission after submit.
- Sample mode: API killed, /health refused. Home still 200, has Sample, API is down, sample-001. Submissions page still 200, has sample-002.
- Em dash check: grep for the em dash across the repo, excluding .git, .venv, node_modules, .next, and __pycache__, found none.

## Phase 4 deviations

- First build failed on import paths in the two detail pages. The lib path was wrong in one direction and the components path in the other. Fix: lib is ../../lib/api, components is ../../../components from app/targets/[id] and app/submissions/[id]. Rebuilt.
- Second build failed because webpack tried to resolve the optional molstar import. Fix: dynamic import with webpackIgnore and a variable module name, so the type checker also passes. Rebuilt.
- Third build failed on a type error: a re-export from pure.mjs does not bring the name into scope in api.ts. Fix: import the names, then re-export them. Rebuilt.
- Next 14.2.18 drew an npm security warning. Fix: raised next to 14.2.35 and rebuilt.
- The Mol* fallback note first rendered only after JS ran, so curl missed it. Fix: MolViewer starts in the unavailable state, so the note is in the served HTML. Rebuilt and re-checked.
- Builds are slow here, about 2.5 to 3.5 minutes each, mostly type checking and page generation.

## Phase 5, wet lab batch manager and anti-gaming hardening

Status: Built locally. No push. No deploy. Phases 1 to 5 done locally.

Bottleneck: A wet lab slot is the scarcest resource, so batch selection must spend it on diverse designs and no result may claim Verified without measured Kd and Tm.
Novelty tier: Tier 1, a working local proof with deterministic mocks and sample wet lab data, not a real lab integration.
What it unblocks: A real lab partner can replace the sample ingestion with a signed webhook later.

What was built:

- apps/api/wetlab.py, pure functions: codon optimization with a fixed E. coli table, Levenshtein edit distance, diversity clustering, manifest building, wet lab goal check
- apps/api/main.py, POST /wetlab/batches, GET /wetlab/batches, GET /wetlab/batches/{id}, GET /wetlab/batches/{id}/manifest, POST /wetlab/results, GET /wetlab/results, GET /wetlab/rejected-log, GET /budgets
- apps/api/phase5_fixtures.py, 12 diverse passing sequences plus a near duplicate helper and failing sequence helper
- apps/api/tests/test_phase5.py, 14 tests
- tests/e2e_phase5.py, 25 step end to end loop on port 8004 with a temp database
- apps/web/app/wetlab/page.tsx, batch list with CSV and JSON manifest links, wet lab results table, Verified badges only where measured Kd and Tm pass
- apps/web/app/lib/api.ts, getBatches and getWetlabResults with sample fallback, wetlab field on submissions
- apps/web/app/lib/pure.mjs, rankSubmissions puts Wet-Lab Verified first, statusLabel for wetlab_verified and wetlab_failed, SAMPLE_BATCHES and SAMPLE_RESULTS
- apps/web/app/page.tsx, leaderboard wet lab column shows Verified with Kd when present
- apps/web/components/ui.tsx, Wet lab nav link
- AGENT.md and apps/web/README.md, one short Phase 5 section each
- Limits: 10 submissions per key per hour, 3 GPU runs per key per hour, 5 submissions per contributor per day, near duplicate resubmit within 3 edits of a failed sequence fails with NEAR_DUPLICATE_RESUBMIT
- Admin key: env LEFTOCURE_ADMIN_KEY, local test default test-admin-key, documented in AGENT.md. No real secret is in the repo.

## Phase 5 commands run and results

- Pytest Phase 5: .venv/bin/python -m pytest apps/api/tests/test_phase5.py -q, 14 passed in 6.92s, exit 0.
- Full pytest: .venv/bin/python -m pytest workers/stage1-linter/tests apps/cli/tests apps/api/tests -q, 38 passed in 8.61s, exit 0. That is 10 old Stage 1 tests, 14 CLI and MCP tests, 14 Phase 5 tests.
- E2E Phase 5: .venv/bin/python tests/e2e_phase5.py, 25 steps, all PASS, exit 0. API on port 8004, temp database. 3 diverse submits reached stage3_mock_passed, near duplicate failed with DUPLICATE_TOO_SIMILAR, batch had 3 entries not 4, CSV manifest had header plus 3 rows with DNA, result ingest without admin key was 401, passing BLI result promoted to wetlab_verified with a signed receipt and source sample, leaderboard order put Verified first, fourth GPU run was 429 RATE_LIMIT_GPU, budgets showed 0 GPU runs left, sixth daily submission was 429 DAILY_CAP_EXCEEDED.
- E2E agent loop regression: .venv/bin/python tests/e2e_agent_loop.py, 18 steps, all PASS, exit 0.
- Web tests: npm test in apps/web, 10 passed, 0 failed. That is 8 old tests plus 2 new Phase 5 tests.
- Web build: npm run build in apps/web, exit 0. Routes: /, /submissions, /submissions/[id], /submit, /targets, /targets/[id], /wetlab. First Load JS 96 to 99 kB.
- Live pages, API on 8001 with temp DB /tmp/ltc-p5.db, web on 3000: /wetlab 200, 12091 bytes, shows Batches, Wet lab results, No batches yet, No wet lab results yet, sample labels. Home 200, Wet lab nav link present.
- Em dash check: grep for the em dash across the repo, excluding .git, .venv, node_modules, .next, and __pycache__, found none.

## Phase 5 deviations

- The e2e leaderboard step first failed. rankSubmissions scored a Verified submission the same as a Stage 3 mock pass, so the newest mock pass ranked first. Fix: rankSubmissions now scores wetlab_verified as 4, above Stage 3 mock pass at 3. Web tests now cover this. Re-test passed.
- The GPU rate limit test first reused sequences from the batch test, which failed Stage 1 as duplicates before the GPU cap could trip. Fix: the fixtures now hold 12 diverse passing sequences, and the GPU test uses 4 that no earlier test used. Re-test passed.
- The test file first used parents[2] for the repo root, which is apps, not the root, because the file sits one level deeper than main.py. Fix: parents[3]. Re-test passed.
- The pkill used to stop the verify servers matched its own shell command line and killed the exec session. The ports were still clear after, so the servers did stop. No code change needed.

## What remains before any real lab use

- Fetch the 3 PDB files, record their SHA-256 values, and confirm the BIO-002 and BIO-003 hotspots against the structures.
- Replace the mock Stage 2 and 3 workers with pinned Boltz-1, Chai-1, Rosetta, and OpenMM containers.
- Replace the test admin key with a real secret, and point POST /wetlab/results at a signed webhook from a real lab partner.
- Move the SQLite store to Postgres and the in-process queue to Redis before any public use.

## Independent check, Phase 5, Nov 28, 04:20 EST

- Moon re-ran pytest: 38 passed in 6.05s, exit 0.
- Moon re-ran web tests: 10 passed, 0 failed.
- Moon re-ran the Phase 5 e2e loop: 25 steps, all pass.
- The loop checked batch clustering, CSV export, BLI promotion, rate limit 429, and daily cap 429.
- No em dash found in the repo.
- Phases 1 to 5 are done locally. No push, no deploy, no live lab contact.

## Follow-ups for Phase 5

## Independent check, Phase 4, Nov 28, 03:54 EST

- Moon re-ran pytest: 24 passed in 4.89s, exit 0.
- Moon re-ran web tests: 8 passed, 0 failed.
- Moon started the API on 8001 and the web app on 3000 from the built output, no rebuild.
- Pages checked: home 200, targets 200, target detail 200, submissions 200, submit 200.
- Home has the tagline, Live leaderboard, all 3 targets, and Mock labels.
- Target page has the Epitope contact diagram and the note No PDB file is present.
- POST /lint passed the 60 aa sequence, GRAVY -0.865, charge -3.0.
- POST /submissions returned stage3_mock_passed, with mock in each job log entry.
- Servers stopped clean after the check.

- Phase 5: wet lab batch export, BLI and SPR ingestion, rate limits, anti-gaming hardening.
- Before any real claim: fetch the 3 PDB files, record their SHA-256 values, and confirm the BIO-002 and BIO-003 hotspots against the structures.
- Before production GPU work: pin Boltz-1, Chai-1, Rosetta, and OpenMM container digests and replace the mock workers.
- The web app has no Mol* installed. Install molstar and wire the viewer to a real PDB file when one is fetched.

