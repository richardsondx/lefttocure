# Render check, Phase 4

Method: curl against the local production build. API on 127.0.0.1:8001 with a temp database at /tmp/ltc-p4.db. Web on 127.0.0.1:3000. All curl calls used --noproxy '*'.

## Live mode, API up

- `/` 200, 21055 bytes. Has: Design proteins, Live leaderboard, BIO-001, BIO-002, BIO-003, Stage 1 lint, Mock.
- `/targets` 200, 14180 bytes. Has: Open target registry, BIO-001-EGFR-D3, 1IVO.
- `/targets/BIO-001-EGFR-D3` 200, 17274 bytes.
- `/targets/BIO-002-SARSCOV2-S2` 200, 17345 bytes.
- `/targets/BIO-003-PCSK9` 200, 17268 bytes.
- `/submissions` 200, 12369 bytes. Has: Submission audit table, Filter.
- `/submit` 200, 9693 bytes.
- Submit flow: POST /lint passed a 60 aa sequence, GRAVY -0.865, charge -3.0. POST /submissions returned sub_76ca0100b416, status stage3_mock_passed, stage 2 and 3 mock true.
- `/submissions/sub_76ca0100b416` 200, 28921 bytes. Has: Stage 1 lint, Stages 2 and 3, Mock, GRAVY, pLDDT, Rosetta ddG, Epitope contact diagram, No PDB file is present, No verified badge.
- Submissions table lists the new submission after submit.

## Sample mode, API down

- API killed, /health refused. Home still 200, 23414 bytes. Has: Sample, API is down, sample-001, Design proteins.
- Submissions page still 200. Has sample-002.

## Gap found and fixed in this run

- The Mol* fallback note first rendered only after JS ran, so curl missed it. Fix: MolViewer starts in the unavailable state, so the note is in the served HTML. Rebuilt and re-checked. Inspector now has the PDB note.
