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


if __name__ == "__main__":
    unittest.main()
