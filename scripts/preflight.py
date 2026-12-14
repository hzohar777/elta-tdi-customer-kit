#!/usr/bin/env python3
"""Read-only target checks; prints no DSN, passwords, SQL text or raw exceptions."""
import importlib.metadata
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import local_source


def main():
    issues = []
    mode = os.environ.get("ELTA_SOURCE_MODE", "local")
    report = {"python": sys.version.split()[0], "source_mode": mode}
    if mode not in ("local", "s3"):
        issues.append("ELTA_SOURCE_MODE must be local or s3")
    for package in ("Flask", "psycopg2-binary"):
        try:
            report[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            issues.append(f"Missing dependency: {package}")
    for key in (("ELTA_GP_DSN", "ELTA_S3_BUCKET") if mode == "s3" else ("ELTA_GP_DSN",)):
        if not os.environ.get(key):
            issues.append(f"Missing environment setting: {key}")
    if mode == "local":
        try:
            local_source.validate(os.environ.get("ELTA_DATASET", "smoke"))
            report["local_source_integrity"] = "PASS"
        except Exception as exc:
            issues.append(f"Local CSV validation failed ({type(exc).__name__})")
    if not issues:
        import psycopg2
        try:
            c = psycopg2.connect(os.environ["ELTA_GP_DSN"], connect_timeout=8,
                                 application_name="elta-preflight")
            try:
                c.set_session(readonly=True, autocommit=True)
                with c.cursor() as q:
                    q.execute("SELECT current_database(), current_user, version()")
                    db, user, version = q.fetchone()
                    report.update(database=db, user=user, server_version=version)
                    if db != "elta_demo":
                        issues.append("Expected dedicated database elta_demo; review target before writes")
                    if user in ("gpadmin", "postgres"):
                        issues.append("Use a dedicated demo owner, not the platform administrator")
                    if "Greenplum" not in version:
                        issues.append("Target is not identified as Greenplum")
                    q.execute("SELECT extname,extversion FROM pg_extension")
                    extensions = dict(q.fetchall())
                    report["extensions"] = extensions
                    if "postgis" not in extensions:
                        issues.append("PostGIS extension missing")
                    if mode == "s3":
                        q.execute("SELECT count(*) FROM pg_proc WHERE proname='pxfwritable_import'")
                        if not q.fetchone()[0]:
                            issues.append("PXF formatter missing")
                    q.execute("SELECT to_regclass('public.live_tracks') IS NOT NULL")
                    report["live_table_exists"] = q.fetchone()[0]
            finally:
                c.close()
        except Exception as exc:
            issues.append(f"Database check failed ({type(exc).__name__}); check network/TLS/auth")
    report["issues"] = issues
    report["scope"] = ("DB/read-only plus local source hashes; no cloud required" if mode == "local"
                       else "DB/read-only only; PXF/S3 reachability requires Stage 1 acceptance")
    print(json.dumps(report, indent=2))
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
