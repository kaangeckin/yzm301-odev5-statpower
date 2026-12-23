"""End-to-end tests for the Clinical AI Agent + System-1 Classifier."""

from __future__ import annotations

import unittest
from eval.run_eval import run_evaluation
from statpower.classifier import classify_question


class TestClinicalAgent(unittest.TestCase):
    def test_ambiguous_question_triggers_clarification(self) -> None:
        cls = classify_question("Kaç hasta lazım?")
        self.assertEqual(cls.label, "ambiguous")
        self.assertTrue(cls.needs_clarification)

    def test_ten_question_eval_suite_passes(self) -> None:
        summary = run_evaluation()
        self.assertEqual(summary["total"], 10)
        self.assertGreaterEqual(summary["tr_correct"], 9)
        self.assertGreaterEqual(summary["en_correct"], 9)
        self.assertEqual(summary["n_exact_matches"], summary["n_applicable"])


if __name__ == "__main__":
    unittest.main()
