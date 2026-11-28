import Link from "next/link";
import { getSubmissions, getTargets, statusLabel } from "../lib/api";
import { SampleBadge, LiveBadge, MockBadge } from "../../components/ui";

export default async function SubmissionsPage({ searchParams }: { searchParams: { target?: string; status?: string } }) {
  const { data: subs, live } = await getSubmissions();
  const { data: targets } = await getTargets();
  const targetFilter = searchParams.target || "";
  const statusFilter = searchParams.status || "";
  const rows = subs.filter((s) => (!targetFilter || s.target_id === targetFilter) && (!statusFilter || s.status === statusFilter));
  return (
    <div>
      <h1 className="font-mono text-3xl font-bold">Submission audit table</h1>
      <p className="mt-2 text-slate-600">Every submission is public. A fail shows its exact reason. {live ? <LiveBadge /> : <SampleBadge />} {!live ? "API is down, so this table shows sample data labelled sample." : "Live data from the local API."}</p>
      <form className="mt-4 flex flex-wrap gap-3" method="get">
        <label className="text-sm">Target <select name="target" defaultValue={targetFilter} className="rounded border border-slate-300 px-2 py-1">
          <option value="">All targets</option>
          {targets.map((t) => <option key={t.target_id} value={t.target_id}>{t.target_id}</option>)}
        </select></label>
        <label className="text-sm">Status <select name="status" defaultValue={statusFilter} className="rounded border border-slate-300 px-2 py-1">
          <option value="">All statuses</option>
          <option value="stage3_mock_passed">Stage 3 mock pass</option>
          <option value="wetlab_verified">Wet-Lab Verified</option>
          <option value="wetlab_failed">Wet lab fail</option>
          <option value="stage1_failed">Stage 1 fail</option>
          <option value="stage2_mock_failed">Stage 2 mock fail</option>
          <option value="stage3_mock_failed">Stage 3 mock fail</option>
        </select></label>
        <button className="rounded bg-[#0F172A] px-3 py-1 text-sm font-bold text-white" type="submit">Filter</button>
      </form>
      <table className="mt-4 w-full overflow-hidden rounded-xl bg-white text-left text-sm">
        <thead><tr className="bg-[#0F172A] font-mono text-white"><th className="p-3">Submission</th><th className="p-3">Target</th><th className="p-3">Designer</th><th className="p-3">Status</th></tr></thead>
        <tbody>
          {rows.map((s) => (
            <tr key={s.submission_id} className="border-b border-slate-200">
              <td className="p-3 font-data"><Link className="text-indigo-600 underline" href={`/submissions/${s.submission_id}`}>{s.submission_id}</Link></td>
              <td className="p-3 font-data">{s.target_id}</td>
              <td className="p-3">{s.contributor} {!live ? <SampleBadge /> : null}</td>
              <td className="p-3">{statusLabel(s.status)} {s.stage2 || s.stage3 ? <MockBadge /> : null}</td>
            </tr>
          ))}
          {rows.length === 0 ? <tr><td className="p-3" colSpan={4}>No submissions match this filter.</td></tr> : null}
        </tbody>
      </table>
    </div>
  );
}
