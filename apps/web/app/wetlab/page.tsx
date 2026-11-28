import Link from "next/link";
import { getBatches, getWetlabResults, API_URL } from "../lib/api";
import { SampleBadge, LiveBadge } from "../../components/ui";

export default async function WetlabPage() {
  const { data: batches, live: batchesLive } = await getBatches();
  const { data: results, live: resultsLive } = await getWetlabResults();
  const live = batchesLive && resultsLive;
  return (
    <div>
      <h1 className="font-mono text-3xl font-bold">Wet lab</h1>
      <p className="mt-2 text-slate-600">
        Batches pick diverse Stage 3 mock pass designs, one per cluster. A Verified badge needs a measured Kd of at most 10 nM and a Tm of at least 65 C.
        {live ? <LiveBadge /> : <SampleBadge />} {!live ? "API is down, so this page shows sample data labelled sample. No real lab order was placed." : "Live data from the local API. Results in this build are sample data."}
      </p>

      <section className="mt-8">
        <h2 className="font-mono text-2xl font-bold">Batches</h2>
        <table className="mt-3 w-full overflow-hidden rounded-xl bg-white text-left text-sm">
          <thead><tr className="bg-[#0F172A] font-mono text-white"><th className="p-3">Batch</th><th className="p-3">Target</th><th className="p-3">Entries</th><th className="p-3">Status</th><th className="p-3">Manifest</th></tr></thead>
          <tbody>
            {batches.map((b) => (
              <tr key={b.batch_id} className="border-b border-slate-200">
                <td className="p-3 font-data">{b.batch_id} {!live ? <SampleBadge /> : null}</td>
                <td className="p-3 font-data">{b.target_id}</td>
                <td className="p-3 font-data">{b.entry_count}</td>
                <td className="p-3">{b.status}</td>
                <td className="p-3">
                  <a className="text-indigo-600 underline" href={`${API_URL}/wetlab/batches/${b.batch_id}/manifest?format=csv`}>CSV</a>{" "}
                  <a className="text-indigo-600 underline" href={`${API_URL}/wetlab/batches/${b.batch_id}/manifest?format=json`}>JSON</a>
                </td>
              </tr>
            ))}
            {batches.length === 0 ? <tr><td className="p-3" colSpan={5}>No batches yet. Build one from Stage 3 mock pass designs.</td></tr> : null}
          </tbody>
        </table>
      </section>

      <section className="mt-10">
        <h2 className="font-mono text-2xl font-bold">Wet lab results</h2>
        <table className="mt-3 w-full overflow-hidden rounded-xl bg-white text-left text-sm">
          <thead><tr className="bg-[#0F172A] font-mono text-white"><th className="p-3">Submission</th><th className="p-3">Method</th><th className="p-3">Kd</th><th className="p-3">Tm</th><th className="p-3">Result</th></tr></thead>
          <tbody>
            {results.map((r) => {
              const verified = r.kd_nM <= 10 && r.tm_c >= 65;
              return (
                <tr key={r.result_id} className="border-b border-slate-200">
                  <td className="p-3 font-data"><Link className="text-indigo-600 underline" href={`/submissions/${r.submission_id}`}>{r.submission_id}</Link> {r.source === "sample" ? <SampleBadge /> : null}</td>
                  <td className="p-3">{r.method} at {r.lab}</td>
                  <td className="p-3 font-data">{r.kd_nM} nM</td>
                  <td className="p-3 font-data">{r.tm_c} C</td>
                  <td className="p-3">{verified ? <span className="font-bold text-emerald-600">Wet-Lab Verified (sample)</span> : <span className="font-bold text-red-600">Wet lab fail</span>}</td>
                </tr>
              );
            })}
            {results.length === 0 ? <tr><td className="p-3" colSpan={5}>No wet lab results yet.</td></tr> : null}
          </tbody>
        </table>
      </section>
    </div>
  );
}
