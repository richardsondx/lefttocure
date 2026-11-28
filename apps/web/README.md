# LeftToCure web, Phase 4

Next.js 14 App Router, TypeScript, Tailwind. Brand: deep slate #0F172A, green #10B981, amber #F59E0B, surface #F8FAFC, indigo #6366F1.

## Run locally

```bash
cd apps/web
npm install
npm run build
```

Start the API first, in the repo root, on port 8001:

```bash
./.venv/bin/uvicorn apps.api.main:app --port 8001 --host 127.0.0.1
```

Then start the web app on port 3000:

```bash
cd apps/web
npm run start
```

Open http://127.0.0.1:3000. Set NEXT_PUBLIC_LEFTOCURE_API_URL to point at another API.

## Pages

- `/` home, hero, pipeline strip, leaderboard, target cards
- `/targets` open target registry
- `/targets/[id]` target detail, thresholds, contact diagram, submissions
- `/submissions` audit table with target and status filters
- `/submissions/[id]` inspector, Stage 1 metrics, Stage 2 and 3 mock plots, failures with residues
- `/submit` 5 step flow, paste or upload FASTA, pick target, declare, lint, submit

## Honesty rules

- Stage 2 and 3 are mock in this build. Every mock number carries a Mock label.
- When the API is down, pages show sample data labelled Sample, never fake live data.
- No PDB file is present yet, so the viewer shows a 2D contact diagram and a plain note. No fake 3D structure.

## Tests

```bash
npm test
```

8 node tests cover FASTA parsing, status labels, ranking, bar widths, and sample data. The old pytest suite still runs from the repo root.
