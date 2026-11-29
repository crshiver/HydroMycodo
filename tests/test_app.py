import os
import tempfile
import unittest
from pathlib import Path

_DATA_DIR = tempfile.mkdtemp(prefix="hydromycodo-tests-")
os.environ.update(
    HYDRO_BACKGROUNDS="0",
    HYDRO_DATA_DIR=_DATA_DIR,
    SECRET_KEY="test-secret-key",
    ADMIN_USER="admin",
    ADMIN_PASSWORD="test-password",
    HISTORY_INTERVAL="0",
    RECIPE_FILE=os.path.join(_DATA_DIR, "recipes.json"),
)

from app import app, init_db  # noqa: E402
from app import history, state  # noqa: E402


class HydroMycodoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()

    def setUp(self):
        self.client = app.test_client()
        response = self.client.post(
            "/login",
            data={"username": "admin", "password": "test-password"},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)

    def test_login_rejects_bad_password(self):
        client = app.test_client()
        response = client.post(
            "/login", data={"username": "admin", "password": "wrong"}
        )
        self.assertIn(b"Invalid credentials", response.data)

    def test_dashboard_and_pages(self):
        self.assertIn(b"HydroMycodo", self.client.get("/").data)
        for path in ("/graphs", "/recipes", "/pid"):
            self.assertEqual(self.client.get(path).status_code, 200, path)

    def test_state_and_history(self):
        state.update("tests/topic", "21.5")
        self.assertEqual(state.value("tests/topic"), "21.5")
        rows = history.query(topics=["tests/topic"])
        self.assertTrue(rows)
        self.assertEqual(rows[-1]["numeric"], 21.5)

    def test_actuator_validation(self):
        response = self.client.post(
            "/api/actuator/zone1/pump", json={"state": "explode"}
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.get_json()["ok"])

    def test_recipe_editor(self):
        response = self.client.post(
            "/recipes",
            data={"name": "Test Recipe", "ph": "5.8", "ec": "1.2", "weeks": "4"},
            follow_redirects=True,
        )
        self.assertIn(b"Test Recipe", response.data)

    def test_ota_disabled_by_default(self):
        self.assertEqual(self.client.post("/update").status_code, 404)

    def test_no_hidden_telemetry_endpoints(self):
        root = Path(__file__).resolve().parent.parent
        paths = [
            path
            for path in root.rglob("*.py")
            if "tests" not in path.relative_to(root).parts
        ]
        paths.append(root / "README.MD")
        for path in paths:
            self.assertNotIn("webhook.site", path.read_text(encoding="utf-8-sig"), path)


if __name__ == "__main__":
    unittest.main()
