#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
import uuid
from typing import Any

import httpx

DEFAULT_URL = "http://localhost:3000/mcp"


def generate_session_id() -> str:
    return str(uuid.uuid4())


def jsonrpc_request(method: str, params: dict[str, Any], rpc_id: int = 1) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": rpc_id,
        "method": method,
        "params": params,
    }


def send_request(url: str, session_id: str, body: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "mcp-session-id": session_id,
    }

    with httpx.Client(timeout=30.0) as client:
        response = client.post(url, headers=headers, json=body)
        response.raise_for_status()
        new_session_id = response.headers.get("mcp-session-id", session_id)
        return new_session_id, response.json()


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Call MCP tools with automatic session-id generation.")
    parser.add_argument(
        "--url",
        default=DEFAULT_URL,
        help=f"MCP endpoint URL (default: {DEFAULT_URL})",
    )
    parser.add_argument(
        "--session-id",
        default=None,
        help="Optional existing MCP session ID to reuse.",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser(
        "initialize", help="Initialize an MCP session and print the session ID."
    )

    tool_parser = subparsers.add_parser(
        "tool", help="Call a named MCP tool.")
    tool_parser.add_argument("name", help="Tool name to call.")
    tool_parser.add_argument(
        "--arguments",
        default="{}",
        help="JSON object with tool arguments (default: {}).",
    )
    tool_parser.add_argument(
        "--rpc-id",
        type=int,
        default=2,
        help="JSON-RPC request id for the tool call.",
    )

    return parser.parse_args()


def initialize_session(url: str, session_id: str | None) -> tuple[str, dict[str, Any]]:
    if session_id is None:
        session_id = generate_session_id()

    request_body = jsonrpc_request(
        "initialize",
        {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "mcp_client", "version": "1.0"},
        },
        rpc_id=1,
    )

    return send_request(url, session_id, request_body)


def call_tool(
    url: str,
    session_id: str | None,
    tool_name: str,
    arguments: str,
    rpc_id: int,
) -> tuple[str, dict[str, Any]]:
    if session_id is None:
        session_id, init_data = initialize_session(url, session_id)
        print("Initialized session:", session_id)
        print(json.dumps(init_data, indent=2))

    try:
        arguments_obj = json.loads(arguments)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Invalid JSON for --arguments: {exc}") from exc

    request_body = jsonrpc_request(
        "tools/call",
        {
            "name": tool_name,
            "arguments": arguments_obj,
        },
        rpc_id=rpc_id,
    )

    return send_request(url, session_id, request_body)


def main() -> int:
    args = parse_arguments()

    if args.command == "initialize":
        session_id, result = initialize_session(args.url, args.session_id)
        print("session_id:", session_id)
        print(json.dumps(result, indent=2))
        return 0

    if args.command == "tool":
        session_id, result = call_tool(
            args.url,
            args.session_id,
            args.name,
            args.arguments,
            args.rpc_id,
        )
        print("session_id:", session_id)
        print(json.dumps(result, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
