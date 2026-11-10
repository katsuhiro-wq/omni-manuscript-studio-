"""Integration Tests for Flask Web Endpoints."""

import unittest
from app.main import create_app


class TestApiEndpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.client = cls.app.test_client()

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
        """Validates OMS project backup export."""
        res = self.client.get("/api/export/oms")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.mimetype, "application/json")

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


if __name__ == "__main__":
    unittest.main()
