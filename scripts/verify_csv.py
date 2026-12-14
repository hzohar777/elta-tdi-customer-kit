#!/usr/bin/env python3
"""Deep validation of both shipped local datasets; standard library only; no DB."""
import csv
import gzip
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import local_source


def verify(scale):
    root, indexed = local_source.validate(scale)
    tracks = set()
    totals = dict.fromkeys(local_source.SCHEMAS, 0)
    for _, _, group, relative in local_source.specs():
        count = 0
        with gzip.open(root / relative, "rt", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                assert None not in row and None not in row.values(), relative
                if "lat" in row:
                    assert -90 <= float(row["lat"]) <= 90, relative
                    assert -180 <= float(row["lon"]) <= 180, relative
                if group in ("tracks", "coop_reports"):
                    assert row["ts"][:10] == Path(relative).parent.name.removeprefix("dt="), relative
                if group == "tracks":
                    tracks.add(row["track_id"])
                count += 1
        assert count == indexed[relative]["rows"], relative
        totals[group] += count
    expected_tracks = 200 if scale == "smoke" else 50000
    assert len(tracks) == expected_tracks
    print(scale, totals, "distinct_tracks", len(tracks), "PASS")


if __name__ == "__main__":
    for scale in ("smoke", "presentation"):
        verify(scale)
