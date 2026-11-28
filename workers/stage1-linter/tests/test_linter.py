import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from linter import lint_sequence, molecular_weight, sequence_identity

PASS_SEQ = "AEKQSTDQGSAEKLQSTVIG" * 3
CONTRACT = {
    "constraints": {
        "min_length": 50,
        "max_length": 110,
        "gravy_range": [-0.95, 0.05],
        "max_charge_abs_ph74": 8.0,
        "max_agg_risk": 38.0,
        "min_complexity": 2.5,
        "forbidden_motifs": [r"N[^P][ST]", "C"],
        "max_identity": 0.85,
    }
}


def codes(result):
    return [f["code"] for f in result.failures]


def test_passing_sequence():
    assert len(PASS_SEQ) == 60
    r = lint_sequence(PASS_SEQ, CONTRACT)
    assert r.passed, r.failures
    assert r.metrics["length"] == 60
    assert -0.95 <= r.metrics["gravy"] <= 0.05
    assert abs(r.metrics["net_charge_ph74"]) <= 8.0
    assert r.metrics["aggregation_risk"] <= 38.0
    assert r.metrics["shannon_complexity_bits"] >= 2.5


def test_known_peptide_mass():
    assert abs(molecular_weight("AAAA") - 302.34) < 0.5


def test_aggregating_sequence_fails():
    seq = "LLLLIIIIVVVVFFFF" * 4
    r = lint_sequence(seq, CONTRACT)
    assert not r.passed
    assert "AGGREGATION_RISK_HIGH" in codes(r)
    assert r.failures[0]["residue_indices"] or True
    agg = [f for f in r.failures if f["code"] == "AGGREGATION_RISK_HIGH"][0]
    assert agg["residue_indices"], "aggregating failure must name window indices"


def test_over_charged_sequence_fails():
    seq = "KKKKRRRR" * 8
    assert len(seq) == 64
    r = lint_sequence(seq, CONTRACT)
    assert not r.passed
    assert "CHARGE_TOO_HIGH" in codes(r)
    assert r.metrics["net_charge_ph74"] > 8.0


def test_duplicate_sequence_fails():
    one_off = "A" + PASS_SEQ[1:]
    assert sequence_identity(PASS_SEQ, one_off) > 0.85
    r = lint_sequence(one_off, CONTRACT, prior_sequences=[PASS_SEQ])
    assert not r.passed
    assert "DUPLICATE_TOO_SIMILAR" in codes(r)


def test_bad_alphabet_fails():
    seq = "X" + PASS_SEQ[1:]
    r = lint_sequence(seq, CONTRACT)
    assert not r.passed
    assert "BAD_ALPHABET" in codes(r)
    bad = [f for f in r.failures if f["code"] == "BAD_ALPHABET"][0]
    assert 0 in bad["residue_indices"]


def test_too_short_fails():
    r = lint_sequence("AEKQSTDQGS" * 2, CONTRACT)
    assert not r.passed
    assert "BAD_LENGTH" in codes(r)


def test_too_long_fails():
    r = lint_sequence(PASS_SEQ * 2, CONTRACT)
    assert not r.passed
    assert "BAD_LENGTH" in codes(r)


def test_forbidden_motif_fails():
    seq = "NST" + PASS_SEQ[3:]
    r = lint_sequence(seq, CONTRACT)
    assert not r.passed
    assert "FORBIDDEN_MOTIF" in codes(r)
    hit = [f for f in r.failures if f["code"] == "FORBIDDEN_MOTIF"][0]
    assert hit["detail"]["start_1based"] == 1
    assert 0 in hit["residue_indices"]


def test_cysteine_fails():
    seq = "C" + PASS_SEQ[1:]
    r = lint_sequence(seq, CONTRACT)
    assert not r.passed
    assert "FORBIDDEN_MOTIF" in codes(r)
