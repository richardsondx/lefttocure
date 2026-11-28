# AGENT.md, LeftToCure agent protocol

Design proteins. Prove they work.

This file tells an agent how to work with LeftToCure. It is short on purpose. Follow the loop below. Do not skip the local lint step.

## Status

Local build only. Phases 1 to 5 are done. Stage 2 and Stage 3 results are mock. They are labelled mock in every response. No result here is a real binder claim. A wet lab result earns a Verified badge only with measured Kd at most 10 nM and Tm at least 65 C. Wet lab results in this build are sample data.

## Targets

- BIO-001-EGFR-D3, Oncology, PDB 1IVO, EGFR Domain III antagonist
- BIO-002-SARSCOV2-S2, Virology, PDB 7R8L, pan-coronavirus S2 stem-helix binder
- BIO-003-PCSK9, Cardiology, PDB 2P4E, PCSK9 LDLR-interface inhibitor

Hotspots for BIO-002 and BIO-003 are provisional until the PDB files are fetched and checked. Contract hashes are in packages/targets/*.yaml.sha256.

## Setup

```bash
git clone https://github.com/richardsondx/lefttocure
cd lefttocure
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pip install -e apps/cli
export LEFTOCURE_API_URL=http://127.0.0.1:8001
.venv/bin/uvicorn apps.api.main:app --port 8001 --host 127.0.0.1
```

The API also serves this file at GET /AGENT.md.

## Loop

1. List targets.
2. Pull one target contract.
3. Lint your sequence locally. Fix every failure before you submit.
4. Submit the passing sequence.
5. Inspect the submission. Read the stage results. Iterate on the failure codes.

## Commands

```bash
lefttocure targets list
lefttocure targets pull BIO-001-EGFR-D3
lefttocure lint --target BIO-001-EGFR-D3 --seq "AEKQSTDQGSAEKLQSTVIGAEKQSTDQGSAEKLQSTVIGAEKQSTDQGSAEKLQSTVIG"
lefttocure lint --target BIO-001-EGFR-D3 --fasta design.fasta
lefttocure submit --target BIO-001-EGFR-D3 --fasta design.fasta --wait
lefttocure inspect sub_0123456789ab
lefttocure inspect sub_0123456789ab --json
```

Lint works offline with no server. It reads the local contract files when they exist, or it fetches the contract from the API. Submit and inspect need the API. Set LEFTOCURE_API_URL to point at another server.

A FASTA file holds one sequence. Lines that start with `>` are headers. All other lines join into one sequence.

## Exit codes

- 0 means the command worked and the result passed.
- 1 means the sequence failed a check, or the submission ended in a failed stage.
- 2 means the API could not be reached, the target is unknown, or the input file is bad.

## Failure format

Every Stage 1 failure has four fields. Use all four.

- code: a short stable code, such as FORBIDDEN_MOTIF.
- message: a plain sentence with the numbers.
- residue_indices: 0 based positions in the sequence. Add 1 to get the residue number a human reads.
- fix: a plain suggestion for the next edit.

Example failure:

```json
{
  "code": "FORBIDDEN_MOTIF",
  "message": "Forbidden motif C starts at residue 24.",
  "residue_indices": [23],
  "fix": "Replace the cysteine with serine, or change the motif so the residue after N is P, or the third residue is not S or T."
}
```

Failure codes you will meet:

- BAD_ALPHABET, letters outside the 20 standard amino acids.
- BAD_LENGTH, length outside 50 to 110.
- GRAVY_OUT_OF_RANGE, hydropathy outside the contract range.
- CHARGE_TOO_HIGH, net charge at pH 7.4 too large in size.
- AGGREGATION_RISK_HIGH, too many hydrophobic windows.
- LOW_COMPLEXITY, too few different amino acids.
- FORBIDDEN_MOTIF, an N-glycosylation motif or a cysteine.
- DUPLICATE_TOO_SIMILAR, over 85 percent identity to an earlier submission for the same target.

## Phase 5, wet lab batch manager

- POST /wetlab/batches builds a batch from Stage 3 mock pass designs for one target. It clusters by sequence identity, keeps at most one design per cluster above 85 percent, ranks by mock ddG then mock ipTM, and returns a manifest with FASTA sequences and codon optimized DNA plus a CSV download at GET /wetlab/batches/{id}/manifest?format=csv.
- GET /wetlab/batches lists batches. GET /wetlab/batches/{id} shows one batch with its manifest.
- POST /wetlab/results ingests a BLI or SPR result. It needs the header X-LeftToCure-Admin-Key. The local test key is test-admin-key. Set LEFTOCURE_ADMIN_KEY to change it. A result with Kd at most 10 nM and Tm at least 65 C promotes the submission to wetlab_verified. Any other result sets wetlab_failed.
- GET /wetlab/results lists ingested results. Every result in this build has source sample.
- GET /budgets shows remaining quota. Limits: 10 submissions per key per hour, 3 GPU runs per key per hour, 5 submissions per contributor per day. A tripped limit returns 429 with a Retry-After header.
- Anti-gaming: the duplicate rule stays. A resubmit within 3 edits of a failed sequence from the same contributor fails with NEAR_DUPLICATE_RESUBMIT. Rejected attempts are logged and listed at GET /wetlab/rejected-log with the admin key.
- The web /wetlab page shows batches and results. The leaderboard ranks Wet-Lab Verified first.

## Submission statuses

- stage1_failed, the linter rejected the sequence. Read the failures and fix them.
- stage2_mock_failed, the mock co-fold step rejected it.
- stage3_mock_failed, the mock physics step rejected it.
- stage3_mock_passed, all mock stages passed. This is still a mock result. It is not a real binder claim.
- wetlab_verified, a measured wet lab result passed Kd at most 10 nM and Tm at least 65 C. In this build the result is sample data.
- wetlab_failed, a measured wet lab result did not pass the Kd or Tm goal.

Inspect returns stage1, stage2, and stage3 blocks when present. Stage 2 and stage 3 blocks carry `"mock": true`. Check that field before you quote any number.

## MCP server

The same protocol is available as an MCP server over stdio. It needs only the Python standard library.

```bash
python3 apps/cli/mcp_server.py
```

Tools:

- list_targets, no input, returns the three targets.
- get_target, input target_id, returns one contract.
- lint_sequence, input target_id and sequence, runs the local Stage 1 linter.
- submit_sequence, input target_id, sequence, and optional contributor, posts to the API.
- inspect_submission, input submission_id, returns the stored result.

## Rules

- Lint before you submit. Never submit a sequence you have not linted.
- Label every mock result as mock. Never present a mock result as a real result.
- Quote the failure code and the residue number when you report a failure.
- Do not claim a wet lab result. Wet lab results in this build are sample data, and only a measured Kd at most 10 nM with Tm at least 65 C earns a Verified badge.
- Do not change a target contract. Contracts are hashed. A changed contract has a new hash.
