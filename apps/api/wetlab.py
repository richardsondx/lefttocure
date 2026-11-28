"""Wet lab batch manager for LeftToCure, Phase 5. Pure Python, no network.

Covers diversity clustering, codon optimization, edit distance, and
manifest building. The API in apps/api/main.py stores the results.
Every wet lab result in this build is sample data. No result here is
a real lab result. A submission earns Wet-Lab Verified only when a
measured kd_nM is at most 10 and a measured tm_c is at least 65.
"""

CODON_TABLE = {
    "A": "GCT", "R": "CGT", "N": "AAT", "D": "GAT", "C": "TGT",
    "E": "GAA", "Q": "CAA", "G": "GGT", "H": "CAT", "I": "ATT",
    "L": "CTG", "K": "AAA", "M": "ATG", "F": "TTT", "P": "CCG",
    "S": "TCT", "T": "ACT", "W": "TGG", "Y": "TAT", "V": "GTT",
}

STOP_CODON = "TAA"
MAX_IDENTITY = 0.85
WETLAB_KD_MAX_NM = 10.0
WETLAB_TM_MIN_C = 65.0


def codon_optimize(sequence):
    """Map each amino acid to one E. coli codon, then add a stop codon."""
    seq = (sequence or "").strip().upper()
    return "".join(CODON_TABLE[aa] for aa in seq) + STOP_CODON


def edit_distance(a, b):
    """Levenshtein distance between two sequences, by dynamic programming."""
    a = a or ""
    b = b or ""
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        cur = [i]
        for j, cb in enumerate(b, start=1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (0 if ca == cb else 1)))
        prev = cur
    return prev[len(b)]


def sequence_identity(a, b):
    """Fractional identity, 0 to 1. Positional for equal length."""
    if not a or not b:
        return 0.0
    if len(a) == len(b):
        matches = sum(1 for x, y in zip(a, b) if x == y)
        return matches / len(a)
    longer = max(len(a), len(b))
    return 1.0 - edit_distance(a, b) / longer


def cluster_select(candidates, max_identity=MAX_IDENTITY):
    """Pick at most one design per cluster above max_identity.

    Candidates arrive ranked best first, by ddG then ipTM. Walk the
    ranked list and keep a candidate only when its identity to every
    kept candidate is at or below max_identity. Returns the kept list.
    """
    ranked = sorted(
        candidates,
        key=lambda c: (c.get("ddg", 0.0), -(c.get("iptm", 0.0))),
    )
    kept = []
    for cand in ranked:
        seq = cand.get("sequence", "")
        if all(sequence_identity(seq, k.get("sequence", "")) <= max_identity for k in kept):
            kept.append(cand)
    return kept


def build_manifest(batch_id, target_id, entries):
    """Build a batch manifest dict and its CSV text.

    Entries are the kept candidates in rank order. Each entry gains
    a rank and a codon optimized DNA string.
    """
    rows = []
    for i, entry in enumerate(entries, start=1):
        rows.append({
            "rank": i,
            "submission_id": entry["submission_id"],
            "target_id": target_id,
            "sequence": entry["sequence"],
            "dna": codon_optimize(entry["sequence"]),
            "rosetta_ddg_kcal_per_mol": entry.get("ddg"),
            "iptm": entry.get("iptm"),
        })
    lines = ["rank,submission_id,target_id,sequence,dna,rosetta_ddg_kcal_per_mol,iptm"]
    for r in rows:
        lines.append(
            f"{r['rank']},{r['submission_id']},{r['target_id']},"
            f"{r['sequence']},{r['dna']},{r['rosetta_ddg_kcal_per_mol']},{r['iptm']}"
        )
    manifest = {
        "batch_id": batch_id,
        "target_id": target_id,
        "entry_count": len(rows),
        "source": "sample",
        "note": "Sample manifest. No real lab order was placed.",
        "entries": rows,
    }
    return manifest, "\n".join(lines) + "\n"


def meets_wetlab_goal(kd_nm, tm_c):
    """True only when measured Kd is at most 10 nM and Tm is at least 65 C."""
    return kd_nm <= WETLAB_KD_MAX_NM and tm_c >= WETLAB_TM_MIN_C
