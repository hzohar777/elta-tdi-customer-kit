#!/usr/bin/env python3
"""Offline local CSV load. Validates/plans by default; --apply recreates demo tables."""
import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import local_source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale", choices=("smoke", "presentation"), default="smoke")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm-database")
    args = parser.parse_args()
    root, entries = local_source.validate(args.scale)
    print(json.dumps({"source_mode": "local", "scale": args.scale, "files": len(entries),
                      "database": "elta_demo", "apply": args.apply}, indent=2))
    if not args.apply:
        print("Validation passed. No database connection or changes made.")
        return 0
    if args.confirm_database != "elta_demo":
        parser.error("--apply requires --confirm-database elta_demo")
    if any(os.environ.get(k) != "yes" for k in ("ELTA_ENABLE_WRITES", "ELTA_ALLOW_RESET")):
        parser.error("Set ELTA_ENABLE_WRITES=yes and ELTA_ALLOW_RESET=yes after DBA approval")
    if not os.environ.get("ELTA_GP_DSN"):
        parser.error("Set protected ELTA_GP_DSN; do not embed a password")
    os.environ["ELTA_SOURCE_MODE"] = "local"
    os.environ["ELTA_DATASET"] = args.scale
    import elta_control_api as api
    # Do not run while the API is serving jobs: its in-memory lock is process-local.
    for stage in (api._create_external_job, api._materialize_job):
        job = api.new_job()
        stage(job)
        if api.JOBS[job]["state"] != "done":
            print("Load failed; inspect isolated demo objects and DB logs before retrying.",
                  file=sys.stderr)
            return 1
        print(api.JOBS[job]["result"])
    print("Local source and analytical tables loaded. Run sql/02_acceptance.sql.")
    print("For the optional live writer, also run sql/01_bootstrap.sql as documented.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
