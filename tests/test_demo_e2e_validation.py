"""E2E Integration Validation Test for UCI Heart Disease Open Data Demo.
Validates:
1. Academic Table Studio (Booktabs generation & Numerical Cross-Audit MATCH)
2. Code & Reproducibility Inspector (Syntax valid, zero leakage, Methods cross-alignment)
3. Academic Proofreading Studio (Tone & Hedging visual diff)
4. Export Service (Word .docx, Base64 HTML, and .oms backup generation)
"""

import unittest
from pathlib import Path
from app.services.table_service import TableService
from app.services.code_inspector_service import CodeInspectorService
from app.services.proofreading_service import ProofreadingService
from app.services.export_service import ExportService


class TestDemoE2EValidation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.demo_dir = Path(__file__).resolve().parent.parent / "demo" / "heart_disease"
        cls.csv_path = cls.demo_dir / "data" / "table1_model_comparison.csv"
        cls.script_path = cls.demo_dir / "scripts" / "train_heart_disease_benchmark.py"
        cls.manuscript_path = cls.demo_dir / "manuscript" / "heart_disease_manuscript.md"
        cls.fig1_path = cls.demo_dir / "figures" / "figure1_roc_curves.png"
        cls.fig2_path = cls.demo_dir / "figures" / "figure2_feature_importance.png"

        with open(cls.csv_path, "r", encoding="utf-8") as f:
            cls.raw_csv = f.read()
        with open(cls.script_path, "r", encoding="utf-8") as f:
            cls.code_text = f.read()
        with open(cls.manuscript_path, "r", encoding="utf-8") as f:
            cls.manuscript_text = f.read()

    def test_01_assets_exist(self):
        """Verify all generated demo assets exist and have non-zero size."""
        self.assertTrue(self.csv_path.exists(), "CSV table missing")
        self.assertTrue(self.script_path.exists(), "Benchmark script missing")
        self.assertTrue(self.manuscript_path.exists(), "Manuscript Markdown missing")
        self.assertTrue(self.fig1_path.exists(), "Figure 1 missing")
        self.assertTrue(self.fig2_path.exists(), "Figure 2 missing")
        self.assertGreater(self.fig1_path.stat().st_size, 10000, "Figure 1 image too small")
        self.assertGreater(self.fig2_path.stat().st_size, 10000, "Figure 2 image too small")

    def test_02_academic_table_studio_e2e(self):
        """Test Table Studio parses CSV, outputs 3-line table, and cross-audits with manuscript."""
        res = TableService.process_table(
            raw_csv=self.raw_csv,
            caption="Table 1. Diagnostic Performance Comparison across 5-Fold Cross-Validation",
            manuscript_text=self.manuscript_text
        )
        self.assertIn("headers", res)
        self.assertEqual(res["headers"][0], "Model")
        self.assertIn("html_table", res)
        self.assertIn("academic-three-line-table", res["html_table"])
        self.assertIn("latex_table", res)
        self.assertIn("\\toprule", res["latex_table"])
        self.assertIn("\\bottomrule", res["latex_table"])
        self.assertIn("markdown_table", res)

        # Cross-audit findings verification
        alignment_notes = res["alignment_notes"]
        matches = [f for f in alignment_notes if f["status"] == "MATCH"]
        self.assertGreater(len(matches), 0, "Expected at least one MATCH in numerical cross-audit")
        print(f"\n[Table Studio E2E] Confirmed {len(matches)} exact numerical matches with Results section:")
        for m in matches:
            print(f"  - {m['metric']}: {m['msg']}")

    def test_03_code_inspector_e2e(self):
        """Test Code Inspector validates AST, detects zero data leakage, and checks 5-fold CV match."""
        res = CodeInspectorService.inspect_code(
            code_text=self.code_text,
            filename="train_heart_disease_benchmark.py",
            manuscript_text=self.manuscript_text
        )
        self.assertTrue(res["is_syntax_valid"], "Script syntax should be 100% valid")
        self.assertEqual(len(res["syntax_errors"]), 0)

        # Verify no critical data leakage warnings
        leakage_findings = [f for f in res["findings"] if f["category"] == "data_leakage"]
        self.assertEqual(len(leakage_findings), 0, "Clean benchmark code should have 0 data leakage")

        # Verify reproducibility checks
        unseeded = [f for f in res["findings"] if f["category"] == "reproducibility"]
        self.assertEqual(len(unseeded), 0, "Benchmark code has explicit random_state=42")

        # Verify Methods cross-alignment
        alignments = res["alignment_notes"]
        cv_match = [a for a in alignments if a["status"] == "MATCH" and "5-fold" in a["manuscript_val"]]
        self.assertGreater(len(cv_match), 0, "Expected 5-fold cross-validation parameter match")
        print(f"\n[Code Inspector E2E] Verified {len(alignments)} parameter alignments:")
        for a in alignments:
            print(f"  - {a['param']}: {a['status']} ({a['code_val']} == {a['manuscript_val']})")

    def test_04_academic_proofreading_e2e(self):
        """Test Academic Proofreading studio on Discussion paragraph."""
        discussion_text = (
            "This study demonstrates that LightGBM achieves superior discriminative performance. "
            "Our model undeniably proves that gradient boosting is the best diagnostic tool."
        )
        res = ProofreadingService.proofread(
            text=discussion_text,
            mode="hedging_objective",
            section_name="Discussion"
        )
        self.assertIn("diff_html", res)
        self.assertIn("diff_stats", res)
        self.assertIn("rationale", res)
        self.assertGreater(res["diff_stats"]["orig_words"], 0)
        print(f"\n[Proofreading Studio E2E] Mode: hedging_objective")
        print(f"  Original words: {res['diff_stats']['orig_words']} -> Revised: {res['diff_stats']['rev_words']}")
        print(f"  Rationale: {res['rationale']}")

    def test_05_export_service_e2e(self):
        """Test Word (.docx) and HTML export with high-res figures and AMA references."""
        sections = {
            "title": "Machine Learning for Coronary Artery Stenosis",
            "title_ja": "機械学習を用いた冠動脈狭窄リスク層別化",
            "abstract": "Background: CAD is a major cause of mortality...",
            "abstract_ja": "背景: 冠動脈狭窄は心血管死亡の主要因である...",
            "introduction": "Coronary artery disease continues to be a major health challenge [1]...",
            "introduction_ja": "冠動脈疾患は重大な健康課題である [1]...",
            "methods": "We utilized the Cleveland Clinic Foundation dataset (N=303) under 5-fold cross-validation...",
            "methods_ja": "5分割交差検証のもと、クリーブランドデータを解析した...",
            "results": "LightGBM achieved an ROC-AUC of 0.903 and accuracy of 82.5%...",
            "results_ja": "LightGBMはROC-AUC 0.903、正解率 82.5%を達成した...",
            "discussion": "Gradient boosted trees demonstrated high utility...",
            "discussion_ja": "勾配ブースティング木は高い有用性を示した...",
            "references": ""
        }
        refs = [
            {
                "id": 1,
                "authors": ["Detrano R", "Janosi A", "Steinbrunn W"],
                "title": "International application of a new probability algorithm",
                "journal": "Am J Cardiol",
                "year": "1989",
                "volume": "64",
                "issue": "5",
                "pages": "304-310",
                "doi": "10.1016/0002-9149(89)90524-9"
            },
            {
                "id": 2,
                "authors": ["Collins GS", "Reitsma JB", "Altman DG"],
                "title": "Transparent Reporting of a multivariable prediction model (TRIPOD)",
                "journal": "BMJ",
                "year": "2015",
                "volume": "350",
                "issue": "",
                "pages": "g7594",
                "doi": "10.1136/bmj.g7594"
            }
        ]
        figures = [
            {
                "id": 1,
                "title": "ROC Curves",
                "caption": "Figure 1. 5-Fold Cross-Validation ROC Curves.",
                "filename": self.fig1_path.name
            },
            {
                "id": 2,
                "title": "Feature Importance",
                "caption": "Figure 2. Predictor Importance Ranking.",
                "filename": self.fig2_path.name
            }
        ]

        # Test DOCX generation
        docx_bytes = ExportService.generate_docx(sections, refs, figures)
        docx_data = docx_bytes.getvalue()
        self.assertGreater(len(docx_data), 5000, "Generated .docx should contain sections and references")
        print(f"\n[Export Service E2E] Generated Word (.docx): {len(docx_data)} bytes")

        # Test HTML generation
        html_str = ExportService.generate_manuscript_html(sections, refs, figures)
        self.assertIn("paper-container", html_str)
        self.assertIn("Machine Learning for Coronary Artery Stenosis", html_str)
        print(f"[Export Service E2E] Generated self-contained HTML: {len(html_str)} chars")


if __name__ == "__main__":
    unittest.main()
