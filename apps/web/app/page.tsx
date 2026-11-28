import Link from "next/link";
import { getTargets, getSubmissions, rankSubmissions, statusLabel } from "./lib/api";
import { PipelineStrip, MockBadge, SampleBadge, LiveBadge } from "../components/ui";

export default async function Home() {
  const { data: targets, live: targetsLive } = await getTargets();
  const { data: submissions, live: subsLive } = await getSubmissions();
  const live = targetsLive && subsLive;
  const ranked = rankSubmissions(submissions).slice(0, 5);
  const counts = {
    stage1: submissions.filter((s) => s.status === "stage1_failed").length,
    stage2: submissions.filter((s) => s.status === "stage2_mock_failed").length,
    stage3: submissions.filter((s) => s.status.startsWith("stage3_mock")).length,
    wetlab: submissions.filter((s) => s.status === "wetlab_verified").length,
  };
  return (
    <div>
      <section>
        <span className="inline-block rounded-full bg-emerald-100 px-3 py-1 text-sm font-bold text-emerald-800">Open source, proof first</span>
        <h1 className="mt-3 font-mono text-4xl font-bold leading-tight md:text-5xl">Design proteins.<br />Prove they work.</h1>
        <p className="mt-3 max-w-2xl text-lg text-slate-600">Submit a mini-protein binder. Watch it pass or fail in the open. Only wet lab results earn a verified badge.</p>
        <p className="mt-2 text-sm">{live ? <LiveBadge /> : <SampleBadge />} {live ? "Live data from the local API." : "API is down, so this page shows sample data labelled sample."}</p>
        <div className="mt-4 flex flex-wrap gap-3">
          <Link href="/submit" className="rounded-lg bg-[#10B981] px-4 py-3 font-bold text-white">Start a design</Link>
          <Link href="/#proof" className="rounded-lg border border-slate-300 bg-white px-4 py-3 font-bold">See how proof works</Link>
        </div>
        <div className="mt-4 rounded-xl border border-slate-200 bg-white p-4 font-data text-sm break-all">
          <span className="text-slate-500">Example sequence, 60 aa: </span>
          AEKQSTDQGSAEKLQSTVIGAEKQSTDQGSAEKLQSTVIGAEKQSTDQGSAEKLQSTVIG
          <br /><span className="text-indigo-600">Sequence to fold to Kd. Mock preview only.</span>
        </div>
      </section>

      <PipelineStrip counts={counts} />

      <section id="leaderboard" className="mt-10">
        <h2 className="font-mono text-2xl font-bold">Live leaderboard</h2>
        <p className="mt-1 text-sm text-slate-600">Ranked by stage reached. No row is verified until wet lab results arrive. Stage 2 and 3 are mock.</p>
        <table className="mt-3 w-full overflow-hidden rounded-xl bg-white text-left text-sm">
          <thead><tr className="bg-[#0F172A] font-mono text-white"><th className="p-3">Rank</th><th className="p-3">Designer</th><th className="p-3">Target</th><th className="p-3">Status</th><th className="p-3">Wet lab</th></tr></thead>
          <tbody>
            {ranked.map((s, i) => (
              <tr key={s.submission_id} className="border-b border-slate-200">
                <td className="p-3 font-data">{i + 1}</td>
                <td className="p-3">{s.contributor} {!live ? <SampleBadge /> : null}</td>
                <td className="p-3 font-data">{s.target_id}</td>
                <td className="p-3"><Link className="text-indigo-600 underline" href={`/submissions/${s.submission_id}`}>{statusLabel(s.status)}</Link> {s.stage2 || s.stage3 ? <MockBadge /> : null}</td>
                <td className="p-3">{s.status === "wetlab_verified" && s.wetlab ? <span className="font-bold text-emerald-600">Verified, Kd {s.wetlab.kd_nM} nM {s.wetlab.source === "sample" ? "(sample)" : ""}</span> : "Not yet"}</td>
              </tr>
            ))}
            {ranked.length === 0 ? <tr><td className="p-3" colSpan={5}>No submissions yet. Be the first to submit.</td></tr> : null}
          </tbody>
        </table>
      </section>

      <section id="proof" className="mt-10">
        <h2 className="font-mono text-2xl font-bold">How proof works</h2>
        <p className="mt-1 text-sm text-slate-600">Four stages. Each stage is public. A fail stops the run and shows the exact reason.</p>
      </section>

      <section className="mt-10">
        <h2 className="font-mono text-2xl font-bold">Open targets</h2>
        <div className="mt-3 grid gap-3 md:grid-cols-3">
          {targets.map((t) => (
            <Link key={t.target_id} href={`/targets/${t.target_id}`} className="rounded-xl border border-slate-200 bg-white p-4 hover:border-indigo-500">
              <h3 className="font-mono font-bold">{t.target_id}</h3>
              <p className="mt-1 font-bold">{t.name}</p>
              <p className="mt-1 text-sm text-slate-600">{t.area}. PDB {t.pdb_id}. {t.epitope_hotspots.length} hotspots{t.hotspot_status === "provisional" ? ", provisional" : ""}.</p>
              <p className="mt-1 font-data text-sm">Length {String(t.constraints.min_length)} to {String(t.constraints.max_length)}. Wet lab goal Kd under {String(t.wetlab_goal.kd_nM_max)} nM.</p>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
