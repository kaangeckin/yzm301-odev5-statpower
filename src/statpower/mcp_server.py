"""Thin MCP server (JSON-RPC 2.0 over stdio) wrapping statpower.engine.

Contains ZERO calculation logic; every tool call delegates directly to
`statpower.engine.calculate`.
"""

from __future__ import annotations

import json
import subprocess
import sys
from typing import Any, Dict, List, Optional

from . import __version__
from .engine import PowerAnalysisError, calculate

PROTOCOL_VERSION = "2024-11-05"

TOOLS_SCHEMA: List[Dict[str, Any]] = [
    {
        "name": "power_calculate",
        "description": (
            "Compute statistical power analysis for two independent means t-test (t2-indep). "
            "Supports a-priori (required sample sizes n1, n2, n_total) and post-hoc (actual_power)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "test": {
                    "type": "string",
                    "enum": ["t2-indep"],
                    "default": "t2-indep",
                    "description": "Test family identifier.",
                },
                "mode": {
                    "type": "string",
                    "enum": ["a-priori", "post-hoc"],
                    "description": "a-priori computes N; post-hoc computes actual_power.",
                },
                "tails": {
                    "type": "integer",
                    "enum": [1, 2],
                    "default": 2,
                    "description": "1 for one-tailed, 2 for two-tailed.",
                },
                "d": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "description": "Cohen's d effect size (> 0).",
                },
                "alpha": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "exclusiveMaximum": 1,
                    "description": "Type I error probability alpha in (0, 1).",
                },
                "power": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "exclusiveMaximum": 1,
                    "description": "Target statistical power (1 - beta) for a-priori mode.",
                },
                "ratio": {
                    "type": "number",
                    "exclusiveMinimum": 0,
                    "default": 1.0,
                    "description": "Allocation ratio N2/N1 for a-priori mode.",
                },
                "n1": {
                    "type": "integer",
                    "minimum": 2,
                    "description": "Group 1 sample size for post-hoc mode.",
                },
                "n2": {
                    "type": "integer",
                    "minimum": 2,
                    "description": "Group 2 sample size for post-hoc mode.",
                },
            },
            "required": ["mode", "d", "alpha"],
        },
    }
]


def handle_request(request: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Process a single JSON-RPC 2.0 MCP message and return a response (or None for notifications)."""
    method = request.get("method")
    req_id = request.get("id")
    params = request.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "statpower-mcp", "version": __version__},
            },
        }

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS_SCHEMA}}

    if method == "tools/call":
        tool_name = params.get("name")
        arguments = params.get("arguments") or {}
        if tool_name != "power_calculate":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": f"Unknown tool: {tool_name}"},
            }
        try:
            result = calculate(
                test=arguments.get("test", "t2-indep"),
                mode=arguments.get("mode", ""),
                tails=int(arguments.get("tails", 2)),
                d=arguments.get("d"),
                alpha=arguments.get("alpha"),
                power=arguments.get("power"),
                ratio=float(arguments.get("ratio", 1.0)),
                n1=arguments.get("n1"),
                n2=arguments.get("n2"),
            )
            payload = result.to_dict()
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
                        }
                    ],
                    "structuredContent": payload,
                    "isError": False,
                },
            }
        except (PowerAnalysisError, ValueError, TypeError) as exc:
            err_payload = {"error": str(exc)}
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(err_payload, ensure_ascii=False, separators=(",", ":")),
                        }
                    ],
                    "structuredContent": err_payload,
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def serve_stdio() -> None:
    """Run the MCP JSON-RPC server over stdin/stdout (newline-delimited JSON)."""
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError as exc:
            resp = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            continue

        response = handle_request(request)
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()


class StdioMCPClient:
    """Lightweight MCP client that communicates with `statpower.mcp_server` over stdio."""

    def __init__(self, python_executable: str = sys.executable) -> None:
        self._python = python_executable
        self._proc: Optional[subprocess.Popen[str]] = None
        self._next_id = 1

    def __enter__(self) -> "StdioMCPClient":
        self.start()
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    def start(self) -> None:
        self._proc = subprocess.Popen(
            [self._python, "-m", "statpower.mcp_server"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
        self._send("initialize", {"protocolVersion": PROTOCOL_VERSION, "capabilities": {}, "clientInfo": {"name": "statpower-client", "version": __version__}})

    def _send(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        assert self._proc is not None and self._proc.stdin is not None and self._proc.stdout is not None
        req_id = self._next_id
        self._next_id += 1
        msg = {"jsonrpc": "2.0", "id": req_id, "method": method, "params": params}
        self._proc.stdin.write(json.dumps(msg, ensure_ascii=False) + "\n")
        self._proc.stdin.flush()
        line = self._proc.stdout.readline()
        if not line:
            stderr = self._proc.stderr.read() if self._proc.stderr else ""
            raise RuntimeError(f"MCP server closed unexpectedly: {stderr}")
        return json.loads(line)

    def list_tools(self) -> List[Dict[str, Any]]:
        resp = self._send("tools/list", {})
        return resp["result"]["tools"]

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        resp = self._send("tools/call", {"name": name, "arguments": arguments})
        return resp["result"]

    def close(self) -> None:
        if self._proc is not None:
            for stream in (self._proc.stdin, self._proc.stdout, self._proc.stderr):
                if stream:
                    stream.close()
            self._proc.wait(timeout=5)
            self._proc = None


if __name__ == "__main__":
    serve_stdio()
