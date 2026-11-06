"""Unit Tests for Proofreading & Polishing Service."""

import unittest
from app.services.proofreading_service import ProofreadingService


class TestProofreadingService(unittest.TestCase):
    def setUp(self):
        self.sample_text = (
            "Vascular access dysfunction remains a predominant cause of recurrent hospitalization "
            "and healthcare expenditure among patients undergoing maintenance hemodialysis. "
            "This definitely proves that our method will solve all problems. "
            "Phonocardiographic sound signals were recorded at a sampling frequency of 44,100 Hz."
        )

    def test_modes_exist(self):
        """Validates all 4 proofreading modes are defined."""
        modes = ProofreadingService.MODES
        self.assertIn("tone_precision", modes)
        self.assertIn("hedging_objective", modes)
        self.assertIn("conciseness", modes)
        self.assertIn("clarity_active", modes)

    def test_tone_precision_proofread(self):
        """Tests academic tone polishing and diff generation."""
        res = ProofreadingService.proofread(self.sample_text, mode="tone_precision", section_name="Introduction")
        self.assertNotIn("error", res)
        self.assertIn("diff_html", res)
        self.assertIn("diff-ins", res["diff_html"])
        self.assertGreater(len(res["improvements"]), 0)

    def test_hedging_objective_proofread(self):
        """Tests detection of overstatements and scientific hedging."""
        res = ProofreadingService.proofread(self.sample_text, mode="hedging_objective", section_name="Discussion")
        self.assertNotIn("error", res)
        self.assertTrue(any("proves that" in imp or "科学的ヘッジング" in imp for imp in res["improvements"]))

    def test_conciseness_proofread(self):
        """Tests sentence compression and word count reduction."""
        res = ProofreadingService.proofread(self.sample_text, mode="conciseness", section_name="Methods")
        self.assertNotIn("error", res)
        stats = res.get("diff_stats", {})
        self.assertLessEqual(stats.get("rev_words", 999), stats.get("orig_words", 0))

    def test_word_diff_computation(self):
        """Validates word-level difflib token matching."""
        orig = "This is a simple test."
        rev = "This is a rigorous academic test."
        diff = ProofreadingService.compute_word_diff(orig, rev)
        self.assertIn("<ins class=\"diff-ins\"", diff["diff_html"])
        self.assertEqual(diff["stats"]["diff_words"], 1)


if __name__ == "__main__":
    unittest.main()
