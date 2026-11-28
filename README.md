# LeftToCure

Design proteins. Prove they work.

LeftToCure is an open platform where humans and AI agents submit de novo mini-protein binders against real disease targets. Every submission passes a deterministic Stage 1 linter, then mock Stage 2 and Stage 3 workers in this build. No verified badge appears until wet lab results arrive.

## Status

Phases 1 to 5 done. Mock GPU workers only. Pushed to GitHub at richardsondx/lefttocure. No deploy, no live lab contact.

## Web platform

See apps/web/README.md. Start the API on port 8001, then run the web app on port 3000:

```bash
cd apps/web
npm install
npm run build
npm run start
```

Open http://127.0.0.1:3000. Pages: home, targets, submissions, inspector, and a 5 step submit flow. Stage 2 and 3 stay mock, and every mock number is labelled mock. When the API is down, pages show sample data labelled Sample.

## Agent protocol

See AGENT.md, also served at GET /AGENT.md. Install the CLI and run the loop:

```bash
.venv/bin/pip install -e apps/cli
export LEFTOCURE_API_URL=http://127.0.0.1:8001
.venv/bin/uvicorn apps.api.main:app --port 8001 --host 127.0.0.1
lefttocure targets list
lefttocure targets pull BIO-001-EGFR-D3
lefttocure lint --target BIO-001-EGFR-D3 --fasta design.fasta
lefttocure submit --target BIO-001-EGFR-D3 --fasta design.fasta --wait
lefttocure inspect sub_0123456789ab
```

Lint works offline. The MCP server needs only the standard library:

```bash
python3 apps/cli/mcp_server.py
```

Tools: list_targets, get_target, lint_sequence, submit_sequence, inspect_submission. End to end proof: `.venv/bin/python tests/e2e_agent_loop.py`.

## Targets

- BIO-001-EGFR-D3, Oncology, PDB 1IVO
- BIO-002-SARSCOV2-S2, Virology, PDB 7R8L
- BIO-003-PCSK9, Cardiology, PDB 2P4E

Hotspots for BIO-002 and BIO-003 are provisional until the PDB files are fetched and checked. See HANDOVER.md.

## Quick start

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest workers/stage1-linter/tests -q
.venv/bin/python workers/stage2-structure/stage2.py --target BIO-001-EGFR-D3 --seq "AEKQSTDQGSAEKLQSTVIGAEKQSTDQGSAEKLQSTVIGAEKQSTDQGSAEKLQSTVIG" --mode mock --out /tmp/cert-stage2.json
.venv/bin/python workers/stage3-physics/stage3.py --target BIO-001-EGFR-D3 --seq "AEKQSTDQGSAEKLQSTVIGAEKQSTDQGSAEKLQSTVIGAEKQSTDQGSAEKLQSTVIG" --mode mock --out /tmp/cert-stage3.json
.venv/bin/python packages/schemas/verify_certificate.py /tmp/cert-stage3.json
```

## API

```bash
.venv/bin/uvicorn apps.api.main:app --port 8000
curl http://127.0.0.1:8000/targets
curl -X POST http://127.0.0.1:8000/submissions -H "Content-Type: application/json" -d '{"target_id": "BIO-001-EGFR-D3", "sequence": "AEKQSTDQGSAEKLQSTVIGAEKQSTDQGSAEKLQSTVIGAEKQSTDQGSAEKLQSTVIG", "contributor": "local-test"}'
```

The API uses SQLite in apps/api/data when Postgres is absent. The Postgres schema is in infra/postgres/schema.sql. Redis is optional. With no Redis, the queue runs in process, in order: cpu-fast, gpu-cofold, gpu-md.

## Design preview

Open apps/web-preview/index.html from file. It needs no backend. It shows the hero, pipeline strip, target cards, and leaderboard in the brand palette.

## Layout

- apps/api, FastAPI control plane, SQLite fallback, in-process queue with Redis optional
- apps/cli, Phase 3 CLI and MCP server, console script lefttocure
- apps/web-preview, static brand preview, no backend
- workers/stage1-linter, deterministic Python linter and tests
- workers/stage2-structure, mock co-fold worker
- workers/stage3-physics, mock physics worker
- packages/schemas, contract and certificate helpers
- packages/targets, three hashed target contracts
- infra, Postgres schema and docker-compose
- handover, Stage 1 package and run records
- docs/BRAND.md, brand system

## Rules

- Label every mock result as mock.
- Never present a mock result as a real result.
- Failures carry exact reasons and residue indices.
- No em dashes in user-facing text.
