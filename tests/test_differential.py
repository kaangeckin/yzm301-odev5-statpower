"""Differential test suite: 35 core oracle vectors + 576 grid vectors."""

from __future__ import annotations

import csv
import unittest
from pathlib import Path

from statpower.engine import calculate

ROOT = Path(__file__).resolve().parents[1]
ORACLE_DIR = ROOT / "oracle"


class TestDifferentialVectors(unittest.TestCase):
    def _verify_csv(self, csv_path: Path) -> tuple[int, int]:
        total = 0
        exact = 0
        with csv_path.open("r", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                total += 1
                mode = row["mode"]
                kwargs = {
                    "test": row["test"],
                    "mode": mode,
                    "tails": int(row["tails"]),
                    "d": float(row["d"]),
                    "alpha": float(row["alpha"]),
                }
                if mode == "a-priori":
                    kwargs["power"] = float(row["power_in"])
                    kwargs["ratio"] = float(row["ratio"])
                else:
                    kwargs["n1"] = int(row["n1_in"])
                    kwargs["n2"] = int(row["n2_in"])

                got = calculate(**kwargs).to_dict()
                expected = {
                    "n1": int(row["n1"]),
                    "n2": int(row["n2"]),
                    "n_total": int(row["n_total"]),
                    "actual_power": float(row["actual_power"]),
                    "critical": float(row["critical"]),
                    "df": int(row["df"]),
                    "ncp": float(row["ncp"]),
                }
                self.assertEqual(got["n1"], expected["n1"], f"{row['id']} n1 mismatch")
                self.assertEqual(got["n2"], expected["n2"], f"{row['id']} n2 mismatch")
                self.assertEqual(got["n_total"], expected["n_total"], f"{row['id']} n_total mismatch")
                self.assertEqual(got["df"], expected["df"], f"{row['id']} df mismatch")
                self.assertAlmostEqual(got["actual_power"], expected["actual_power"], places=4, msg=row["id"])
                self.assertAlmostEqual(got["critical"], expected["critical"], places=4, msg=row["id"])
                self.assertAlmostEqual(got["ncp"], expected["ncp"], places=4, msg=row["id"])
                exact += 1
        return exact, total

    def test_core_35_oracle_vectors(self) -> None:
        exact, total = self._verify_csv(ORACLE_DIR / "vectors_30.csv")
        self.assertGreaterEqual(total, 30)
        self.assertEqual(exact, total)

    def test_500_plus_differential_grid_vectors(self) -> None:
        exact, total = self._verify_csv(ORACLE_DIR / "vectors_500.csv")
        self.assertGreaterEqual(total, 500)
        self.assertEqual(exact, total)


if __name__ == "__main__":
    unittest.main()
