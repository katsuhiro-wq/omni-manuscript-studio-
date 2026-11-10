"""Unit Tests for ImportService."""

import json
import unittest
from app.services.import_service import ImportService


class TestImportService(unittest.TestCase):
    def test_parse_markdown_manuscript(self):
        """Validates structured section and bilingual parsing from Markdown file."""
        sample_md = """# Acoustic Shunt Diagnosis

## Introduction
Vascular access stenosis remains a primary complication.
【和文】人工血管および内シャントの狭窄は主要な合併症です。

## Methods
We collected audio recordings at 44,100 Hz.
【和文】サンプリングレート 44,100 Hz で音響データを収集しました。

## Results
The LightGBM model achieved an AUC of 0.88.
【和文】LightGBM モデルは AUC 0.88 を達成しました。
"""
        parsed = ImportService.parse_markdown(sample_md)
        doc = parsed["manuscript"]
        self.assertEqual(doc["title"], "Acoustic Shunt Diagnosis")
        self.assertEqual(len(doc["sections"]), 3)

        sec_intro = doc["sections"][0]
        self.assertEqual(sec_intro["heading"], "Introduction")
        self.assertIn("Vascular access stenosis", sec_intro["text"])
        self.assertIn("人工血管および内シャントの狭窄", sec_intro["text_ja"])

        sec_methods = doc["sections"][1]
        self.assertEqual(sec_methods["heading"], "Methods")
        self.assertIn("44,100 Hz", sec_methods["text"])

    def test_parse_oms_project_json(self):
        """Validates unpacking an .oms archive containing manuscript, references, and annotations."""
        project_data = {
            "version": "1.0",
            "manuscript": {
                "title": "Restored Study",
                "sections": [{"id": "sec1", "heading": "Background", "text": "Restored text"}]
            },
            "references": [
                {"id": 1, "title": "Restored Citation", "year": 2025}
            ],
            "figures": []
        }
        raw_json = json.dumps(project_data)
        unpacked = ImportService.parse_oms_project(raw_json)

        self.assertIn("manuscript", unpacked)
        self.assertEqual(unpacked["manuscript"]["title"], "Restored Study")
        self.assertEqual(len(unpacked["references"]), 1)
        self.assertEqual(unpacked["references"][0]["title"], "Restored Citation")


if __name__ == "__main__":
    unittest.main()
