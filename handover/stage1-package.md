# Stage 1 package: LeftToCure Phases 1 and 2

Decision: Build Phases 1 and 2 only in ~/workspace/lefttocure, with a deterministic Stage 1 linter, mock Stage 2 and 3 workers, a local API, and a static brand preview.
Action: Build the monorepo, run the tests, record the exact results in HANDOVER.md, and stop before Phase 3.
If wrong: Time goes to a local proof that cannot run the agent loop, and Phase 3 starts from a weak base.

## Bottleneck

Trust in a binder claim blocks the whole goal, so the linter and mock workers must reject bad inputs with exact reasons before any GPU claim.

## Novelty tier

Tier 1: a working local proof of the verification pipeline with deterministic mocks, not a new protein or a real GPU result.
What it unblocks: Phase 3 agent protocol can iterate against a real local API.

## Kit

No proven field kit exists for this work. New kit to build first: LeftToCure Phase 1 and 2 kit, in this repo, proof is the test run in HANDOVER.md.

## First Principles ladder, Outcome 3, full ladder

### Step 1: Name the decision

Decision: Build Phases 1 and 2 only, with mocks, and prove them with local tests.
Action: Write the code, run pytest, run the API smoke test, run the mock workers, and verify one certificate.
If wrong: The team builds Phase 3 on a pipeline that rejects good designs or passes bad ones.

### Step 2 and 3: Claims, each with status and evidence

Claim count: 8. Limit is 8.

1. Load bearing. Stage 1 thresholds in the brief are testable locally with no GPU. Status: verified. Source: the task brief lists length 50 to 110, charge, GRAVY, motifs, and dedup. Test: pytest covers pass, aggregating, over-charged, duplicate, bad alphabet, short, long, and motif cases.
2. Load bearing. Mock Stage 2 and 3 workers can prove pipeline plumbing with no real model weights. Status: verified. Source: the task brief orders --mode=mock for local work. Test: mock runs produce a signed certificate, and --mode=gpu refuses with no CUDA.
3. Load bearing. FastAPI with a SQLite fallback runs locally with no Postgres and no Redis. Status: verified. Source: the task brief allows a SQLite fallback. Test: API smoke test on a free local port lists 3 targets and returns a submission status.
4. Load bearing. Target IDs BIO-001, BIO-002, and BIO-003 map to PDB 1IVO, 7R8L, and 2P4E in the brief. Status: cited. Source: the task brief names each PDB ID. Test: none run, because live RCSB contact is out of scope. The IDs are labels in local contracts, not a claim that the PDB files were fetched.
5. Load bearing. Standard residue masses, pKa values, and Kyte-Doolittle values give deterministic MW, charge, and GRAVY. Status: verified. Source: the tables are embedded in workers/stage1-linter/linter.py with named values. Test: unit tests check a known short peptide mass and charge sign.
6. Load bearing. A SHA-256 certificate binds contract hash, sequence, worker digests, and metrics. Status: verified. Source: the certificate schema in packages/schemas. Test: the verify script passes a good cert and fails a tampered cert.
7. Load bearing. An in-process queue can move a job from cpu-fast to gpu-cofold to gpu-md when Redis is absent. Status: verified. Source: the queue code in apps/api. Test: the smoke test shows each stage status in order.
8. Not load bearing. A static preview can show the brand with no backend. Status: verified. Source: docs/BRAND.md. Test: apps/web-preview/index.html opens from file and shows hero, pipeline, cards, and leaderboard.

Fetch list, one line per load bearing claim:
- Claim 1: run python3 -m pytest workers/stage1-linter/tests -q, settles the linter.
- Claim 2: run Stage 2 and Stage 3 in --mode=mock, settles mock plumbing.
- Claim 3: run uvicorn on a free port and call GET /targets, settles the API.
- Claim 4: no fetch, live RCSB contact is out of scope, the PDB IDs stay as brief labels.
- Claim 5: run the known peptide unit test, settles the tables.
- Claim 6: run the verify script on a good cert and a tampered cert, settles the binding.
- Claim 7: run the submission flow end to end, settles the queue order.

### Step 4: What would break it

Counter case 1: The linter passes a sequence that should fail, because a threshold is coded wrong. Observable fact: a pytest case for that threshold fails. Check: run pytest and read each failure.
Counter case 2: A mock result is read as a real result, because a label is missing. Observable fact: a certificate or page lacks the word mock. Check: search the certificate and preview for the mock label.

### Step 5: Rebuild from true facts

True facts used:
- The brief sets the Stage 1, 2, and 3 thresholds.
- The brief orders mock mode for local work.
- The brief allows a SQLite fallback and an in-process queue.
- The brand palette, type, and page order are set in the task.
Dropped: No claim that any binder binds in real life. No claim that PDB files were fetched. No claim that a GPU ran.
New answer from true facts only: Build the local pipeline, label every mock result as mock, and prove each gate with a test.

### Step 6: Decide and record

- Decision: Build Phases 1 and 2 only, with mocks, and prove them with local tests.
- Biggest open risk: A wrong threshold in the linter could pass a bad design or reject a good one.
- What would change my mind: A failed pytest case, a failed tamper test, or a GPU refusal that is not recorded.
- Open questions: Which real PDB file hash belongs in each contract once live fetch is allowed? What is the exact Boltz-1 container digest for production? Which wet lab partner signs the first batch?

## Proof of done

- pytest passes on the Stage 1 tests.
- GET /targets lists 3 targets.
- POST /submissions runs Stage 1 and returns structured failures with residue indices.
- Mock Stage 2 and 3 run and produce a signed certificate.
- The verify script passes a good cert and fails a tampered cert.
- The static preview opens from file.

## Will not touch

- No push to GitHub.
- No deploy.
- No live lab contact.
- No real model download.
- No Phase 3 CLI or MCP.
- No Phase 4 Next.js app.
- No Phase 5 wet lab batching.

## Cost and limits

- Cost: $0 in paid model calls for the build, plus local compute only.
- Limit: hard, 90 minutes of work, then return partial findings and stop.
- Fix attempts: 5 per run, shared.
