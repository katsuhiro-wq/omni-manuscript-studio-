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

    def test_swap_manuscript_tables(self):
        """Validates mutual swapping of Table 1 and Table 2 in references and titles."""
        sample_doc = {
            "sections": [
                {
                    "id": "methods",
                    "text": "Data in Table 1. **Table 1. Demographics**\n| A | B |\n| 1 | 2 |",
                    "text_ja": "詳細は Table 1 に示す。"
                },
                {
                    "id": "results",
                    "text": "Results in Table 2. **Table 2. Accuracy**\n| M | Acc |\n| LightGBM | 82.5% |",
                    "text_ja": "結果を Table 2 に示す。"
                }
            ]
        }

        swapped = TableService.swap_manuscript_tables(sample_doc, table_a=1, table_b=2)

        # Methods section checks
        sec_methods = swapped["sections"][0]
        self.assertIn("Data in Table 2.", sec_methods["text"])
        self.assertIn("**Table 2. Demographics**", sec_methods["text"])
        self.assertIn("詳細は Table 2 に示す。", sec_methods["text_ja"])

        # Results section checks
        sec_results = swapped["sections"][1]
        self.assertIn("Results in Table 1.", sec_results["text"])
        self.assertIn("**Table 1. Accuracy**", sec_results["text"])
        self.assertIn("結果を Table 1 に示す。", sec_results["text_ja"])

    def test_swap_tables_with_swap_positions(self):
        """Validates physical block position swapping between sections."""
        sample_doc = {
            "sections": [
                {
                    "id": "sec_a",
                    "text": "Intro text.\n\n**Table 1. Alpha Table**\n| Col1 |\n| Val1 |\n\nPost text A.",
                    "text_ja": "表1"
                },
                {
                    "id": "sec_b",
                    "text": "Results text.\n\n**Table 2. Beta Table**\n| Col2 |\n| Val2 |\n\nPost text B.",
                    "text_ja": "表2"
                }
            ]
        }

        swapped = TableService.swap_manuscript_tables(sample_doc, table_a=1, table_b=2, swap_positions=True)
        # Table 2's data content should now be in sec_a
        self.assertIn("Val2", swapped["sections"][0]["text"])
        # Table 1's data content should now be in sec_b
        self.assertIn("Val1", swapped["sections"][1]["text"])

    def test_swap_tables_api_endpoint(self):
        """Validates /api/manuscript/swap-tables endpoint."""
        app = create_app()
        client = app.test_client()
        res = client.post("/api/manuscript/swap-tables", json={"table_a": 1, "table_b": 2})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "success")
        self.assertIn("manuscript", data)

    def test_swap_assets_arbitrary_endpoint(self):
        """Validates generalized /api/manuscript/swap-assets endpoint for tables and figures."""
        app = create_app()
        client = app.test_client()

        # 1. Swap tables
        res_t = client.post("/api/manuscript/swap-assets", json={"asset_type": "table", "item_a": 1, "item_b": 2})
        self.assertEqual(res_t.status_code, 200)
        data_t = res_t.get_json()
        self.assertEqual(data_t["status"], "success")
        self.assertEqual(data_t["asset_type"], "table")

        # 2. Swap figures
        res_f = client.post("/api/manuscript/swap-assets", json={"asset_type": "figure", "item_a": 1, "item_b": 2})
        self.assertEqual(res_f.status_code, 200)
        data_f = res_f.get_json()
        self.assertEqual(data_f["status"], "success")
        self.assertEqual(data_f["asset_type"], "figure")

        # 3. Same item validation error
        res_err = client.post("/api/manuscript/swap-assets", json={"asset_type": "table", "item_a": 1, "item_b": 1})
        self.assertEqual(res_err.status_code, 400)



if __name__ == "__main__":
    unittest.main()
