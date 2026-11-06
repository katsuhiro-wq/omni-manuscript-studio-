"""Unit Tests for Code Inspector & Reproducibility Service."""

import unittest
from app.services.code_inspector_service import CodeInspectorService


class TestCodeInspectorService(unittest.TestCase):
    def setUp(self):
        self.clean_code = (
            "import numpy as np\n"
            "from sklearn.ensemble import RandomForestClassifier\n"
            "\n"
            "def train_model(X, y):\n"
            "    clf = RandomForestClassifier(random_state=42)\n"
            "    clf.fit(X, y)\n"
            "    return clf\n"
        )
        self.leakage_code = (
            "from sklearn.preprocessing import StandardScaler\n"
            "from sklearn.model_selection import KFold\n"
            "\n"
            "scaler = StandardScaler()\n"
            "X_scaled = scaler.fit_transform(X)\n"
            "kf = KFold(n_splits=5)\n"
        )
        self.syntax_error_code = "def broken_func(\n    print('missing closing paren'\n"

    def test_valid_syntax(self):
        """Validates that correct Python AST passes syntax check."""
        res = CodeInspectorService.inspect_code(self.clean_code)
        self.assertTrue(res["is_syntax_valid"])
        self.assertEqual(len(res["syntax_errors"]), 0)

    def test_syntax_error_detection(self):
        """Validates detection of Python syntax errors with line number."""
        res = CodeInspectorService.inspect_code(self.syntax_error_code)
        self.assertFalse(res["is_syntax_valid"])
        self.assertGreater(len(res["syntax_errors"]), 0)

    def test_data_leakage_detection(self):
        """Validates detection of pre-split scaler fit_transform leakage."""
        res = CodeInspectorService.inspect_code(self.leakage_code)
        categories = [f["category"] for f in res["findings"]]
        self.assertIn("data_leakage", categories)

    def test_manuscript_parameter_alignment(self):
        """Validates cross-matching between Methods text and code constants."""
        code = "SAMPLING_RATE = 44100\nn_splits = 5\n"
        methods_text = "Phonocardiographic sound signals were recorded at a sampling frequency of 44,100 Hz with 5-fold cross-validation."
        res = CodeInspectorService.inspect_code(code, manuscript_text=methods_text)
        params = [n["param"] for n in res["alignment_notes"] if n["status"] == "MATCH"]
        self.assertIn("サンプリング周波数 (Sampling Rate)", params)
        self.assertIn("交差検証分割数 (K-Fold Splits)", params)


if __name__ == "__main__":
    unittest.main()
