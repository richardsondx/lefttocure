// Pure helpers for LeftToCure web. Plain JS so node --test can import them
// directly, with no TypeScript step. api.ts re-exports these.

export function parseFasta(text) {
  const lines = text.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
  const seqLines = lines.filter((l) => !l.startsWith(">"));
  return seqLines.join("").replace(/\s+/g, "").toUpperCase();
}

export function statusLabel(status) {
  if (status === "wetlab_verified") return "Wet-Lab Verified";
  if (status === "wetlab_failed") return "Wet lab fail";
  if (status === "stage3_mock_passed") return "Stage 3 mock pass";
  if (status === "stage3_mock_failed") return "Stage 3 mock fail";
  if (status === "stage2_mock_failed") return "Stage 2 mock fail";
  if (status === "stage1_failed") return "Stage 1 fail";
  return status;
}

export function isWetlabVerified(status) {
  return status === "wetlab_verified";
}

export function rankSubmissions(rows) {
  const score = (s) => (s.status === "wetlab_verified" ? 4 : s.stage3?.passed ? 3 : s.stage2?.passed ? 2 : s.stage1.passed ? 1 : 0);
  return [...rows].sort((a, b) => score(b) - score(a));
}

export function barWidth(value, max) {
  if (max <= 0) return 0;
  return Math.max(0, Math.min(100, Math.round((value / max) * 100)));
}

export const SAMPLE_TARGETS = [
  { target_id: "BIO-001-EGFR-D3", name: "EGFR Domain III Antagonist", area: "Oncology", pdb_id: "1IVO", epitope_hotspots: ["A:Q384", "A:Q408", "A:H409", "A:K443", "A:Y446"], contract_hash: "sample", constraints: { min_length: 50, max_length: 110, min_plddt: 85, min_iptm: 0.8, max_rosetta_ddg_kcal: -12, min_delta_sasa_a2: 1150, min_interface_hbonds: 5, max_buns: 2, max_md_rmsd_20ns_angstrom: 2.5 }, wetlab_goal: { kd_nM_max: 10, tm_c_min: 65 } },
  { target_id: "BIO-002-SARSCOV2-S2", name: "Pan-Coronavirus S2 Stem-Helix Binder", area: "Virology", pdb_id: "7R8L", epitope_hotspots: ["A:L1145", "A:F1148", "A:K1149", "A:E1150", "A:L1152"], contract_hash: "sample", constraints: { min_length: 50, max_length: 110, min_plddt: 85, min_iptm: 0.8, max_rosetta_ddg_kcal: -12, min_delta_sasa_a2: 1150, min_interface_hbonds: 5, max_buns: 2, max_md_rmsd_20ns_angstrom: 2.5 }, wetlab_goal: { kd_nM_max: 10, tm_c_min: 65 }, hotspot_status: "provisional" },
  { target_id: "BIO-003-PCSK9", name: "PCSK9 LDLR-Interface Inhibitor", area: "Cardiology", pdb_id: "2P4E", epitope_hotspots: ["A:D374", "A:T377", "A:F379", "A:R194", "A:S153"], contract_hash: "sample", constraints: { min_length: 50, max_length: 110, min_plddt: 85, min_iptm: 0.8, max_rosetta_ddg_kcal: -12, min_delta_sasa_a2: 1150, min_interface_hbonds: 5, max_buns: 2, max_md_rmsd_20ns_angstrom: 2.5 }, wetlab_goal: { kd_nM_max: 10, tm_c_min: 65 }, hotspot_status: "provisional" },
];

export const SAMPLE_BATCHES = [
  { batch_id: "sample-batch-001", target_id: "BIO-001-EGFR-D3", created_at: "2026-11-28T00:00:00+00:00", status: "ready", entry_count: 2, source: "sample" },
];

export const SAMPLE_RESULTS = [
  { result_id: "sample-wl-001", submission_id: "sample-001", kd_nM: 5.0, kon: 100000, koff: 0.001, tm_c: 70.0, expression_yield: 80.0, method: "BLI", lab: "Sample Lab", received_at: "2026-11-28T00:00:00+00:00", source: "sample" },
];

export const SAMPLE_SUBMISSIONS = [
  { submission_id: "sample-001", target_id: "BIO-001-EGFR-D3", contributor: "sample-designer", status: "stage3_mock_passed", sequence: "AEKQSTDQGSAEKLQSTVIG".repeat(3), stage1: { passed: true, metrics: { length: 60, gravy: -0.865, net_charge_ph74: -3, aggregation_risk: 3.6, shannon_complexity_bits: 3.346 }, failures: [] }, stage2: { passed: true, mock: true, mode: "mock", metrics: { plddt: 90.94, iptm: 0.904, pae_interaction_angstrom: 4.64, sc_rmsd_angstrom: 1.34, epitope_lock_contacts: 5 } }, stage3: { passed: true, mock: true, mode: "mock", metrics: { rosetta_ddg_kcal_per_mol: -16.53, delta_sasa_a2: 1403, interface_hbonds: 7, buns: 1, md_rmsd_20ns_angstrom: 1.63 } }, job_log: [{ queue: "cpu-fast", stage: "stage1", mode: "mock" }, { queue: "gpu-cofold", stage: "stage2", mode: "mock" }, { queue: "gpu-md", stage: "stage3", mode: "mock" }] },
  { submission_id: "sample-002", target_id: "BIO-003-PCSK9", contributor: "sample-agent", status: "stage1_failed", sequence: "CAEKQSTDQGSAEKLQSTVIG".repeat(3).slice(0, 61), stage1: { passed: false, metrics: { length: 61, gravy: -0.81, net_charge_ph74: -3.11, aggregation_risk: 3.5, shannon_complexity_bits: 3.412 }, failures: [{ code: "FORBIDDEN_MOTIF", message: "Forbidden motif C starts at residue 1.", residue_indices: [0], fix: "Replace the cysteine with serine." }] }, stage2: null, stage3: null, job_log: [{ queue: "cpu-fast", stage: "stage1", mode: "mock" }] },
];
