"""Unit and Integration Tests for ProjectStorage and Workspace Isolation."""

import shutil
import unittest
from pathlib import Path
from app.services.project_storage import ProjectStorage
import config


class TestProjectStorage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dom_a = "test_domain_alpha"
        cls.dom_b = "test_domain_beta"
        cls.dir_a = ProjectStorage.get_project_dir(cls.dom_a)
        cls.dir_b = ProjectStorage.get_project_dir(cls.dom_b)

    @classmethod
    def tearDownClass(cls):
        for d in [cls.dir_a, cls.dir_b]:
            if d.exists():
                shutil.rmtree(d)
        ProjectStorage.set_active_domain_id("medical")

    def test_domain_selection_and_persistence(self):
        """Validates setting and getting valid domain IDs with fallback protection."""
        # 1. Switch to legal domain
        ProjectStorage.set_active_domain_id("legal")
        self.assertEqual(ProjectStorage.get_active_domain_id(), "legal")

        # 2. Switch to ai_ml domain
        ProjectStorage.set_active_domain_id("ai_ml")
        self.assertEqual(ProjectStorage.get_active_domain_id(), "ai_ml")

        # 3. Invalid domain should safely fall back to default
        ProjectStorage.set_active_domain_id("non_existent_domain_xyz")
        valid_domains = [d["id"] for d in ProjectStorage.get_all_domains()]
        self.assertIn(ProjectStorage.get_active_domain_id(), valid_domains)

    def test_manuscript_isolation_between_domains(self):
        """Validates that saving manuscript in domain A does not affect domain B."""
        doc_a = {
            "title": "Alpha Research",
            "sections": [{"id": "s1", "heading": "Intro", "text": "Alpha Content"}]
        }
        doc_b = {
            "title": "Beta Legal Study",
            "sections": [{"id": "s1", "heading": "Background", "text": "Beta Content"}]
        }

        ProjectStorage.save_manuscript(doc_a, self.dom_a)
        ProjectStorage.save_manuscript(doc_b, self.dom_b)

        loaded_a = ProjectStorage.get_manuscript(self.dom_a)
        loaded_b = ProjectStorage.get_manuscript(self.dom_b)

        self.assertEqual(loaded_a["title"], "Alpha Research")
        self.assertEqual(loaded_a["sections"][0]["text"], "Alpha Content")

        self.assertEqual(loaded_b["title"], "Beta Legal Study")
        self.assertEqual(loaded_b["sections"][0]["text"], "Beta Content")

    def test_reference_isolation_and_save(self):
        """Validates saving and getting references with zero domain leakage."""
        refs_a = [{"id": 1, "title": "Reference Alpha", "year": 2024}]
        refs_b = [{"id": 1, "title": "Reference Beta", "year": 2025}, {"id": 2, "title": "Beta Paper 2", "year": 2026}]

        ProjectStorage.save_references(refs_a, self.dom_a)
        ProjectStorage.save_references(refs_b, self.dom_b)

        loaded_refs_a = ProjectStorage.get_references(self.dom_a)
        loaded_refs_b = ProjectStorage.get_references(self.dom_b)

        self.assertEqual(len(loaded_refs_a), 1)
        self.assertEqual(loaded_refs_a[0]["title"], "Reference Alpha")

        self.assertEqual(len(loaded_refs_b), 2)
        self.assertEqual(loaded_refs_b[0]["title"], "Reference Beta")
        self.assertEqual(loaded_refs_b[1]["title"], "Beta Paper 2")

    def test_table_isolation_and_persistence(self):
        """Validates that saving tables in domain A does not affect domain B and built-ins have distinct defaults."""
        tables_a = [{"id": "t1", "number": "Table 1", "title": "Alpha Demographics"}]
        tables_b = [{"id": "t2", "number": "Table 1", "title": "Beta AI Benchmarks"}, {"id": "t3", "number": "Table 2", "title": "Beta Ablation"}]

        ProjectStorage.save_tables(tables_a, self.dom_a)
        ProjectStorage.save_tables(tables_b, self.dom_b)

        loaded_a = ProjectStorage.get_tables(self.dom_a)
        loaded_b = ProjectStorage.get_tables(self.dom_b)

        self.assertEqual(len(loaded_a), 1)
        self.assertEqual(loaded_a[0]["title"], "Alpha Demographics")

        self.assertEqual(len(loaded_b), 2)
        self.assertEqual(loaded_b[0]["title"], "Beta AI Benchmarks")

        # Built-in domains have distinct pre-configured default tables
        med_tables = ProjectStorage.get_tables("medical")
        ai_tables = ProjectStorage.get_tables("ai_ml")
        legal_tables = ProjectStorage.get_tables("legal")

        self.assertTrue(any("Acoustic" in t["title"] or "Stenosis" in t["title"] for t in med_tables))
        self.assertTrue(any("DocVQA" in t["title"] for t in ai_tables))
        self.assertTrue(any("Fair Use" in t["title"] for t in legal_tables))


if __name__ == "__main__":
    unittest.main()
