"use client";

import { useEffect, useState } from "react";

type Props = { hotspots: string[]; targetId: string; pdbId: string };

export function ContactDiagram({ hotspots, targetId, pdbId }: Props) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4">
      <h3 className="font-mono font-bold">Epitope contact diagram</h3>
      <p className="mt-1 text-sm text-slate-600">2D diagram. No structure file is loaded yet, so this is not a 3D view.</p>
      <svg viewBox="0 0 400 160" className="mt-3 w-full" role="img" aria-label="Epitope hotspot contact diagram">
        <rect x="20" y="40" width="160" height="80" rx="12" fill="#0F172A" />
        <text x="100" y="85" fill="#fff" textAnchor="middle" fontSize="13" fontFamily="monospace">Target {pdbId}</text>
        <rect x="240" y="40" width="140" height="80" rx="12" fill="#10B981" />
        <text x="310" y="85" fill="#fff" textAnchor="middle" fontSize="13" fontFamily="monospace">Binder</text>
        {hotspots.slice(0, 5).map((h, i) => (
          <g key={h}>
            <line x1="180" y1={55 + i * 12} x2="240" y2={55 + i * 12} stroke="#6366F1" strokeWidth="2" />
            <circle cx="180" cy={55 + i * 12} r="4" fill="#F59E0B" />
            <text x="185" y={50 + i * 12} fontSize="10" fontFamily="monospace" fill="#0F172A">{h}</text>
          </g>
        ))}
      </svg>
      <ul className="mt-2 flex flex-wrap gap-2">
        {hotspots.map((h) => (
          <li key={h} className="rounded bg-amber-100 px-2 py-1 font-data text-xs font-bold text-amber-800">{h}</li>
        ))}
      </ul>
      <p className="mt-2 text-xs text-slate-500">Target {targetId}. Hotspots must sit within 4.5 angstroms of the binder.</p>
    </div>
  );
}

export function MolViewer({ pdbId, targetId }: { pdbId: string; targetId: string }) {
  const [state, setState] = useState<"loading" | "unavailable">("unavailable");
  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const molName = "molstar";
        const mol = await import(/* webpackIgnore: true */ molName);
        if (!alive) return;
        if (!mol) setState("unavailable");
        else setState("unavailable");
      } catch {
        if (alive) setState("unavailable");
      }
    })();
    return () => { alive = false; };
  }, []);
  if (state === "loading") {
    return <div className="rounded-xl border border-slate-200 bg-white p-4"><p className="text-sm">Loading 3D viewer.</p></div>;
  }
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4">
      <h3 className="font-mono font-bold">3D structure viewer</h3>
      <p className="mt-1 text-sm">Mol* is not loaded. No PDB file is present for {targetId} ({pdbId}) in this build, so no 3D structure is shown.</p>
      <p className="mt-1 text-sm text-slate-600">The contact diagram below shows the epitope hotspots instead. Fetch the PDB file in a later phase to turn on the 3D view.</p>
    </div>
  );
}
