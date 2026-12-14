"""Run: .venv/bin/python -B -m unittest discover -s tests -v (no infrastructure needed)."""
import importlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
# Fixed test target is fictional. No connection occurs in this test suite.
os.environ["ELTA_GP_DSN"] = "host=invalid.example dbname=elta_demo user=elta_demo"
os.environ["ELTA_S3_BUCKET"] = "elta-test"
os.environ["ELTA_SOURCE_MODE"] = "local"
api = importlib.import_module("elta_control_api")


class AppTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            "ELTA_ENABLE_WRITES": "no", "ELTA_ALLOW_RESET": "no",
            "ELTA_ALLOW_MONITOR_CONTROL": "no"})
        self.env.start()
        self.client = api.app.test_client()
        self.headers = {"X-ELTA-Demo": "approved"}
        self.db_patch = patch.object(api, "db", side_effect=AssertionError("Unexpected DB access"))
        self.db_patch.start()

    def tearDown(self):
        self.db_patch.stop()
        self.env.stop()

    def test_health_without_database(self):
        self.assertEqual(self.client.get("/api/health").json, {"ok": True})

    def test_dashboard_served_same_origin(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"window.location.origin", response.data)
        self.assertNotIn(b"10.250.50.", response.data)
        response.close()

    def test_inventory_thirty_unique_objects(self):
        items = self.client.get("/api/inventory").json["items"]
        self.assertEqual(len(items), 30)
        self.assertEqual(len({i["id"] for i in items}), 30)

    def test_writes_disabled_by_default(self):
        for path in ["/api/step/reset", "/api/step/materialize", "/api/live/start",
                     "/api/step/correlation", "/api/monitor/fire_runaway"]:
            self.assertEqual(self.client.post(path, headers=self.headers).status_code, 403)

    def test_header_required(self):
        os.environ["ELTA_ENABLE_WRITES"] = "yes"
        self.assertEqual(self.client.post("/api/live/start").status_code, 403)

    def test_cross_origin_forbidden(self):
        os.environ["ELTA_ENABLE_WRITES"] = "yes"
        headers = dict(self.headers, Origin="https://untrusted.example")
        self.assertEqual(self.client.post("/api/live/start", headers=headers).status_code, 403)

    def test_recreation_needs_second_flag(self):
        os.environ["ELTA_ENABLE_WRITES"] = "yes"
        for path in ["/api/step/reset", "/api/step/materialize", "/api/step/create_external"]:
            self.assertEqual(self.client.post(path, headers=self.headers).status_code, 403)

    def test_monitor_control_separately_disabled(self):
        os.environ["ELTA_ENABLE_WRITES"] = "yes"
        self.assertEqual(self.client.post("/api/monitor/kill/100",
                                         headers=self.headers).status_code, 403)

    def test_no_wildcard_cors(self):
        self.assertNotIn("Access-Control-Allow-Origin", self.client.get("/api/health").headers)

    def test_unknown_job(self):
        self.assertEqual(self.client.get("/api/job/not-real").status_code, 404)

    def test_enabled_live_stop_dispatches_replacement(self):
        os.environ["ELTA_ENABLE_WRITES"] = "yes"
        with patch.object(api.live_feed, "stop", return_value="stopped") as stop:
            response = self.client.post("/api/live/stop", headers=self.headers)
            self.assertEqual(response.json["message"], "stopped")
            stop.assert_called_once()

    def test_serialized_background_jobs(self):
        event, entered = threading.Event(), threading.Event()
        def hold(job):
            entered.set()
            event.wait(5)
            api.finish(job, result={"test": True})
        try:
            first = api.run_bg(hold)
            self.assertTrue(entered.wait(1))
            self.assertIsNotNone(first)
            self.assertIsNone(api.run_bg(hold))
        finally:
            event.set()
            # Joining the lock ensures the thread finished without a timing assumption.
            with api._stage_lock:
                pass

    def test_cancellation_has_scope_predicates(self):
        os.environ["ELTA_ENABLE_WRITES"] = "yes"
        os.environ["ELTA_ALLOW_MONITOR_CONTROL"] = "yes"
        connection = MagicMock()
        connection.cursor.return_value.fetchone.return_value = None
        with patch.object(api, "db", return_value=connection):
            response = self.client.post("/api/monitor/kill/100", headers=self.headers)
        self.assertFalse(response.json["cancelled"])
        statement, params = connection.cursor.return_value.execute.call_args.args
        for expected in ("current_database()", "current_user", "application_name",
                         "pg_backend_pid()"):
            self.assertIn(expected, statement)
        self.assertEqual(params, (100,))


class PackageTests(unittest.TestCase):
    def test_offline_deck_slide_references(self):
        deck = ROOT / "presentations/offline-deck"
        text = (deck / "index.html").read_text()
        refs = re.findall(r"src:'([^']+)'", text)
        self.assertEqual(len(refs), 36)
        for ref in refs:
            self.assertTrue((deck / ref).is_file(), ref)

    def test_dataset_manifest_and_files(self):
        for scale, expected in [("smoke", 8000), ("presentation", 2000000)]:
            root = ROOT / "data" / scale
            manifest = json.loads((root / "DATASET.json").read_text())
            self.assertEqual(manifest["rows"]["tracks"], expected)
            self.assertEqual(len(list(root.rglob("*.parquet"))), 30)

    def test_no_operational_lab_address(self):
        for folder in ("app", "scripts", "config", "sql"):
            for path in (ROOT / folder).rglob("*"):
                if path.is_file() and "__pycache__" not in path.parts:
                    self.assertNotIn("10.250.50.", path.read_text(), str(path))

    def test_upload_plan_does_not_require_cli_or_network(self):
        env = dict(os.environ, ELTA_S3_BUCKET="elta-test",
                   ELTA_S3_ENDPOINT="https://storage.invalid.example")
        result = subprocess.run([sys.executable, str(ROOT / "scripts/upload_data.py"),
                                 "--dataset", str(ROOT / "data/smoke")],
                                env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("No changes made", result.stdout)

    def test_linux_wheels_present(self):
        wheels = [p.name for p in (ROOT / "offline/wheels").glob("*.whl")]
        self.assertTrue(any("psycopg2_binary" in n and "cp311" in n for n in wheels))
        self.assertTrue(any("pyarrow" in n and "cp311" in n for n in wheels))
        self.assertTrue(any(n.lower().startswith("flask-") for n in wheels))


if __name__ == "__main__":
    unittest.main()
