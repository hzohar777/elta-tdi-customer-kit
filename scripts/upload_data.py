#!/usr/bin/env python3
"""Plan by default. Explicit --apply writes 30 Parquet objects to an EXISTING customer bucket."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset", required=True, type=Path)
    p.add_argument("--apply", action="store_true")
    p.add_argument("--confirm-bucket")
    a = p.parse_args()
    bucket = os.environ.get("ELTA_S3_BUCKET")
    endpoint = os.environ.get("ELTA_S3_ENDPOINT")
    if not bucket or not endpoint or not endpoint.startswith("https://"):
        p.error("Set ELTA_S3_BUCKET and HTTPS ELTA_S3_ENDPOINT")
    files = sorted(a.dataset.rglob("*.parquet"))
    if len(files) != 30 or not (a.dataset / "DATASET.json").is_file():
        p.error("Expected a generated dataset containing exactly 30 Parquet files")
    print(json.dumps({"bucket": bucket, "endpoint": endpoint,
                      "objects": len(files), "apply": a.apply}, indent=2))
    if not a.apply:
        print("No changes made. --apply --confirm-bucket NAME overwrites matching keys.")
        return 0
    if a.confirm_bucket != bucket:
        p.error("--confirm-bucket must exactly match ELTA_S3_BUCKET")
    # Profile/credential-provider settings stay in the inherited environment.
    # Do not print subprocess output: a misconfigured CLI could disclose credentials.
    commands = [["aws", "--endpoint-url", endpoint, "s3api", "head-bucket", "--bucket", bucket]]
    commands += [["aws", "--endpoint-url", endpoint, "s3", "cp", str(f),
                  f"s3://{bucket}/{f.relative_to(a.dataset).as_posix()}", "--only-show-errors"]
                 for f in files]
    for command in commands:
        result = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if result.returncode:
            print("S3 operation failed; check approved CLI profile, TLS and permissions.", file=sys.stderr)
            return result.returncode
    print("Uploaded 30 Parquet objects; no bucket creation or deletion performed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
