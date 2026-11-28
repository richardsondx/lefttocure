"""LeftToCure MCP server, Phase 3. Standard library only.

Runs over stdio with JSON-RPC 2.0. It reads Content-Length framed
messages, and it also accepts one JSON object per line as a fallback.
Tools: list_targets, get_target, lint_sequence, submit_sequence,
inspect_submission. Submit and inspect need the API. Lint, list,
and get fall back to local files when the API is down.

Usage:
  python3 apps/cli/mcp_server.py
  python3 apps/cli/mcp_server.py --help
  python3 apps/cli/mcp_server.py --list-tools
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import lefttocure as cli  # noqa: E402

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "lefttocure-mcp", "version": "0.2.0"}

TOOLS = [
    {
        "name": "list_targets",
        "description": "List the open LeftToCure targets.",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "get_target",
        "description": "Get one target contract by target id.",
        "inputSchema": {
            "type": "object",
            "properties": {"target_id": {"type": "string", "description": "Target id, such as BIO-001-EGFR-D3."}},
            "required": ["target_id"],
        },
    },
    {
        "name": "lint_sequence",
        "description": "Run the local Stage 1 linter on one sequence. Works offline.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "target_id": {"type": "string", "description": "Target id, such as BIO-001-EGFR-D3."},
                "sequence": {"type": "string", "description": "Candidate amino acid sequence."},
            },
            "required": ["target_id", "sequence"],
        },
    },
    {
        "name": "submit_sequence",
        "description": "Submit one sequence to the LeftToCure API.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "target_id": {"type": "string", "description": "Target id, such as BIO-001-EGFR-D3."},
                "sequence": {"type": "string", "description": "Candidate amino acid sequence."},
                "contributor": {"type": "string", "description": "Contributor name."},
            },
            "required": ["target_id", "sequence"],
        },
    },
    {
        "name": "inspect_submission",
        "description": "Inspect one submission by id, with stage results and failures.",
        "inputSchema": {
            "type": "object",
            "properties": {"submission_id": {"type": "string", "description": "Submission id, such as sub_0123456789ab."}},
            "required": ["submission_id"],
        },
    },
]


def tool_result(data):
    return {"content": [{"type": "text", "text": json.dumps(data, indent=2)}]}


def tool_error(message):
    return {"content": [{"type": "text", "text": message}], "isError": True}


def call_tool(name, args):
    args = args or {}
    try:
        if name == "list_targets":
            return tool_result(cli.list_targets())
        if name == "get_target":
            return tool_result(cli.get_contract(args["target_id"]))
        if name == "lint_sequence":
            return tool_result(cli.lint_local(args["target_id"], args["sequence"]))
        if name == "submit_sequence":
            _status, sub = cli.api_post(
                "/submissions",
                {"target_id": args["target_id"], "sequence": args["sequence"], "contributor": args.get("contributor", "anonymous")},
            )
            return tool_result(sub)
        if name == "inspect_submission":
            return tool_result(cli.api_get(f"/submissions/{args['submission_id']}"))
        return tool_error(f"Unknown tool: {name}")
    except KeyError as exc:
        return tool_error(f"Missing input: {exc}")
    except (cli.ApiError, cli.InputError) as exc:
        return tool_error(str(exc))


def handle(message):
    method = message.get("method")
    msg_id = message.get("id")
    params = message.get("params") or {}
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"protocolVersion": PROTOCOL_VERSION, "capabilities": {"tools": {}}, "serverInfo": SERVER_INFO}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        result = call_tool(params.get("name"), params.get("arguments") or {})
        return {"jsonrpc": "2.0", "id": msg_id, "result": result}
    if method and method.startswith("notifications/"):
        return None
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def read_message(stream):
    """Read one message: Content-Length framed, or one JSON line."""
    first = stream.readline()
    if not first:
        return None
    if first.strip().lower().startswith(b"content-length:"):
        length = int(first.decode().split(":", 1)[1].strip())
        line = stream.readline()
        while line.strip():
            line = stream.readline()
        body = stream.read(length)
        return json.loads(body.decode())
    if first.strip():
        return json.loads(first.decode())
    return read_message(stream)


def serve():
    while True:
        message = read_message(sys.stdin.buffer)
        if message is None:
            break
        response = handle(message)
        if response is None:
            continue
        body = json.dumps(response).encode()
        sys.stdout.buffer.write(b"Content-Length: " + str(len(body)).encode() + b"\r\n\r\n" + body)
        sys.stdout.buffer.flush()


def main(argv=None):
    p = argparse.ArgumentParser(prog="lefttocure-mcp", description="LeftToCure MCP server. Tools: list_targets, get_target, lint_sequence, submit_sequence, inspect_submission.")
    p.add_argument("--list-tools", action="store_true", help="Print the five tools as JSON and exit.")
    args = p.parse_args(argv)
    if args.list_tools:
        print(json.dumps(TOOLS, indent=2))
        return 0
    serve()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
