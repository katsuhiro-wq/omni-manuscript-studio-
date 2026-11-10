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


if __name__ == "__main__":
    unittest.main()
