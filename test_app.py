import tempfile
import unittest
from pathlib import Path

from app import create_app

SAMPLE = {"company": "Example Ltd", "role": "Web Developer",
          "status": "Applied", "applied_on": "2026-11-01", "notes": ""}


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.app = create_app(Path(self.folder.name) / "test.db")
        self.client = self.app.test_client()

    def tearDown(self):
        self.folder.cleanup()

    def add(self, **changes):
        return self.client.post("/api/applications", json={**SAMPLE, **changes})

    def test_home_page_loads(self):
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_create_update_delete(self):
        created = self.add()
        self.assertEqual(created.status_code, 201)
        url = f"/api/applications/{created.get_json()['id']}"
        updated = self.client.put(url, json={**SAMPLE, "status": "Interview"})
        self.assertEqual(updated.get_json()["status"], "Interview")
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get("/api/applications").get_json(), [])

    def test_invalid_input_is_rejected(self):
        for bad in ({"company": " "}, {"status": "Unknown"},
                    {"applied_on": "tomorrow"}, {"role": 5}, {"notes": "x" * 501}):
            self.assertEqual(self.add(**bad).status_code, 400, bad)

    def test_search_filter_and_stats(self):
        self.add()
        self.add(company="Other Co", status="Offer")
        found = self.client.get("/api/applications?q=other&status=Offer").get_json()
        self.assertEqual([a["company"] for a in found], ["Other Co"])
        stats = self.client.get("/api/stats").get_json()
        self.assertEqual((stats["total"], stats["by_status"]["Offer"]), (2, 1))

    def test_visitors_cannot_see_or_change_others_data(self):
        app_id = self.add().get_json()["id"]
        other = self.app.test_client()
        self.assertEqual(other.get("/api/applications").get_json(), [])
        url = f"/api/applications/{app_id}"
        self.assertEqual(other.put(url, json=SAMPLE).status_code, 404)
        self.assertEqual(other.delete(url).status_code, 404)


if __name__ == "__main__":
    unittest.main()
