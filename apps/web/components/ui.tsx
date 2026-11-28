import Link from "next/link";

export function Nav() {
  return (
    <header className="bg-[#0F172A] text-white">
      <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-5 py-4">
        <Link href="/" className="font-mono text-xl font-bold">ltc<span className="text-[#10B981]">.</span></Link>
        <nav className="flex flex-wrap gap-4 text-sm">
          <Link className="text-slate-300 hover:text-white" href="/targets">Targets</Link>
          <Link className="text-slate-300 hover:text-white" href="/submissions">Submissions</Link>
          <Link className="text-slate-300 hover:text-white" href="/wetlab">Wet lab</Link>
          <Link className="text-slate-300 hover:text-white" href="/submit">Submit</Link>
          <Link className="text-slate-300 hover:text-white" href="/#proof">How proof works</Link>
        </nav>
      </div>
    </header>
  );
}

export function Footer() {
  return (
    <footer className="border-t border-slate-200 px-5 py-6 text-center text-sm text-slate-500">
      <p>LeftToCure is open source. Proof first. No verified badge until wet lab results arrive.</p>
      <p className="mt-1">Stage 2 and Stage 3 results in this build are mock. Every mock result is labelled mock.</p>
    </footer>
  );
}

export function MockBadge() {
  return <span className="rounded bg-amber-100 px-2 py-0.5 text-xs font-bold text-amber-800">Mock</span>;
}

export function SampleBadge() {
  return <span className="rounded bg-amber-100 px-2 py-0.5 text-xs font-bold text-amber-800">Sample</span>;
}

export function LiveBadge() {
  return <span className="rounded bg-emerald-100 px-2 py-0.5 text-xs font-bold text-emerald-800">Live API</span>;
}

export function PassBadge({ label }: { label: string }) {
  return <span className="font-bold text-emerald-600">{label}</span>;
}

export function FailBadge({ label }: { label: string }) {
  return <span className="font-bold text-red-600">{label}</span>;
}

export function PipelineStrip({ counts }: { counts?: { stage1: number; stage2: number; stage3: number; wetlab: number } }) {
  const steps = [
    { name: "Stage 1, lint", time: "Under 1 second", note: "Length, charge, GRAVY, motifs, duplicates." },
    { name: "Stage 2, mock fold", time: "2 to 5 min in production", note: "Co-fold confidence and epitope lock.", mock: true },
    { name: "Stage 3, mock physics", time: "1 to 4 hours in production", note: "Energy, surface area, and MD drift.", mock: true },
    { name: "Stage 4, wet lab", time: "Phase 5 only", note: "Real Kd, kon, koff, and Tm from a cloud lab." },
  ];
  return (
    <section aria-label="Pipeline" className="mt-8 grid gap-3 md:grid-cols-4">
      {steps.map((s, i) => (
        <div key={s.name} className="rounded-xl border border-slate-200 bg-white p-4">
          <p className="font-mono text-sm font-bold">{i + 1}. {s.name} {s.mock ? <MockBadge /> : null}</p>
          <p className="mt-1 text-sm text-slate-600">{s.time}</p>
          <p className="mt-1 text-sm">{s.note}</p>
          {counts && i === 0 ? <p className="mt-2 font-data text-sm">In stage: {counts.stage1}</p> : null}
          {counts && i === 1 ? <p className="mt-2 font-data text-sm">In stage: {counts.stage2}</p> : null}
          {counts && i === 2 ? <p className="mt-2 font-data text-sm">In stage: {counts.stage3}</p> : null}
          {counts && i === 3 ? <p className="mt-2 font-data text-sm">In stage: {counts.wetlab}</p> : null}
        </div>
      ))}
    </section>
  );
}
