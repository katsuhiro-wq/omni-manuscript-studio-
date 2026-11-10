"""Unit Tests for CitationChecker and BibTeXParser."""

import unittest
from app.services.citation_checker import CitationChecker
from app.services.bibtex_parser import BibTeXParser


class TestCitationChecker(unittest.TestCase):
    def setUp(self):
        self.sample_refs = [
            {"id": 1, "title": "Reference 1", "year": 2024},
            {"id": 2, "title": "Reference 2", "year": 2025},
            {"id": 3, "title": "Reference 3", "year": 2025},
            {"id": 4, "title": "Reference 4", "year": 2026},
            {"id": 5, "title": "Reference 5", "year": 2026},
            {"id": 6, "title": "Reference 6", "year": 2026},
        ]
        self.checker = CitationChecker(self.sample_refs)

    def test_parse_citations_from_text(self):
        """Validates extracting citation bracket sequences like [1], [2, 3], [4-6]."""
        text = "Previous studies demonstrated acoustic anomalies in stenotic shunts [1]. Further trials validated this [2, 3], while multi-center results confirmed efficacy [4-6]."
        citations = self.checker.parse_citations_from_text(text)
        extracted_ids = [c["ref_id"] for c in citations]
        expected = [1, 2, 3, 4, 5, 6]
        self.assertEqual(extracted_ids, expected)

    def test_detect_unsupported_empirical_claims(self):
        """Validates detection of unanchored numerical figures and percentages."""
        text = """Previous studies reported a failure rate of 42.5% in unmonitored cohorts.
Our model yielded 82.5% accuracy [1].
Figure 1 illustrates the overall workflow with 100 samples."""
        unanchored = self.checker.detect_unsupported_empirical_claims(text)
        self.assertGreaterEqual(len(unanchored), 1)
        sentences_joined = " ".join([u["sentence"] for u in unanchored])
        self.assertIn("42.5%", sentences_joined)

    def test_bibtex_parser_and_export(self):
        """Validates BibTeX entry parsing and roundtrip export."""
        bib_sample = """
        @article{smith2024vascular,
          title={Vascular Access Monitoring using Deep Learning},
          author={Smith, John and Doe, Jane},
          journal={Journal of Vascular Access},
          year={2024},
          volume={25},
          pages={101--110},
          doi={10.1177/1129729824001}
        }
        """
        parsed = BibTeXParser.parse_bibtex(bib_sample)
        self.assertEqual(len(parsed), 1)
        entry = parsed[0]
        self.assertEqual(entry["title"], "Vascular Access Monitoring using Deep Learning")
        self.assertEqual(str(entry["year"]), "2024")
        self.assertEqual(entry["doi"], "10.1177/1129729824001")

        # Export back to BibTeX
        exported_bib = BibTeXParser.export_bibtex(parsed)
        self.assertIn("@article{", exported_bib)
        self.assertIn("title = {Vascular Access Monitoring using Deep Learning}", exported_bib)


if __name__ == "__main__":
    unittest.main()
