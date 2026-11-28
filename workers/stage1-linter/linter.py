"""Stage 1 linter for LeftToCure. Pure Python, no network, deterministic.

Checks a candidate binder sequence against a target contract.
Returns structured failures with residue indices, never a bare fail.
All thresholds come from the contract dict passed in, so a contract
change is a data change, not a code change.
"""
import math
import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher

AA20 = set("ACDEFGHIKLMNPQRSTVWY")

RESIDUE_MASS = {
    "A": 71.08, "R": 156.19, "N": 114.10, "D": 115.09, "C": 103.14,
    "E": 129.12, "Q": 128.13, "G": 57.05, "H": 137.14, "I": 113.16,
    "L": 113.16, "K": 128.17, "M": 131.20, "F": 147.18, "P": 97.12,
    "S": 87.08, "T": 101.11, "W": 186.21, "Y": 163.18, "V": 99.14,
}

GRAVY = {
    "A": 1.8, "R": -4.5, "N": -3.5, "D": -3.5, "C": 2.5, "E": -3.5,
    "Q": -3.5, "G": -0.4, "H": -3.2, "I": 4.5, "L": 3.8, "K": -3.9,
    "M": 1.9, "F": 2.8, "P": -1.6, "S": -0.8, "T": -0.7, "W": -0.9,
    "Y": -1.3, "V": 4.2,
}

# pKa values used for the Henderson-Hasselbalch charge at pH 7.4.
PKA_POS = {"K": 10.53, "R": 12.48, "H": 6.0, "NTERM": 9.69}
PKA_NEG = {"D": 3.86, "E": 4.25, "C": 8.33, "Y": 10.07, "CTERM": 2.34}

DEFAULTS = {
    "min_length": 50,
    "max_length": 110,
    "gravy_range": [-0.95, 0.05],
    "max_charge_abs_ph74": 8.0,
    "max_agg_risk": 38.0,
    "min_complexity": 2.5,
    "forbidden_motifs": [r"N[^P][ST]", "C"],
    "max_identity": 0.85,
}


def molecular_weight(seq):
    """Sum of residue masses plus water, in daltons."""
    return sum(RESIDUE_MASS[aa] for aa in seq) + 18.015


def net_charge(seq, ph=7.4):
    """Net charge at a given pH by Henderson-Hasselbalch."""
    charge = 0.0
    charge += 1.0 / (1.0 + 10.0 ** (ph - PKA_POS["NTERM"]))
    charge -= 1.0 / (1.0 + 10.0 ** (PKA_NEG["CTERM"] - ph))
    for aa in seq:
        if aa in PKA_POS:
            charge += 1.0 / (1.0 + 10.0 ** (ph - PKA_POS[aa]))
        if aa in PKA_NEG:
            charge -= 1.0 / (1.0 + 10.0 ** (PKA_NEG[aa] - ph))
    return charge


def gravy(seq):
    """Mean Kyte-Doolittle hydropathy."""
    return sum(GRAVY[aa] for aa in seq) / len(seq)


def aggregation_risk(seq, window=5, cutoff=1.5):
    """Percent of 5-residue windows with mean GRAVY at or above 1.5.

    Returns 0.0 for a sequence shorter than the window.
    Also returns the worst window start indices for structured feedback.
    """
    if len(seq) < window:
        return 0.0, []
    bad = []
    for i in range(len(seq) - window + 1):
        mean = sum(GRAVY[aa] for aa in seq[i:i + window]) / window
        if mean >= cutoff:
            bad.append(i)
    risk = 100.0 * len(bad) / (len(seq) - window + 1)
    return risk, bad


def shannon_complexity(seq):
    """Shannon entropy in bits over the 20 amino acids."""
    if not seq:
        return 0.0
    total = 0.0
    for aa in set(seq):
        p = seq.count(aa) / len(seq)
        total -= p * math.log2(p)
    return total


def sequence_identity(a, b):
    """Fractional identity, 0 to 1. Positional for equal length, else ratio."""
    if not a or not b:
        return 0.0
    if len(a) == len(b):
        matches = sum(1 for x, y in zip(a, b) if x == y)
        return matches / len(a)
    return SequenceMatcher(None, a, b).ratio()


def find_motifs(seq, patterns):
    """Return a list of (pattern, start_index_0_based) for each match."""
    hits = []
    for pat in patterns:
        for m in re.finditer(pat, seq):
            hits.append((pat, m.start()))
    return hits


FIXES = {
    "BAD_ALPHABET": "Remove every letter outside the 20 standard amino acids, or replace it with a standard residue.",
    "BAD_LENGTH": "Add residues to reach 50, or remove residues to reach 110.",
    "GRAVY_OUT_OF_RANGE": "When GRAVY is high, replace hydrophobic residues with polar residues such as S, Q, or E. When GRAVY is low, do the reverse.",
    "CHARGE_TOO_HIGH": "Replace some charged residues K, R, D, or E with neutral residues such as S, Q, or A.",
    "AGGREGATION_RISK_HIGH": "Break the hydrophobic window at the listed residues with a polar residue such as S or Q.",
    "LOW_COMPLEXITY": "Use more different amino acids across the sequence.",
    "FORBIDDEN_MOTIF": "Replace the cysteine with serine, or change the motif so the residue after N is P, or the third residue is not S or T.",
    "DUPLICATE_TOO_SIMILAR": "Change at least 15 percent of residues so the design differs from the earlier submission.",
}


@dataclass
class LintResult:
    passed: bool
    sequence: str
    metrics: dict = field(default_factory=dict)
    failures: list = field(default_factory=list)

    def fail(self, code, message, indices=None, detail=None):
        item = {"code": code, "message": message, "residue_indices": list(indices or []), "fix": FIXES.get(code, "Change the sequence and run the linter again.")}
        if detail is not None:
            item["detail"] = detail
        self.failures.append(item)


def lint_sequence(seq, contract=None, prior_sequences=None):
    """Lint one sequence. contract is a dict with constraints, prior_sequences is a list of earlier sequences for this target."""
    cfg = dict(DEFAULTS)
    if contract:
        cons = contract.get("constraints", contract)
        for key in ("min_length", "max_length", "max_charge_abs_ph74", "max_agg_risk", "min_complexity", "max_identity"):
            if key in cons:
                cfg[key] = cons[key]
        if "gravy_range" in cons:
            cfg["gravy_range"] = cons["gravy_range"]
        if "forbidden_motifs" in cons:
            cfg["forbidden_motifs"] = cons["forbidden_motifs"]
    seq = (seq or "").strip().upper()
    result = LintResult(passed=True, sequence=seq)
    prior_sequences = prior_sequences or []

    # Alphabet first, so later maths never runs on bad input.
    bad_idx = [i for i, aa in enumerate(seq) if aa not in AA20]
    if bad_idx:
        result.fail("BAD_ALPHABET", "Sequence uses letters outside the 20 standard amino acids.", bad_idx, {"bad_letters": sorted({seq[i] for i in bad_idx})})
    if not (cfg["min_length"] <= len(seq) <= cfg["max_length"]):
        result.fail("BAD_LENGTH", f"Length {len(seq)} is outside {cfg['min_length']} to {cfg['max_length']}.", [], {"length": len(seq)})
    if result.failures:
        result.passed = False
        result.metrics = {"length": len(seq)}
        return result

    mw = molecular_weight(seq)
    charge = net_charge(seq)
    gv = gravy(seq)
    agg, agg_windows = aggregation_risk(seq)
    comp = shannon_complexity(seq)
    motifs = find_motifs(seq, cfg["forbidden_motifs"])
    result.metrics = {
        "length": len(seq),
        "molecular_weight_da": round(mw, 2),
        "net_charge_ph74": round(charge, 2),
        "gravy": round(gv, 3),
        "aggregation_risk": round(agg, 1),
        "shannon_complexity_bits": round(comp, 3),
        "worst_hydrophobic_windows": agg_windows[:10],
        "forbidden_motif_hits": [{"pattern": p, "start": s} for p, s in motifs],
    }

    if not (cfg["gravy_range"][0] <= gv <= cfg["gravy_range"][1]):
        result.fail("GRAVY_OUT_OF_RANGE", f"GRAVY {gv:.3f} is outside {cfg['gravy_range'][0]} to {cfg['gravy_range'][1]}.", [])
    if abs(charge) > cfg["max_charge_abs_ph74"]:
        worst = [i for i, aa in enumerate(seq) if aa in ("K", "R", "D", "E")]
        result.fail("CHARGE_TOO_HIGH", f"Net charge {charge:.2f} at pH 7.4 exceeds {cfg['max_charge_abs_ph74']} in size.", worst, {"net_charge": round(charge, 2)})
    if agg > cfg["max_agg_risk"]:
        result.fail("AGGREGATION_RISK_HIGH", f"Aggregation risk {agg:.1f} exceeds {cfg['max_agg_risk']}.", agg_windows, {"risk": round(agg, 1)})
    if comp < cfg["min_complexity"]:
        result.fail("LOW_COMPLEXITY", f"Shannon complexity {comp:.2f} is below {cfg['min_complexity']}.", [])
    for pat, start in motifs:
        # Residue indices are 1 based in the message detail, 0 based in the list.
        idx = list(range(start, start + 3)) if pat.startswith("N") else [start]
        result.fail("FORBIDDEN_MOTIF", f"Forbidden motif {pat} starts at residue {start + 1}.", idx, {"pattern": pat, "start_1based": start + 1})
    for prior in prior_sequences:
        ident = sequence_identity(seq, prior)
        if ident > cfg["max_identity"]:
            result.fail("DUPLICATE_TOO_SIMILAR", f"Sequence is {ident:.1%} identical to an earlier submission, above the {cfg['max_identity']:.0%} limit.", [], {"identity": round(ident, 3)})
            break

    result.passed = not result.failures
    return result
