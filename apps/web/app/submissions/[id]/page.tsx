import Link from "next/link";
import { notFound } from "next/navigation";
import { getSubmission, getTarget, statusLabel } from "../../lib/api";
import { SampleBadge, LiveBadge, MockBadge } from "../../../components/ui";
import { FailureList, MetricPlots } from "../../../components/inspector";
import { ContactDiagram, MolViewer } from "../../../components/viewer";

export default async function SubmissionDetail({ params }: { params: { id: string } }) {
  const { data: sub, live } = await getSubmission(params.id);
  if (!sub) notFound();
  const { data: target } = await getTarget(sub.target_id);
  return (
    <div>
      <p className="text-sm"><Link className="text-indigo-600 underline" href="/submissions">Submissions</Link> / {sub.submission_id}</p>
      <h1 className="mt-2 font-mono text-2xl font-bold break-all">{sub.submission_id}</h1>
      <p className="mt-2 text-slate-600">Target {sub.target_id}. Designer {sub.contributor}. Status: <span className="font-bold">{statusLabel(sub.status)}</span> {sub.stage2 || sub.stage3 ? <MockBadge /> : null} {live ? <LiveBadge /> : <SampleBadge />} {!live ? "Sample data." : "Live data from the local API."}</p>
      <p className="mt-1 text-sm">No verified badge. Wet lab result: Not yet.</p>

      <section className="mt-6 rounded-xl border border-slate-200 bg-white p-4">
        <h2 className="font-mono font-bold">Sequence</h2>
        <p className="mt-2 break-all font-data text-sm">{sub.sequence || "(sequence not stored in this row)"}</p>
        <p className="mt-1 text-sm text-slate-500">Length: {String(sub.stage1.metrics.length || "")} aa</p>
      </section>

      <section className="mt-6">
        <h2 className="font-mono text-xl font-bold">Stage 1, lint</h2>
        <div className="mt-3 grid gap-3 md:grid-cols-4">
          <div className="rounded-xl border border-slate-200 bg-white p-3"><p className="text-sm text-slate-500">GRAVY</p><p className="font-data font-bold">{String(sub.stage1.metrics.gravy ?? "")}</p></div>
          <div className="rounded-xl border border-slate-200 bg-white p-3"><p className="text-sm text-slate-500">Net charge, pH 7.4</p><p className="font-data font-bold">{String(sub.stage1.metrics.net_charge_ph74 ?? "")}</p></div>
          <div className="rounded-xl border border-slate-200 bg-white p-3"><p className="text-sm text-slate-500">Aggregation risk</p><p className="font-data font-bold">{String(sub.stage1.metrics.aggregation_risk ?? "")}</p></div>
          <div className="rounded-xl border border-slate-200 bg-white p-3"><p className="text-sm text-slate-500">Complexity</p><p className="font-data font-bold">{String(sub.stage1.metrics.shannon_complexity_bits ?? "")}</p></div>
        </div>
        <div className="mt-4"><FailureList failures={sub.stage1.failures} /></div>
      </section>

      <section className="mt-6">
        <h2 className="font-mono text-xl font-bold">Stages 2 and 3 <MockBadge /></h2>
        <p className="mt-1 text-sm text-slate-600">Mock values. They are placeholders, not model or physics output.</p>
        <div className="mt-3"><MetricPlots stage2={sub.stage2} stage3={sub.stage3} /></div>
        <div className="mt-3 space-y-1 font-data text-sm">
          <p>Stage 2 passed: {String(sub.stage2?.passed ?? "not run")}. Mock: {String(sub.stage2?.mock ?? "not run")}. Worker digest: <span className="break-all">{sub.stage2?.worker_digest || "none"}</span></p>
          <p>Stage 3 passed: {String(sub.stage3?.passed ?? "not run")}. Mock: {String(sub.stage3?.mock ?? "not run")}. Worker digest: <span className="break-all">{sub.stage3?.worker_digest || "none"}</span></p>
          <p>Job log: {sub.job_log.map((j) => `${j.queue} / ${j.stage} / ${j.mode}`).join(", ")}</p>
        </div>
      </section>

      {target ? (
        <section className="mt-6 grid gap-4 md:grid-cols-2">
          <MolViewer pdbId={target.pdb_id} targetId={target.target_id} />
          <ContactDiagram hotspots={target.epitope_hotspots} targetId={target.target_id} pdbId={target.pdb_id} />
        </section>
      ) : null}
    </div>
  );
}
