"""CLI contract tests for `gpower-clone` (`python -m statpower.cli`)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run(
        [sys.executable, "-m", "statpower.cli", *args],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


class TestCLIContract(unittest.TestCase):
    def test_assignment_exact_example(self) -> None:
        proc = run_cli(
            "--test", "t2-indep",
            "--mode", "a-priori",
            "--tails", "2",
            "--d", "0.5",
            "--alpha", "0.05",
            "--power", "0.95",
            "--ratio", "1",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        lines = proc.stdout.strip().splitlines()
        self.assertEqual(len(lines), 1)
        self.assertEqual(
            lines[0],
            '{"n1":105,"n2":105,"n_total":210,"actual_power":0.9501,"critical":1.9714,"df":208,"ncp":3.6228}',
        )

    def test_post_hoc_cli(self) -> None:
        proc = run_cli(
            "--test", "t2-indep",
            "--mode", "post-hoc",
            "--tails", "2",
            "--d", "0.5",
            "--alpha", "0.05",
            "--n1", "105",
            "--n2", "105",
        )
        self.assertEqual(proc.returncode, 0)
        data = json.loads(proc.stdout.strip())
        self.assertEqual(data["actual_power"], 0.9501)
        self.assertEqual(data["df"], 208)

    def test_invalid_d_returns_json_error_and_nonzero(self) -> None:
        proc = run_cli(
            "--test", "t2-indep",
            "--mode", "a-priori",
            "--tails", "2",
            "--d", "-0.5",
            "--alpha", "0.05",
            "--power", "0.80",
        )
        self.assertNotEqual(proc.returncode, 0)
        data = json.loads(proc.stdout.strip())
        self.assertIn("error", data)

    def test_missing_required_arg_returns_json_error(self) -> None:
        proc = run_cli("--test", "t2-indep", "--mode", "a-priori")
        self.assertNotEqual(proc.returncode, 0)
        data = json.loads(proc.stdout.strip())
        self.assertIn("error", data)


if __name__ == "__main__":
    unittest.main()
