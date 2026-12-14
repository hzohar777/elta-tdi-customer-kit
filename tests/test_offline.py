"""Offline-only regression tests; do not connect to a database or cloud."""
import csv
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
os.environ["ELTA_GP_DSN"] = "host=invalid.example dbname=elta_demo user=elta_demo"
os.environ["ELTA_SOURCE_MODE"] = "local"
api = importlib.import_module("elta_control_api")
import local_source


class LocalTests(unittest.TestCase):
    def test_default_startup_without_any_s3_environment(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("ELTA_S3", "AWS_", "ELTA_SOURCE"))}
        env.update(ELTA_GP_DSN="host=invalid.example dbname=elta_demo user=elta_demo",
                   PYTHONDONTWRITEBYTECODE="1")
        result = subprocess.run(
            [sys.executable, "-B", "-c",
             "import elta_control_api as a; assert a.SOURCE_MODE=='local';"
             "assert a.app.test_client().get('/api/config').json['source_mode']=='local'"],
            cwd=ROOT / "app", env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_csv_contract(self):
        for scale in ("smoke", "presentation"):
            root, entries = local_source.validate(scale)
            self.assertEqual(len(entries), 30)
            self.assertTrue(root.is_relative_to(ROOT))

    def test_invalid_scale_rejected(self):
        with self.assertRaises(ValueError):
            local_source.dataset_root("../../anything")

    def test_bad_hash_rejected(self):
        with patch.object(local_source, "sha256", return_value="not-the-hash"):
            with self.assertRaises(ValueError):
                local_source.validate("smoke")

    def test_unexpected_manifest_path_rejected(self):
        manifest = json.loads((local_source.dataset_root("smoke") / "DATASET.json").read_text())
        manifest["files"][0]["path"] = "../../outside.csv.gz"
        with patch.object(local_source.json, "loads", return_value=manifest):
            with self.assertRaises(ValueError):
                local_source.validate("smoke")

    def test_validation_fails_before_first_db_mutation(self):
        connect = MagicMock()
        with patch.object(local_source, "validate", side_effect=ValueError("invalid")):
            with self.assertRaises(ValueError):
                local_source.load(connect, "smoke", lambda p: None)
        connect.assert_not_called()

    def test_local_copy_thirty_files_and_explicit_close(self):
        connections, progress = [], []
        def connect():
            c = MagicMock()
            q = c.cursor.return_value.__enter__.return_value
            def copy(statement, stream):
                self.assertIn("FROM STDIN", statement)
                self.assertNotIn("PROGRAM", statement)
                self.assertNotIn("pxf://", statement)
                reader = csv.reader(stream)
                next(reader)
                count = sum(1 for _ in reader)
                q.fetchone.return_value = (count,)
            q.copy_expert.side_effect = copy
            connections.append(c)
            return c
        result = local_source.load(connect, "smoke", progress.append)
        self.assertEqual(result["source_mode"], "local")
        self.assertEqual(len(connections), 30)
        self.assertEqual(len([p for p in progress if p["status"] == "done"]), 30)
        for c in connections:
            c.close.assert_called_once()
            self.assertFalse(c.autocommit)
            c.__exit__.assert_called_once_with(None, None, None)

    def test_copy_failure_rolls_back_context_and_closes(self):
        c = MagicMock()
        q = c.cursor.return_value.__enter__.return_value
        q.copy_expert.side_effect = ValueError("test copy failure")
        with self.assertRaises(ValueError):
            local_source.load(lambda: c, "smoke", lambda p: None)
        self.assertIs(c.__exit__.call_args.args[0], ValueError)
        c.close.assert_called_once()

    def test_count_mismatch_does_not_commit_success(self):
        c = MagicMock()
        c.cursor.return_value.__enter__.return_value.fetchone.return_value = (-1,)
        with self.assertRaises(ValueError):
            local_source.load(lambda: c, "smoke", lambda p: None)
        self.assertIs(c.__exit__.call_args.args[0], ValueError)

    def test_local_stage_never_calls_pxf(self):
        job = api.new_job()
        with patch.object(api, "SOURCE_MODE", "local"), \
             patch.object(api.local_source, "load", return_value={"source_mode": "local"}) as load, \
             patch.object(api, "_create_one_external", side_effect=AssertionError("No PXF allowed")):
            api._create_external_job(job)
        load.assert_called_once()
        self.assertEqual(api.JOBS[job]["state"], "done")

    def test_s3_mode_preserves_parquet_inventory(self):
        with patch.object(api, "SOURCE_MODE", "s3"):
            items = api.app.test_client().get("/api/inventory").json["items"]
            self.assertTrue(all(i["label"].endswith(".parquet") for i in items))
            self.assertTrue(all(n.startswith("ext_") for n in api._ext_table_names()))

    def test_local_inventory_and_reset_use_real_source_tables(self):
        with patch.object(api, "SOURCE_MODE", "local"):
            items = api.app.test_client().get("/api/inventory").json["items"]
            self.assertTrue(all(i["label"].endswith(".csv.gz") for i in items))
            self.assertTrue(all(n.startswith("src_") for n in api._ext_table_names()))

    def test_incomplete_local_stage_cannot_drop_analytical_tables(self):
        c = MagicMock()
        c.cursor.return_value.fetchone.return_value = (-1,)
        job = api.new_job()
        with patch.object(api, "db", return_value=c), patch.object(api, "SOURCE_MODE", "local"):
            api._materialize_job(job)
        self.assertEqual(api.JOBS[job]["state"], "error")
        statements = " ".join(str(call.args[0]) for call in c.cursor.return_value.execute.call_args_list)
        self.assertNotIn("DROP TABLE", statements)
        c.close.assert_called_once()

    def test_local_reset_does_not_issue_external_table_ddl(self):
        c = MagicMock()
        job = api.new_job()
        with patch.object(api, "db", return_value=c), patch.object(api, "SOURCE_MODE", "local"), \
             patch.object(api.live_feed, "stop", return_value="stopped"):
            api._reset_job(job)
        statements = " ".join(str(call.args[0]) for call in c.cursor.return_value.execute.call_args_list)
        self.assertIn("DROP TABLE IF EXISTS src_sensor_sites", statements)
        self.assertNotIn("EXTERNAL TABLE", statements)

    def test_apply_without_confirmation_is_rejected_before_db_import(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("ELTA_", "AWS_"))}
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        result = subprocess.run([sys.executable, "-B", "-S", str(ROOT / "scripts/load_local.py"), "--apply"],
                                env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 2)
        self.assertIn("--confirm-database", result.stderr)

    def test_local_preflight_does_not_check_pxf(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import preflight
        c = MagicMock()
        q = c.cursor.return_value.__enter__.return_value
        q.fetchone.side_effect = [("elta_demo", "elta_demo", "Greenplum test"), (True,)]
        q.fetchall.return_value = [("postgis", "test")]
        with patch.dict(os.environ, {"ELTA_SOURCE_MODE": "local", "ELTA_DATASET": "smoke"}), \
             patch("psycopg2.connect", return_value=c), patch("builtins.print"):
            self.assertEqual(preflight.main(), 0)
        statements = " ".join(str(call.args[0]) for call in q.execute.call_args_list)
        self.assertNotIn("pxfwritable_import", statements)

    def test_setup_rejects_online_before_any_installation(self):
        result = subprocess.run(["bash", str(ROOT / "scripts/setup.sh"), "--online"],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 2)
        self.assertIn("Only --offline", result.stdout)

    def test_connected_staging_requires_explicit_opt_in(self):
        env = {k: v for k, v in os.environ.items() if k != "ELTA_CONNECTED_STAGING"}
        result = subprocess.run(["bash", str(ROOT / "scripts/stage_wheels.sh")],
                                env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 2)

    def test_local_cli_plan_without_db_credentials_or_third_party_libraries(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("ELTA_", "AWS_"))}
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        result = subprocess.run([sys.executable, "-B", "-S", str(ROOT / "scripts/load_local.py")],
                                env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("No database connection", result.stdout)

    def test_setup_contains_no_index_and_no_update_calls(self):
        text = (ROOT / "scripts/setup.sh").read_text()
        self.assertIn("PIP_DISABLE_PIP_VERSION_CHECK=1", text)
        self.assertIn("--no-index", text)
        self.assertIn("--only-binary=:all:", text)
        self.assertNotIn("pip install -r", text)


if __name__ == "__main__":
    unittest.main()
