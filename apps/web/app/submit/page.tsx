"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

const API_URL = process.env.NEXT_PUBLIC_LEFTOCURE_API_URL || "http://127.0.0.1:8001";

type Target = { target_id: string; name: string; area: string };
type Failure = { code: string; message: string; residue_indices: number[]; fix?: string };

function parseFasta(text: string): string {
  return text.split(/\r?\n/).map((l) => l.trim()).filter(Boolean).filter((l) => !l.startsWith(">")).join("").replace(/\s+/g, "").toUpperCase();
}

export default function SubmitPage() {
  const [step, setStep] = useState(1);
  const [targets, setTargets] = useState<Target[]>([]);
  const [targetId, setTargetId] = useState("BIO-001-EGFR-D3");
  const [input, setInput] = useState("");
  const [declare, setDeclare] = useState("human-designed");
  const [lint, setLint] = useState<{ passed: boolean; failures: Failure[]; metrics: Record<string, unknown> } | null>(null);
  const [lintError, setLintError] = useState("");
  const [result, setResult] = useState<{ submission_id: string; status: string } | null>(null);
  const [submitError, setSubmitError] = useState("");

  useEffect(() => {
    fetch(`${API_URL}/targets`).then((r) => r.json()).then((d) => setTargets(d)).catch(() => setTargets([]));
  }, []);

  const seq = parseFasta(input);

  async function runLint() {
    setLintError("");
    setLint(null);
    try {
      const res = await fetch(`${API_URL}/lint`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ target_id: targetId, sequence: seq }) });
      if (!res.ok) throw new Error(`Lint returned ${res.status}`);
      const data = await res.json();
      setLint(data);
      setStep(5);
    } catch (e) {
      setLintError(`Lint failed: ${e instanceof Error ? e.message : "unknown error"}. Check that the API runs on ${API_URL}.`);
    }
  }

  async function runSubmit() {
    setSubmitError("");
    try {
      const res = await fetch(`${API_URL}/submissions`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ target_id: targetId, sequence: seq, contributor: declare }) });
      if (!res.ok) throw new Error(`Submit returned ${res.status}`);
      const data = await res.json();
      setResult(data);
    } catch (e) {
      setSubmitError(`Submit failed: ${e instanceof Error ? e.message : "unknown error"}.`);
    }
  }

  function onFile(file: File | undefined) {
    if (!file) return;
    file.text().then((t) => setInput(t));
  }

  return (
    <div>
      <h1 className="font-mono text-3xl font-bold">Submit a design</h1>
      <p className="mt-2 text-slate-600">Five steps. Lint runs before submit. A fail shows the exact rule and residue.</p>
      <ol className="mt-4 flex flex-wrap gap-2 text-sm">
        {[1, 2, 3, 4, 5].map((n) => (
          <li key={n} className={`rounded-full px-3 py-1 font-bold ${step === n ? "bg-[#0F172A] text-white" : "bg-white border border-slate-300"}`}>Step {n}</li>
        ))}
      </ol>

      {step === 1 && (
        <section className="mt-6 rounded-xl border border-slate-200 bg-white p-4">
          <h2 className="font-mono font-bold">Step 1. Paste or upload a sequence</h2>
          <textarea value={input} onChange={(e) => setInput(e.target.value)} rows={6} placeholder="Paste a FASTA file or a plain sequence, 50 to 110 amino acids." className="mt-3 w-full rounded border border-slate-300 p-3 font-data text-sm" />
          <p className="mt-2 text-sm">Or upload a FASTA file: <input type="file" accept=".fasta,.fa,.txt" onChange={(e) => onFile(e.target.files?.[0])} /></p>
          <p className="mt-2 font-data text-sm">Parsed length: {seq.length} aa</p>
          <button disabled={seq.length === 0} onClick={() => setStep(2)} className="mt-3 rounded bg-[#10B981] px-4 py-2 font-bold text-white disabled:opacity-50">Next, pick a target</button>
        </section>
      )}

      {step === 2 && (
        <section className="mt-6 rounded-xl border border-slate-200 bg-white p-4">
          <h2 className="font-mono font-bold">Step 2. Pick a target</h2>
          <div className="mt-3 grid gap-3 md:grid-cols-3">
            {(targets.length ? targets : [{ target_id: "BIO-001-EGFR-D3", name: "EGFR Domain III Antagonist", area: "Oncology" }, { target_id: "BIO-002-SARSCOV2-S2", name: "Pan-Coronavirus S2 Stem-Helix Binder", area: "Virology" }, { target_id: "BIO-003-PCSK9", name: "PCSK9 LDLR-Interface Inhibitor", area: "Cardiology" }]).map((t) => (
              <button key={t.target_id} onClick={() => setTargetId(t.target_id)} className={`rounded-xl border p-4 text-left ${targetId === t.target_id ? "border-indigo-500 ring-2 ring-indigo-200" : "border-slate-300"}`}>
                <p className="font-mono text-sm font-bold">{t.target_id}</p>
                <p className="mt-1 font-bold">{t.name}</p>
                <p className="text-sm text-slate-600">{t.area}</p>
              </button>
            ))}
          </div>
          <button onClick={() => setStep(3)} className="mt-3 rounded bg-[#10B981] px-4 py-2 font-bold text-white">Next, declare how it was made</button>
        </section>
      )}

      {step === 3 && (
        <section className="mt-6 rounded-xl border border-slate-200 bg-white p-4">
          <h2 className="font-mono font-bold">Step 3. Say how it was made</h2>
          <div className="mt-3 space-y-2">
            {["human-designed", "AI-assisted", "fully AI-generated"].map((v) => (
              <label key={v} className="block"><input type="radio" name="declare" value={v} checked={declare === v} onChange={() => setDeclare(v)} /> {v}</label>
            ))}
          </div>
          <p className="mt-2 text-sm text-slate-600">This label is public. It does not change the score.</p>
          <button onClick={() => setStep(4)} className="mt-3 rounded bg-[#10B981] px-4 py-2 font-bold text-white">Next, run the lint</button>
        </section>
      )}

      {step === 4 && (
        <section className="mt-6 rounded-xl border border-slate-200 bg-white p-4">
          <h2 className="font-mono font-bold">Step 4. Live lint</h2>
          <p className="mt-2 text-sm">Target {targetId}. Sequence length {seq.length} aa. Declared {declare}.</p>
          <button onClick={runLint} className="mt-3 rounded bg-[#0F172A] px-4 py-2 font-bold text-white">Run Stage 1 lint</button>
          {lintError ? <p className="mt-3 text-sm text-red-700">{lintError}</p> : null}
        </section>
      )}

      {step === 5 && lint && (
        <section className="mt-6 rounded-xl border border-slate-200 bg-white p-4">
          <h2 className="font-mono font-bold">Step 5. Lint result, then submit</h2>
          <p className="mt-2 text-sm">Stage 1: <span className={lint.passed ? "font-bold text-emerald-600" : "font-bold text-red-600"}>{lint.passed ? "PASS" : "FAIL"}</span></p>
          {!lint.passed && (
            <ul className="mt-3 space-y-2">
              {lint.failures.map((f, i) => (
                <li key={i} className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm">
                  <p className="font-mono font-bold text-red-800">{f.code}</p>
                  <p>{f.message}</p>
                  {f.residue_indices.length > 0 ? <p className="font-data">Residues: {f.residue_indices.map((r) => r + 1).join(", ")}</p> : null}
                  {f.fix ? <p><span className="font-bold">Fix: </span>{f.fix}</p> : null}
                </li>
              ))}
            </ul>
          )}
          {lint.passed ? (
            <div className="mt-3">
              <button onClick={runSubmit} className="rounded bg-[#10B981] px-4 py-2 font-bold text-white">Submit this design</button>
              {submitError ? <p className="mt-3 text-sm text-red-700">{submitError}</p> : null}
              {result ? (
                <p className="mt-3 text-sm">Submitted. ID: <Link className="font-data text-indigo-600 underline" href={`/submissions/${result.submission_id}`}>{result.submission_id}</Link> Status: {result.status} (mock stages).</p>
              ) : null}
            </div>
          ) : (
            <p className="mt-3 text-sm">Fix the failures above, then run the lint again. Submit stays locked until Stage 1 passes.</p>
          )}
          <button onClick={() => setStep(1)} className="mt-3 rounded border border-slate-300 px-4 py-2 font-bold">Back to step 1, revise the sequence</button>
        </section>
      )}
    </div>
  );
}
