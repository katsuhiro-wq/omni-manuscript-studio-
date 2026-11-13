"""Unit and Integration Tests for FigureService."""

import os
import shutil
import unittest
from pathlib import Path
from app.services.figure_service import FigureService
from app.services.project_storage import ProjectStorage
import config


class TestFigureService(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_domain = "test_figure_domain"
        cls.p_dir = ProjectStorage.get_project_dir(cls.test_domain)
        cls.up_dir = ProjectStorage.get_uploads_dir(cls.test_domain)

    @classmethod
    def tearDownClass(cls):
        # Clean up test domain files
        if cls.p_dir.exists():
            shutil.rmtree(cls.p_dir)

    def setUp(self):
        # Clear figures before each test
        FigureService.clear_all_figures(self.test_domain)

    def test_synthetic_demo_figure_creation(self):
        """Validates on-demand dummy figure generation without research IP leakage."""
        figs = FigureService.create_synthetic_demo_figure(self.test_domain)
        self.assertGreaterEqual(len(figs), 1)
        fig = figs[0]
        self.assertEqual(fig["number"], "Figure 1")
        self.assertIn("synthetic_demo_benchmark", fig["filename"])

        # Check physical image file existence in project uploads directory
        img_path = self.up_dir / fig["filename"]
        self.assertTrue(img_path.exists())
        self.assertGreater(img_path.stat().st_size, 1000)

    def test_figure_lifecycle_add_renumber_delete(self):
        """Validates adding multiple figures, sequential renumbering, and complete physical deletion."""
        # 1. Create two demo figures
        FigureService.create_synthetic_demo_figure(self.test_domain)
        FigureService.create_synthetic_demo_figure(self.test_domain)
        figs = FigureService.get_figures(self.test_domain)
        self.assertEqual(len(figs), 2)
        self.assertEqual(figs[0]["number"], "Figure 1")
        self.assertEqual(figs[1]["number"], "Figure 2")

        first_filename = figs[0]["filename"]
        first_img_path = self.up_dir / first_filename
        self.assertTrue(first_img_path.exists())

        # 2. Delete the first figure with (domain_id, figure_id)
        remaining = FigureService.delete_figure(self.test_domain, figs[0]["id"])
        self.assertEqual(len(remaining), 1)

        # Verify physical file deletion
        self.assertFalse(first_img_path.exists())

        # Verify automatic renumbering of remaining figure to Figure 1
        self.assertEqual(remaining[0]["number"], "Figure 1")

    def test_clear_all_figures(self):
        """Validates wiping out all uploaded figures and metadata."""
        FigureService.create_synthetic_demo_figure(self.test_domain)
        FigureService.create_synthetic_demo_figure(self.test_domain)
        self.assertEqual(len(FigureService.get_figures(self.test_domain)), 2)

        cleared = FigureService.clear_all_figures(self.test_domain)
        self.assertEqual(len(cleared), 0)
        self.assertEqual(len(FigureService.get_figures(self.test_domain)), 0)

    def test_swap_manuscript_figures(self):
        """Validates mutual swapping of Figure 1 and Figure 2 in references and captions."""
        sample_doc = {
            "sections": [
                {
                    "id": "results",
                    "text": "See Figure 1 for ROC curve. ![Figure 1: ROC](fig1.png)\n*Figure 1. ROC analysis*",
                    "text_ja": "Figure 1 に示す通り。図1を参照。"
                },
                {
                    "id": "discussion",
                    "text": "As noted in Fig. 2, features are ranked. ![Figure 2: Importance](fig2.png)",
                    "text_ja": "図2の通り。"
                }
            ]
        }

        swapped = FigureService.swap_manuscript_figures(sample_doc, fig_a=1, fig_b=2)
        sec_results = swapped["sections"][0]
        self.assertIn("See Figure 2 for ROC curve.", sec_results["text"])
        self.assertIn("![Figure 2: ROC](fig1.png)", sec_results["text"])
        self.assertIn("*Figure 2. ROC analysis*", sec_results["text"])
        self.assertIn("Figure 2 に示す通り。", sec_results["text_ja"])
        self.assertIn("図2を参照。", sec_results["text_ja"])

        sec_disc = swapped["sections"][1]
        self.assertIn("As noted in Fig. 1, features are ranked.", sec_disc["text"])
        self.assertIn("![Figure 1: Importance](fig2.png)", sec_disc["text"])
        self.assertIn("図1の通り。", sec_disc["text_ja"])


if __name__ == "__main__":
    unittest.main()
