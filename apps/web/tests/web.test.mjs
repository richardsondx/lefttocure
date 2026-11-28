import test from "node:test";
import assert from "node:assert/strict";
import { parseFasta, statusLabel, isWetlabVerified, rankSubmissions, barWidth, SAMPLE_TARGETS, SAMPLE_SUBMISSIONS, SAMPLE_BATCHES, SAMPLE_RESULTS } from "../app/lib/pure.mjs";

test("parseFasta strips the header and whitespace", () => {
  assert.equal(parseFasta(">design 1\nAEKQ STD\nQGSA"), "AEKQSTDQGSA");
});

test("parseFasta joins multi-line FASTA and uppercases it", () => {
  assert.equal(parseFasta(">x\naekq\nstdq"), "AEKQSTDQ");
});

test("statusLabel names mock stages plainly", () => {
  assert.equal(statusLabel("stage3_mock_passed"), "Stage 3 mock pass");
  assert.equal(statusLabel("stage1_failed"), "Stage 1 fail");
  assert.equal(statusLabel("stage2_mock_failed"), "Stage 2 mock fail");
  assert.equal(statusLabel("wetlab_verified"), "Wet-Lab Verified");
  assert.equal(statusLabel("wetlab_failed"), "Wet lab fail");
});

test("rankSubmissions puts Wet-Lab Verified first", () => {
  const verified = { ...SAMPLE_SUBMISSIONS[0], status: "wetlab_verified" };
  const ranked = rankSubmissions([SAMPLE_SUBMISSIONS[0], verified, SAMPLE_SUBMISSIONS[1]]);
  assert.equal(ranked[0].status, "wetlab_verified");
  assert.equal(ranked[0].submission_id, "sample-001");
});

test("sample batches and results carry the sample label", () => {
  assert.equal(SAMPLE_BATCHES.length, 1);
  assert.equal(SAMPLE_BATCHES[0].source, "sample");
  assert.equal(SAMPLE_RESULTS.length, 1);
  assert.equal(SAMPLE_RESULTS[0].source, "sample");
  assert.equal(SAMPLE_RESULTS[0].kd_nM <= 10 && SAMPLE_RESULTS[0].tm_c >= 65, true);
});

test("isWetlabVerified is false for every mock status", () => {
  assert.equal(isWetlabVerified("stage3_mock_passed"), false);
  assert.equal(isWetlabVerified("wetlab_verified"), true);
});

test("rankSubmissions puts stage 3 mock pass first", () => {
  const ranked = rankSubmissions(SAMPLE_SUBMISSIONS);
  assert.equal(ranked[0].submission_id, "sample-001");
  assert.equal(ranked[1].submission_id, "sample-002");
});

test("barWidth clamps to 0 to 100", () => {
  assert.equal(barWidth(50, 100), 50);
  assert.equal(barWidth(200, 100), 100);
  assert.equal(barWidth(-5, 100), 0);
  assert.equal(barWidth(5, 0), 0);
});

test("sample targets cover the 3 launch targets", () => {
  assert.equal(SAMPLE_TARGETS.length, 3);
  assert.deepEqual(SAMPLE_TARGETS.map((t) => t.target_id), ["BIO-001-EGFR-D3", "BIO-002-SARSCOV2-S2", "BIO-003-PCSK9"]);
  for (const t of SAMPLE_TARGETS) assert.equal(t.epitope_hotspots.length, 5);
});

test("sample submissions carry mock labels, never a verified claim", () => {
  assert.equal(SAMPLE_SUBMISSIONS[0].stage2.mock, true);
  assert.equal(SAMPLE_SUBMISSIONS[0].stage3.mock, true);
  assert.equal(SAMPLE_SUBMISSIONS[0].status, "stage3_mock_passed");
  assert.equal(SAMPLE_SUBMISSIONS[1].stage1.failures[0].code, "FORBIDDEN_MOTIF");
  assert.deepEqual(SAMPLE_SUBMISSIONS[1].stage1.failures[0].residue_indices, [0]);
});
