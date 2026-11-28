import type { Failure, StageResult } from "../app/lib/api";
import { barWidth } from "../app/lib/api";
import { MockBadge } from "./ui";

export function FailureList({ failures }: { failures: Failure[] }) {
  if (!failures || failures.length === 0) return <p className="text-sm text-emerald-700">No failures. Stage 1 passed.</p>;
  return (
    <ul className="space-y-3">
      {failures.map((f, i) => (
        <li key={`${f.code}-${i}`} className="rounded-lg border border-red-200 bg-red-50 p-3">
          <p className="font-mono text-sm font-bold text-red-800">{f.code}</p>
          <p className="mt-1 text-sm">{f.message}</p>
          {f.residue_indices && f.residue_indices.length > 0 ? (
            <p className="mt-1 font-data text-sm">Residues: {f.residue_indices.map((r) => r + 1).join(", ")}</p>
          ) : null}
          {f.fix ? <p className="mt-1 text-sm"><span className="font-bold">Fix: </span>{f.fix}</p> : null}
        </li>
      ))}
    </ul>
  );
}

function Bar({ label, value, max, unit }: { label: string; value: number; max: number; unit: string }) {
  return (
    <div className="mb-3">
      <div className="flex justify-between font-data text-sm"><span>{label}</span><span>{value} {unit}</span></div>
      <svg width="100%" height="14" aria-label={`${label} ${value} ${unit}`}>
        <rect x="0" y="0" width="100%" height="14" rx="4" fill="#E2E8F0" />
        <rect x="0" y="0" width={`${barWidth(Math.abs(value), max)}%`} height="14" rx="4" fill="#6366F1" />
      </svg>
    </div>
  );
}

export function MetricPlots({ stage2, stage3 }: { stage2: StageResult; stage3: StageResult }) {
  const s2 = stage2?.metrics || {};
  const s3 = stage3?.metrics || {};
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <div className="rounded-xl border border-slate-200 bg-white p-4">
        <h3 className="font-mono font-bold">Stage 2, co-fold <MockBadge /></h3>
        <p className="mt-1 text-xs text-slate-500">Mock values. They are placeholders, not model output.</p>
        <div className="mt-3">
          <Bar label="pLDDT" value={Number(s2.plddt || 0)} max={100} unit="" />
          <Bar label="ipTM" value={Number(s2.iptm || 0)} max={1} unit="" />
          <Bar label="pAE, angstrom" value={Number(s2.pae_interaction_angstrom || 0)} max={10} unit="A" />
          <Bar label="RMSD, angstrom" value={Number(s2.sc_rmsd_angstrom || 0)} max={5} unit="A" />
        </div>
      </div>
      <div className="rounded-xl border border-slate-200 bg-white p-4">
        <h3 className="font-mono font-bold">Stage 3, physics <MockBadge /></h3>
        <p className="mt-1 text-xs text-slate-500">Mock values. They are placeholders, not physics output.</p>
        <div className="mt-3">
          <Bar label="Rosetta ddG" value={Number(s3.rosetta_ddg_kcal_per_mol || 0)} max={25} unit="kcal/mol" />
          <Bar label="Buried SASA" value={Number(s3.delta_sasa_a2 || 0)} max={2500} unit="A2" />
          <Bar label="Interface H-bonds" value={Number(s3.interface_hbonds || 0)} max={15} unit="" />
          <Bar label="MD RMSD, 20 ns" value={Number(s3.md_rmsd_20ns_angstrom || 0)} max={5} unit="A" />
        </div>
      </div>
    </div>
  );
}
