"""Shared fixtures for Phase 5 tests. Deterministic shuffles of one
60 residue multiset. Every sequence passes the Stage 1 linter, and
every pair is at most 85 percent identical, so all 8 can be submitted
for the same target without tripping the duplicate rule.
"""

SEQS = [
    "KLSTSKQTQASIQQGGAEEIQSEDASATEQVVESASSQLGDQIGKLVKAGTEKTKDTGSQ",
    "DGQSKTIQQKVTGAQESVSSKLATQEKAILGKKASQVSAIQDETDLSEAGSEQTSGEQTG",
    "SEESSVDATAQDGSGSISKAEQSLGGDKAQEESVTGQIKTAQKVKELITGKQALQTTQQS",
    "EVGGSKADDDQQKSQEETALQGGTKSKEIETAGSLESSTKTVQKQSTLAQSIAAIQGQVS",
    "GQTSKGQTQDAESVTGGSKQGSEKEKAKQALIAKEIALTVEVQQLQQISSESTSATDDGS",
    "QSQVSGSSTEEKAKTIIITQEGSKGDKGQGTVDLAATDQSKAQQAQESSELEVLSAKQTG",
    "SAIQISQLESGAIKQSSSDGTQQKQGGLTEVEQTLSEDGQDKSVEAQAVKSAKTGETKTA",
    "KTAAALATAGSEGSGEEGKQIEGKDITSVEILVTQQGQSSSQDQTKLKSVQDQKSQETSA",
    "QDGASASGKIDTASEQALQVGKLSEEQIIGADVQGAKQSTQVSESEETLKSTTKTKGSQQ",
    "GEQTEQSAVTASKTQIADLLLQDDSTVTKKKSASQQSGEQGASKISETIGKEAQEGVQGS",
    "GLKAADGDSVVTIKQSSQQEKGTQSQQTTSEEKTIGSKGDQQSSAELIAEVESLAGAQKT",
    "EEASGETADGLVQKTSDQTTIQIQSLEQVQEQSAAKTKQTSGLDIGAAKEKVKGSSQSSG",
]

PASS_SEQ = "AEKQSTDQGSAEKLQSTVIGAEKQSTDQGSAEKLQSTVIGAEKQSTDQGSAEKLQSTVIG"


def near_duplicate(seq):
    """Change one residue, so identity is 59 of 60, or 98 percent."""
    first = "S" if seq[0] != "S" else "A"
    return first + seq[1:]


def failing_sequences(count):
    """Sequences that fail Stage 1 on charge, each far from the others.

    Rotations of a 25 K plus 25 R block differ in at least 10 positions
    from each other, so the near duplicate rule never trips.
    """
    base = "K" * 25 + "R" * 25
    out = []
    for i in range(count):
        shift = (i * 7) % 50
        out.append(base[shift:] + base[:shift])
    return out
