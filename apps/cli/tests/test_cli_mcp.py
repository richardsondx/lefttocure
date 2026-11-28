"""Tests for the Phase 3 CLI and MCP server. No network, no API server."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "workers" / "stage1-linter"))

import lefttocure as cli  # noqa: E402
import mcp_server as mcp  # noqa: E402

PASS_SEQ = "AEKQSTDQGSAEKLQSTVIG" * 3
BAD_SEQ = "KKKKRRRR" * 8
TARGET = "BIO-001-EGFR-D3"


def test_parser_targets_list():
    args = cli.build_parser().parse_args(["targets", "list"])
    assert args.command == "targets"
    assert args.targets_command == "list"


def test_parser_lint_needs_target():
    args = cli.build_parser().parse_args(["lint", "--target", TARGET, "--seq", PASS_SEQ])
    assert args.target == TARGET
    assert args.seq == PASS_SEQ


def test_parser_inspect():
    args = cli.build_parser().parse_args(["inspect", "sub_0123456789ab"])
    assert args.submission_id == "sub_0123456789ab"


def test_lint_pass_local():
    result = cli.lint_local(TARGET, PASS_SEQ)
    assert result["passed"] is True
    assert result["failures"] == []
    assert result["metrics"]["length"] == 60


def test_lint_fail_names_residue_and_fix():
    seq = "C" + PASS_SEQ[1:]
    result = cli.lint_local(TARGET, seq)
    assert result["passed"] is False
    failure = [f for f in result["failures"] if f["code"] == "FORBIDDEN_MOTIF"][0]
    assert failure["residue_indices"] == [0]
    assert "residue 1" in failure["message"]
    assert failure["fix"], "every failure must carry a fix suggestion"


def test_lint_fail_every_failure_has_fix():
    result = cli.lint_local(TARGET, BAD_SEQ)
    assert result["passed"] is False
    assert result["failures"]
    for failure in result["failures"]:
        assert set(failure) >= {"code", "message", "residue_indices", "fix"}
        assert failure["fix"]


def test_parse_fasta():
    path = Path(__file__).parent / "sample.fasta"
    path.write_text(">design-1\nAEKQSTDQGS\nAEKLQSTVIG\n", encoding="utf-8")
    try:
        assert cli.parse_fasta(str(path)) == "AEKQSTDQGSAEKLQSTVIG"
    finally:
        path.unlink()


def test_format_inspect_shows_mock():
    sub = {
        "submission_id": "sub_abc", "target_id": TARGET, "status": "stage3_mock_passed",
        "stage1": {"passed": True, "failures": []},
        "stage2": {"passed": True, "mock": True, "metrics": {"plddt": 90.94, "note": "Mock values are placeholders, not model output."}, "failures": []},
        "stage3": {"passed": True, "mock": True, "metrics": {"rosetta_ddg_kcal_per_mol": -16.53}, "failures": []},
        "job_log": [{"queue": "cpu-fast"}, {"queue": "gpu-cofold"}, {"queue": "gpu-md"}],
    }
    text = cli.format_inspect(sub)
    assert "stage3_mock_passed" in text
    assert "mock" in text
    assert "plddt=90.94" in text


def test_mcp_lists_five_tools():
    response = mcp.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
    names = [t["name"] for t in response["result"]["tools"]]
    assert names == ["list_targets", "get_target", "lint_sequence", "submit_sequence", "inspect_submission"]


def test_mcp_lint_sequence_pass():
    response = mcp.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "lint_sequence", "arguments": {"target_id": TARGET, "sequence": PASS_SEQ}}})
    data = json.loads(response["result"]["content"][0]["text"])
    assert data["passed"] is True


def test_mcp_lint_sequence_fail_has_fix():
    response = mcp.handle({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "lint_sequence", "arguments": {"target_id": TARGET, "sequence": "C" + PASS_SEQ[1:]}}})
    data = json.loads(response["result"]["content"][0]["text"])
    assert data["passed"] is False
    assert data["failures"][0]["fix"]


def test_mcp_unknown_target_is_error():
    response = mcp.handle({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "get_target", "arguments": {"target_id": "BIO-999"}}})
    assert response["result"]["isError"] is True


def test_mcp_initialize():
    response = mcp.handle({"jsonrpc": "2.0", "id": 5, "method": "initialize", "params": {}})
    assert response["result"]["serverInfo"]["name"] == "lefttocure-mcp"
    assert response["result"]["protocolVersion"] == "2024-11-05"


def test_cli_lint_main_exit_codes(capsys):
    assert cli.main(["lint", "--target", TARGET, "--seq", PASS_SEQ]) == 0
    assert cli.main(["lint", "--target", TARGET, "--seq", BAD_SEQ]) == 1
    assert cli.main(["lint", "--target", "BIO-999", "--seq", PASS_SEQ]) == 2
