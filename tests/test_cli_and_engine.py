"""Unit and boundary tests for statpower.engine."""

from __future__ import annotations

import unittest
from statpower.engine import (
    PowerAnalysisError,
    calculate,
    compute_t2_indep_a_priori,
    compute_t2_indep_post_hoc,
)


class TestEngine(unittest.TestCase):
    def test_contract_example_a_priori(self) -> None:
        res = compute_t2_indep_a_priori(d=0.5, alpha=0.05, power=0.95, ratio=1.0, tails=2).to_dict()
        self.assertEqual(
            res,
            {
                "n1": 105,
                "n2": 105,
                "n_total": 210,
                "actual_power": 0.9501,
                "critical": 1.9714,
                "df": 208,
                "ncp": 3.6228,
            },
        )

    def test_contract_example_post_hoc(self) -> None:
        res = compute_t2_indep_post_hoc(d=0.5, alpha=0.05, n1=105, n2=105, tails=2).to_dict()
        self.assertEqual(
            res,
            {
                "n1": 105,
                "n2": 105,
                "n_total": 210,
                "actual_power": 0.9501,
                "critical": 1.9714,
                "df": 208,
                "ncp": 3.6228,
            },
        )

    def test_small_sample_exact_nct(self) -> None:
        # Regression test for HALLUCINATIONS.md H-01 (normal approx gives 16, exact nct gives 17)
        res = compute_t2_indep_a_priori(d=1.0, alpha=0.05, power=0.80, ratio=1.0, tails=2)
        self.assertEqual(res.n1, 17)
        self.assertEqual(res.n2, 17)
        self.assertGreaterEqual(res.actual_power, 0.80)

    def test_two_tailed_lower_tail_included(self) -> None:
        # Regression test for HALLUCINATIONS.md H-02 (d=0.05, n1=n2=10, alpha=0.05 must be >= alpha)
        res = compute_t2_indep_post_hoc(d=0.05, alpha=0.05, n1=10, n2=10, tails=2)
        self.assertGreater(res.actual_power, 0.05)
        self.assertAlmostEqual(res.to_dict()["actual_power"], 0.0513, places=4)

    def test_boundary_large_d_minimum_group_size(self) -> None:
        res = compute_t2_indep_a_priori(d=6.0, alpha=0.05, power=0.80, ratio=1.0, tails=2)
        self.assertEqual((res.n1, res.n2, res.n_total, res.df), (2, 2, 4, 2))

    def test_boundary_small_d(self) -> None:
        res = compute_t2_indep_a_priori(d=0.05, alpha=0.05, power=0.80, ratio=1.0, tails=2)
        self.assertGreater(res.n1, 6000)
        self.assertGreaterEqual(res.actual_power, 0.80)

    def test_boundary_power_le_alpha(self) -> None:
        res = compute_t2_indep_a_priori(d=0.5, alpha=0.05, power=0.05, ratio=1.0, tails=2)
        self.assertEqual((res.n1, res.n2, res.n_total), (2, 2, 4))

    def test_unequal_ratio_2_to_1(self) -> None:
        res = compute_t2_indep_a_priori(d=0.5, alpha=0.05, power=0.80, ratio=2.0, tails=2)
        self.assertEqual((res.n1, res.n2, res.n_total), (48, 96, 144))
        self.assertGreaterEqual(res.actual_power, 0.80)

    def test_invalid_inputs_raise(self) -> None:
        with self.assertRaises(PowerAnalysisError):
            calculate(test="t2-indep", mode="a-priori", d=0.0, alpha=0.05, power=0.80)
        with self.assertRaises(PowerAnalysisError):
            calculate(test="t2-indep", mode="a-priori", d=-0.5, alpha=0.05, power=0.80)
        with self.assertRaises(PowerAnalysisError):
            calculate(test="t2-indep", mode="a-priori", d=0.5, alpha=1.2, power=0.80)
        with self.assertRaises(PowerAnalysisError):
            calculate(test="t2-indep", mode="a-priori", d=0.5, alpha=0.05, power=1.0)
        with self.assertRaises(PowerAnalysisError):
            calculate(test="t2-indep", mode="a-priori", d=0.5, alpha=0.05, power=0.80, ratio=0)
        with self.assertRaises(PowerAnalysisError):
            calculate(test="t2-indep", mode="a-priori", d=0.5, alpha=0.05, power=0.80, tails=3)
        with self.assertRaises(PowerAnalysisError):
            calculate(test="t2-indep", mode="post-hoc", d=0.5, alpha=0.05, n1=1, n2=10)
        with self.assertRaises(PowerAnalysisError):
            calculate(test="anova-oneway", mode="a-priori", d=0.5, alpha=0.05, power=0.80)


if __name__ == "__main__":
    unittest.main()
