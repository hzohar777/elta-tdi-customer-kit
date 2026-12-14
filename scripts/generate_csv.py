#!/usr/bin/env python3
"""Generate fully fictitious offline source files using only Python's standard library."""
import argparse
import csv
import datetime as dt
import gzip
import io
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from local_source import SCHEMAS, dataset_root, sha256


def point(track, step):
    return (31.85 + (track % 80) * 0.004 + 0.02 * math.sin(step / 6),
            34.65 + ((track // 80) % 80) * 0.004 + 0.02 * math.cos(step / 6))


def write(root, relative, group, rows):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    # Stable gzip header and row order make repeated generation byte-for-byte reproducible.
    with path.open("wb") as raw:
        with gzip.GzipFile(fileobj=raw, filename="", mode="wb", mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf-8", newline="") as f:
                writer = csv.writer(f, lineterminator="\n")
                writer.writerow([col.strip().split()[0] for col in SCHEMAS[group].split(",")])
                for row in rows:
                    writer.writerow(row)
                    count += 1
    return {"path": relative, "rows": count, "sha256": sha256(path)}


def daily_rows(day, tracks, cooperative=False):
    date = dt.datetime(2026, 8, day + 1, 8)
    for pair in range(day, tracks // 2, 14):
        for parity in (0, 1):
            t = 2 * pair + parity
            if cooperative and parity:
                continue
            for step in range(23 if cooperative else 40):
                lat, lon = point(t, step)
                ts = (date + dt.timedelta(seconds=step * 60 + t % 30)).isoformat(" ")
                if cooperative:
                    yield [f"COOP-{t:06d}", ts, lat, lon, float(180 + t % 200),
                           float(t % 360), "SYNTHETIC", f"DEMO-{t:06d}"]
                else:
                    yield [f"TRK-{t:06d}", f"SNS-{t%4+1:02d}", ts, lat, lon,
                           float(1000 + t % 8000), float(180 + t % 200), float(t % 360),
                           1.0, "SYNTHETIC", 0.9]


def generate(scale):
    root = dataset_root(scale)
    if root.exists() and any(root.iterdir()):
        raise ValueError("Refusing to overwrite an existing dataset")
    tracks = 200 if scale == "smoke" else 50000
    sensors = [[f"SNS-{i+1:02d}", 32.0 + i * .025, 34.8 + i * .025, "SYNTHETIC", 25.0]
               for i in range(4)]
    zones = []
    for i in range(3):
        x, y = 34.72 + i * .05, 31.92 + i * .05
        zones.append([f"ZONE-{i+1:02d}", f"Synthetic zone {i+1}", "DEMO",
                      f"POLYGON(({x} {y},{x+.06} {y},{x+.06} {y+.06},{x} {y+.06},{x} {y}))"])
    entries = [write(root, "sensor_sites/part-0.csv.gz", "sensor_sites", sensors),
               write(root, "zones/part-0.csv.gz", "zones", zones)]
    for day in range(14):
        for group in ("tracks", "coop_reports"):
            relative = f"{group}/dt=2026-08-{day+1:02d}/part-0.csv.gz"
            entries.append(write(root, relative, group, daily_rows(day, tracks, group == "coop_reports")))
        print(scale, f"2026-08-{day+1:02d}", "generated", flush=True)
    manifest = {"scale": scale, "distinct_tracks": tracks,
                "provenance": "deterministic reconstructed synthetic data, not a lab export",
                "format": "UTF-8 CSV with header, gzip", "files": entries}
    (root / "DATASET.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale", choices=("smoke", "presentation"), default="smoke")
    generate(parser.parse_args().scale)
