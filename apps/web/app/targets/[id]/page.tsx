import Link from "next/link";
import { notFound } from "next/navigation";
import { getTarget, getSubmissions } from "../../lib/api";
import { SampleBadge, LiveBadge, MockBadge } from "../../../components/ui";
import { ContactDiagram, MolViewer } from "../../../components/viewer";

export default async function TargetDetail({ params }: { params: { id: string } }) {
  const { data: target, live } = await getTarget(params.id);
  if (!target) notFound();
  const { data: subs } = await getSubmissions();
  const mine = subs.filter((s) => s.target_id === target.target_id);
  return (
    <div>
      <p className="text-sm"><Link className="text-indigo-600 underline" href="/targets">Targets</Link> / {target.target_id}</p>
      <h1 className="mt-2 font-mono text-3xl font-bold">{target.name}</h1>
      <p className="mt-2 text-slate-600">{target.area}. PDB {target.pdb_id}. {live ? <LiveBadge /> : <SampleBadge />} {!live ? "API is down, so this page shows sample data labelled sample." : "Live data from the local API."}</p>
      <div className="mt-6 grid gap-4 md:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <h2 className="font-mono font-bold">Thresholds</h2>
          <dl className="mt-2 space-y-1 font-data text-sm">
            <div className="flex justify-between"><dt>Length</dt><dd>{String(target.constraints.min_length)} to {String(target.constraints.max_length)} aa</dd></div>
            <div className="flex justify-between"><dt>Min pLDDT</dt><dd>{String(target.constraints.min_plddt)}</dd></div>
            <div className="flex justify-between"><dt>Min ipTM</dt><dd>{String(target.constraints.min_iptm)}</dd></div>
            <div className="flex justify-between"><dt>Max Rosetta ddG</dt><dd>{String(target.constraints.max_rosetta_ddg_kcal)} kcal/mol</dd></div>
            <div className="flex justify-between"><dt>Min buried SASA</dt><dd>{String(target.constraints.min_delta_sasa_a2)} A2</dd></div>
            <div className="flex justify-between"><dt>Min interface H-bonds</dt><dd>{String(target.constraints.min_interface_hbonds)}</dd></div>
            <div className="flex justify-between"><dt>Max BUNS</dt><dd>{String(target.constraints.max_buns)}</dd></div>
            <div className="flex justify-between"><dt>Max MD RMSD, 20 ns</dt><dd>{String(target.constraints.max_md_rmsd_20ns_angstrom)} A</dd></div>
            <div className="flex justify-between"><dt>Wet lab goal</dt><dd>Kd under {String(target.wetlab_goal.kd_nM_max)} nM, Tm over {String(target.wetlab_goal.tm_c_min)} C</dd></div>
          </dl>
          <p className="mt-3 text-sm">Contract hash: <span className="font-data break-all">{target.contract_hash}</span></p>
          <p className="mt-2"><Link href="/submit" className="rounded-lg bg-[#10B981] px-4 py-2 font-bold text-white">Submit a design for this target</Link></p>
        </div>
        <div className="space-y-4">
          <MolViewer pdbId={target.pdb_id} targetId={target.target_id} />
          <ContactDiagram hotspots={target.epitope_hotspots} targetId={target.target_id} pdbId={target.pdb_id} />
        </div>
      </div>
      <section className="mt-8">
        <h2 className="font-mono text-xl font-bold">Submissions for this target ({mine.length})</h2>
        {mine.length === 0 ? <p className="mt-2 text-sm">No submissions yet for this target.</p> : (
          <ul className="mt-3 space-y-2">
            {mine.map((s) => (
              <li key={s.submission_id} className="rounded-lg border border-slate-200 bg-white p-3 text-sm">
                <Link className="font-data text-indigo-600 underline" href={`/submissions/${s.submission_id}`}>{s.submission_id}</Link> {s.contributor} {s.status} {s.stage2 || s.stage3 ? <MockBadge /> : null}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
