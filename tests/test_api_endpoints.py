"""Integration Tests for Flask Web Endpoints."""

import unittest
import config
from app.main import create_app


class TestApiEndpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.orig_auth = config.DISABLE_AUTH
        config.DISABLE_AUTH = True
        cls.app = create_app()
        cls.client = cls.app.test_client()

    @classmethod
    def tearDownClass(cls):
        config.DISABLE_AUTH = cls.orig_auth

    def test_index_dashboard(self):
        """Validates that the main UI dashboard loads with HTTP 200."""
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"OmniManuscript Studio", res.data)

    def test_domains_api(self):
        """Validates domain list endpoint."""
        res = self.client.get("/api/domains")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn("domains", data)
        self.assertGreaterEqual(len(data["domains"]), 3)

    def test_proofread_modes_api(self):
        """Validates proofreading modes endpoint."""
        res = self.client.get("/api/proofread/modes")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn("modes", data)
        self.assertEqual(len(data["modes"]), 4)

    def test_code_sample_api(self):
        """Validates sample code fetching across domains."""
        for domain in ["medical", "ai_ml", "legal"]:
            res = self.client.get(f"/api/code/sample?domain={domain}")
            self.assertEqual(res.status_code, 200)
            data = res.get_json()
            self.assertIn("sample", data)
            self.assertIn("code", data["sample"])

    def test_audit_log_api(self):
        """Validates audit log recording and listing."""
        res = self.client.get("/api/audit/logs")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIsInstance(data, list)

    def test_export_oms_api(self):
        """Validates OMS project backup export including manuscript, references, figures, and tables."""
        res = self.client.get("/api/export/oms")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.mimetype, "application/json")
        data = res.get_json()
        self.assertIn("manuscript", data)
        self.assertIn("references", data)
        self.assertIn("figures", data)
        self.assertIn("tables", data)
        self.assertEqual(data.get("version"), "1.1")

    def test_domain_path_traversal_protection(self):
        """Validates that path traversal in domain_id is rejected."""
        from app.services.project_storage import ProjectStorage
        with self.assertRaises(ValueError):
            ProjectStorage.get_project_dir("../../etc")

    def test_add_reference_api(self):
        """Validates adding a new reference and duplicate detection."""
        # 1. Add valid new reference
        new_ref = {
            "title": "Automated Acoustic Screening of Arteriovenous Shunts",
            "authors": ["Tanaka K", "Sato M"],
            "journal": "J Vasc Access",
            "year": 2026,
            "doi": "10.1177/1129729826001001"
        }
        res = self.client.post("/api/references/add", json=new_ref)
        self.assertIn(res.status_code, [200, 201])
        data = res.get_json()
        self.assertIn(data["status"], ["success", "exists"])
        self.assertIn("reference", data)

        # 2. Add duplicate by DOI -> should return exists
        res_dup = self.client.post("/api/references/add", json=new_ref)
        self.assertEqual(res_dup.status_code, 200)
        data_dup = res_dup.get_json()
        self.assertEqual(data_dup["status"], "exists")

        # 3. Add invalid reference (empty) -> should return 400
        res_bad = self.client.post("/api/references/add", json={})
        self.assertEqual(res_bad.status_code, 400)

    def test_tables_api(self):
        """Validates /api/tables and /api/tables/save endpoints."""
        # 1. Fetch tables for active domain
        res = self.client.get("/api/tables")
        self.assertEqual(res.status_code, 200)
        tables = res.get_json()
        self.assertIsInstance(tables, list)
        self.assertGreaterEqual(len(tables), 1)

        # 2. Save modified tables
        mod_tables = list(tables)
        mod_tables[0]["caption"] = "Updated Test Caption"
        res_save = self.client.post("/api/tables/save", json={"tables": mod_tables})
        self.assertEqual(res_save.status_code, 200)
        self.assertEqual(res_save.get_json()["status"], "success")

        # 3. Verify domain switch returns isolated tables
        res_switch = self.client.post("/api/domain/switch", json={"domain_id": "ai_ml"})
        self.assertEqual(res_switch.status_code, 200)
        switch_data = res_switch.get_json()
        self.assertIn("tables", switch_data)
        self.assertTrue(any("DocVQA" in t["title"] for t in switch_data["tables"]))


if __name__ == "__main__":
    unittest.main()
