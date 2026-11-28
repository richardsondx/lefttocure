-- LeftToCure Postgres schema, Phases 1 and 2.
-- Local runs use SQLite in apps/api/data. This schema is for production use.

CREATE TABLE IF NOT EXISTS targets (
  target_id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  area TEXT NOT NULL,
  pdb_id TEXT NOT NULL,
  contract_hash TEXT NOT NULL,
  contract_json JSONB NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS submissions (
  id TEXT PRIMARY KEY,
  target_id TEXT NOT NULL REFERENCES targets(target_id),
  sequence TEXT NOT NULL,
  contributor TEXT NOT NULL DEFAULT 'anonymous',
  status TEXT NOT NULL,
  stage1_json JSONB,
  stage2_json JSONB,
  stage3_json JSONB,
  job_log_json JSONB,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_submissions_target ON submissions(target_id);
CREATE INDEX IF NOT EXISTS idx_submissions_status ON submissions(status);

CREATE TABLE IF NOT EXISTS certificates (
  id TEXT PRIMARY KEY,
  submission_id TEXT NOT NULL REFERENCES submissions(id),
  stage TEXT NOT NULL,
  signature TEXT NOT NULL,
  cert_json JSONB NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
