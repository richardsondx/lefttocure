export const API_URL =
  process.env.NEXT_PUBLIC_LEFTOCURE_API_URL || "http://127.0.0.1:8001";

import { parseFasta, statusLabel, isWetlabVerified, rankSubmissions, barWidth, SAMPLE_TARGETS, SAMPLE_SUBMISSIONS, SAMPLE_BATCHES, SAMPLE_RESULTS } from "./pure.mjs";

export { parseFasta, statusLabel, isWetlabVerified, rankSubmissions, barWidth, SAMPLE_TARGETS, SAMPLE_SUBMISSIONS, SAMPLE_BATCHES, SAMPLE_RESULTS };

export type Failure = {
  code: string;
  message: string;
  residue_indices: number[];
  fix?: string;
  detail?: Record<string, unknown>;
};

export type Stage1 = {
  passed: boolean;
  metrics: Record<string, number | string | number[]>;
  failures: Failure[];
};

export type StageResult = {
  passed: boolean;
  mock?: boolean;
  mode?: string;
  metrics?: Record<string, number | string>;
  failures?: unknown[];
  contract_hash?: string;
  worker_digest?: string;
  container_digest?: string;
  signature?: string;
} | null;

export type Target = {
  target_id: string;
  name: string;
  area: string;
  pdb_id: string;
  epitope_hotspots: string[];
  contract_hash: string;
  constraints: Record<string, number | number[] | string[]>;
  wetlab_goal: Record<string, number>;
  hotspot_status?: string;
};

export type SubmissionSummary = {
  submission_id: string;
  target_id: string;
  contributor: string;
  status: string;
};

export type WetlabResult = {
  result_id: string;
  submission_id: string;
  kd_nM: number;
  kon: number;
  koff: number;
  tm_c: number;
  expression_yield: number;
  method: string;
  lab: string;
  received_at: string;
  source: string;
};

export type Batch = {
  batch_id: string;
  target_id: string;
  created_at: string;
  status: string;
  entry_count: number;
  source: string;
  entries?: { rank: number; submission_id: string; target_id: string; sequence: string; dna: string; rosetta_ddg_kcal_per_mol: number; iptm: number }[];
};

export type Submission = SubmissionSummary & {
  sequence: string;
  stage1: Stage1;
  stage2: StageResult;
  stage3: StageResult;
  job_log: { queue: string; stage: string; mode: string }[];
  wetlab?: WetlabResult | null;
};

async function fetchJson(path: string): Promise<unknown> {
  const res = await fetch(`${API_URL}${path}`, { cache: "no-store", signal: AbortSignal.timeout(5000) });
  if (!res.ok) throw new Error(`API ${path} returned ${res.status}`);
  return res.json();
}

export async function getTargets(): Promise<{ data: Target[]; live: boolean }> {
  try {
    const data = (await fetchJson("/targets")) as Target[];
    return { data, live: true };
  } catch {
    return { data: SAMPLE_TARGETS, live: false };
  }
}

export async function getTarget(id: string): Promise<{ data: Target | null; live: boolean }> {
  try {
    const data = (await fetchJson(`/targets/${id}`)) as Target;
    return { data, live: true };
  } catch {
    return { data: SAMPLE_TARGETS.find((t) => t.target_id === id) || null, live: false };
  }
}

export async function getSubmissions(): Promise<{ data: Submission[]; live: boolean }> {
  try {
    const list = (await fetchJson("/submissions")) as SubmissionSummary[];
    const details: Submission[] = [];
    for (const item of list.slice(0, 10)) {
      try {
        details.push((await fetchJson(`/submissions/${item.submission_id}`)) as Submission);
      } catch {
        details.push({ ...item, sequence: "", stage1: { passed: false, metrics: {}, failures: [] }, stage2: null, stage3: null, job_log: [] });
      }
    }
    return { data: details, live: true };
  } catch {
    return { data: SAMPLE_SUBMISSIONS, live: false };
  }
}

export async function getSubmission(id: string): Promise<{ data: Submission | null; live: boolean }> {
  if (id.startsWith("sample-")) {
    return { data: SAMPLE_SUBMISSIONS.find((s) => s.submission_id === id) || null, live: false };
  }
  try {
    const data = (await fetchJson(`/submissions/${id}`)) as Submission;
    return { data, live: true };
  } catch {
    return { data: null, live: false };
  }
}

export async function getBatches(): Promise<{ data: Batch[]; live: boolean }> {
  try {
    const data = (await fetchJson("/wetlab/batches")) as Batch[];
    return { data, live: true };
  } catch {
    return { data: SAMPLE_BATCHES, live: false };
  }
}

export async function getWetlabResults(): Promise<{ data: WetlabResult[]; live: boolean }> {
  try {
    const data = (await fetchJson("/wetlab/results")) as WetlabResult[];
    return { data, live: true };
  } catch {
    return { data: SAMPLE_RESULTS, live: false };
  }
}
