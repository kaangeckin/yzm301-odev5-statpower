"""CLI vs MCP parity test suite.

Spawns the real MCP server over stdio JSON-RPC 2.0 and verifies that
CLI and MCP return bit-for-bit identical JSON payloads for the same inputs.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

from statpower.mcp_server import StdioMCPClient

ROOT = Path(__file__).resolve().parents[1]


def _run_cli_dict(params: dict) -> tuple[int, dict]:
    cmd = [
        sys.executable, "-m", "statpower.cli",
        "--test", params["test"],
        "--mode", params["mode"],
        "--tails", str(params["tails"]),
        "--d", str(params["d"]),
        "--alpha", str(params["alpha"]),
    ]
    if params["mode"] == "a-priori":
        cmd += ["--power", str(params["power"]), "--ratio", str(params.get("ratio", 1.0))]
    else:
        cmd += ["--n1", str(params["n1"]), "--n2", str(params["n2"])]

    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env, check=False)
    return proc.returncode, json.loads(proc.stdout.strip())


class TestCLIMCPParity(unittest.TestCase):
    def test_mcp_lists_power_calculate_tool(self) -> None:
        with StdioMCPClient() as client:
            tools = client.list_tools()
            names = [t["name"] for t in tools]
            self.assertIn("power_calculate", names)

    def test_cli_and_mcp_identical_outputs(self) -> None:
        cases = [
            {"test": "t2-indep", "mode": "a-priori", "tails": 2, "d": 0.5, "alpha": 0.05, "power": 0.95, "ratio": 1.0},
            {"test": "t2-indep", "mode": "a-priori", "tails": 2, "d": 0.5, "alpha": 0.05, "power": 0.80, "ratio": 2.0},
            {"test": "t2-indep", "mode": "a-priori", "tails": 1, "d": 0.3, "alpha": 0.01, "power": 0.90, "ratio": 1.0},
            {"test": "t2-indep", "mode": "a-priori", "tails": 2, "d": 5.0, "alpha": 0.05, "power": 0.80, "ratio": 1.0},
            {"test": "t2-indep", "mode": "post-hoc", "tails": 2, "d": 0.5, "alpha": 0.05, "n1": 105, "n2": 105},
            {"test": "t2-indep", "mode": "post-hoc", "tails": 2, "d": 0.05, "alpha": 0.05, "n1": 10, "n2": 10},
        ]
        with StdioMCPClient() as client:
            for case in cases:
                rc, cli_out = _run_cli_dict(case)
                self.assertEqual(rc, 0)
                mcp_res = client.call_tool("power_calculate", case)
                self.assertFalse(mcp_res["isError"])
                mcp_out = json.loads(mcp_res["content"][0]["text"])
                self.assertEqual(cli_out, mcp_out, f"Mismatch on {case}")

    def test_cli_and_mcp_invalid_input_parity(self) -> None:
        bad = {"test": "t2-indep", "mode": "a-priori", "tails": 2, "d": -0.2, "alpha": 0.05, "power": 0.80, "ratio": 1.0}
        rc, cli_out = _run_cli_dict(bad)
        self.assertNotEqual(rc, 0)
        self.assertIn("error", cli_out)

        with StdioMCPClient() as client:
            mcp_res = client.call_tool("power_calculate", bad)
            self.assertTrue(mcp_res["isError"])
            mcp_out = json.loads(mcp_res["content"][0]["text"])
            self.assertEqual(cli_out, mcp_out)


if __name__ == "__main__":
    unittest.main()
