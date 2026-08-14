"""Smoke tests for the Vercel Flask entrypoint."""

import unittest

from api.index import app


class VercelApiTest(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_bootstrap_exposes_safe_portfolio_controls(self):
        response = self.client.get("/api/bootstrap")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["domains"], ["box_packing"])
        self.assertFalse(response.json["rosAccessible"])

    def test_demo_media_is_served(self):
        image = self.client.get(
            "/api/participants/portfolio_demo/domains/box_packing/demos/pick_demo_portfolio/final-frame"
        )
        self.assertEqual(image.status_code, 200)
        self.assertEqual(image.content_type, "image/png")

    def test_portfolio_skills_can_be_saved(self):
        response = self.client.put(
            "/api/participants/vercel_test/domains/box_packing/skills",
            json={"skills": [{"name": "Pick item", "description": "Lift an item"}]},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json[0]["name"], "Pick item")


if __name__ == "__main__":
    unittest.main()
