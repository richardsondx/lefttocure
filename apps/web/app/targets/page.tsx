import Link from "next/link";
import { getTargets } from "../lib/api";
import { SampleBadge, LiveBadge } from "../../components/ui";

export default async function TargetsPage() {
  const { data: targets, live } = await getTargets();
  return (
    <div>
      <h1 className="font-mono text-3xl font-bold">Open target registry</h1>
      <p className="mt-2 text-slate-600">Three targets at launch. Each contract is hashed. {live ? <LiveBadge /> : <SampleBadge />} {!live ? "API is down, so this page shows sample data labelled sample." : "Live data from the local API."}</p>
      <div className="mt-6 space-y-4">
        {targets.map((t) => (
          <article key={t.target_id} className="rounded-xl border border-slate-200 bg-white p-5">
            <h2 className="font-mono text-xl font-bold"><Link className="text-indigo-600 underline" href={`/targets/${t.target_id}`}>{t.target_id}</Link></h2>
            <p className="mt-1 font-bold">{t.name}</p>
            <p className="mt-1 text-sm text-slate-600">{t.area}. PDB {t.pdb_id}. Contract hash: <span className="font-data break-all">{t.contract_hash}</span></p>
            <p className="mt-1 text-sm">Hotspots: {t.epitope_hotspots.join(", ")}{t.hotspot_status === "provisional" ? " (provisional)" : ""}</p>
            <p className="mt-1 font-data text-sm">Length {String(t.constraints.min_length)} to {String(t.constraints.max_length)}. Kd goal under {String(t.wetlab_goal.kd_nM_max)} nM, Tm over {String(t.wetlab_goal.tm_c_min)} C.</p>
          </article>
        ))}
      </div>
    </div>
  );
}
