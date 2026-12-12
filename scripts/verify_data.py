#!/usr/bin/env python3
"""Optional deep Parquet validation; requires requirements-data.txt."""
import json
from pathlib import Path
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1] / "data"
for scale in ("smoke", "presentation"):
    base = ROOT / scale
    manifest = json.loads((base / "DATASET.json").read_text())
    unique_tracks = set()
    for dataset, expected in manifest["rows"].items():
        files = sorted((base / dataset).rglob("*.parquet"))
        actual = sum(pq.ParquetFile(f).metadata.num_rows for f in files)
        assert actual == expected, (scale, dataset, actual, expected)
        for f in files:
            # ParquetFile avoids directory partition inference colliding with columns.
            table = pq.ParquetFile(f).read()
            assert table.num_rows > 0, f
            if "lat" in table.column_names:
                assert all(-90 <= x <= 90 for x in table["lat"].to_pylist()), f
                assert all(-180 <= x <= 180 for x in table["lon"].to_pylist()), f
            if dataset == "tracks":
                unique_tracks.update(table["track_id"].to_pylist())
                day = f.parent.name.removeprefix("dt=")
                assert all(ts.date().isoformat() == day for ts in table["ts"].to_pylist()), f
        print(scale, dataset, actual, "PASS")
    assert len(unique_tracks) == manifest["distinct_tracks"]
    print(scale, "distinct_tracks", len(unique_tracks), "PASS")
