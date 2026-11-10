"""Unit Tests for Academic Table Service & Numerical Cross-Audit."""

import unittest
from app.services.table_service import TableService
from app.main import create_app


class TestTableService(unittest.TestCase):
    def setUp(self):
        self.csv_data = (
            "Metric,Group A,Group B,p-value\n"
            "Sensitivity (%),89.2%,76.4%,<0.01\n"
            "Specificity (%),86.4%,82.1%,0.04\n"
        )
        self.manuscript = "The ensemble model achieved 89.2% sensitivity and 86.4% specificity with p < 0.01."

    def test_parse_csv(self):
        """Validates CSV parsing into headers and rows."""
        parsed = TableService.parse_csv(self.csv_data)
        self.assertEqual(parsed["col_count"], 4)
        self.assertEqual(parsed["row_count"], 2)
        self.assertIn("Sensitivity (%)", parsed["rows"][0])

    def test_three_line_html_generation(self):
        """Validates academic 3-line table HTML markup with caption and footnote."""
        res = TableService.process_table(
            self.csv_data, 
            caption="Table 1. Diagnostic Metrics",
            footnote="Note: Values are mean ± SD."
        )
        self.assertIn("<table class=\"academic-three-line-table\"", res["html_table"])
        self.assertIn("border-top: 2px solid", res["html_table"])
        self.assertIn("Table 1. Diagnostic Metrics", res["html_table"])
        self.assertIn("Note: Values are mean ± SD.", res["html_table"])
        self.assertIn("*Note: Values are mean ± SD.*", res["markdown_table"])

    def test_latex_generation(self):
        """Validates LaTeX booktabs syntax generation."""
        res = TableService.process_table(self.csv_data, caption="Table 1")
        self.assertIn("\\toprule", res["latex_table"])
        self.assertIn("\\midrule", res["latex_table"])
        self.assertIn("\\bottomrule", res["latex_table"])

    def test_numerical_alignment_audit(self):
        """Validates cross-matching between Table metrics and manuscript text."""
        res = TableService.process_table(self.csv_data, manuscript_text=self.manuscript)
        matches = [n["metric"] for n in res["alignment_notes"] if n["status"] == "MATCH"]
        self.assertTrue(any("89.2" in m for m in matches))
        self.assertTrue(any("86.4" in m for m in matches))

    def test_table_api_endpoint(self):
        """Validates /api/table/process HTTP endpoint."""
        app = create_app()
        client = app.test_client()
        res = client.post("/api/table/process", json={
            "csv": self.csv_data,
            "caption": "Table 1. Test",
            "manuscript_text": self.manuscript
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn("html_table", data)
        self.assertIn("markdown_table", data)


if __name__ == "__main__":
    unittest.main()
