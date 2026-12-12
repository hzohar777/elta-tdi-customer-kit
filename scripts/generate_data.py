#!/usr/bin/env python3
"""Reconstructed, deterministic, entirely fictitious data matching recovered PXF columns."""
import argparse
import datetime as dt
import json
import math
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

TRACK = pa.schema([(n, t) for n, t in [
    ("track_id", pa.string()), ("sensor_id", pa.string()), ("ts", pa.timestamp("ms")),
    ("lat", pa.float64()), ("lon", pa.float64()), ("alt_m", pa.float64()),
    ("speed_kt", pa.float64()), ("heading_deg", pa.float64()), ("rcs", pa.float64()),
    ("class_code", pa.string()), ("confidence", pa.float64())]])
COOP = pa.schema([(n, t) for n, t in [
    ("contact_id", pa.string()), ("ts", pa.timestamp("ms")), ("lat", pa.float64()),
    ("lon", pa.float64()), ("sog", pa.float64()), ("cog", pa.float64()),
    ("contact_type", pa.string()), ("declared_id", pa.string())]])
SENSOR = pa.schema([(n, t) for n, t in [
    ("sensor_id", pa.string()), ("lat", pa.float64()), ("lon", pa.float64()),
    ("type", pa.string()), ("nominal_range_km", pa.float64())]])
ZONE = pa.schema([(n, pa.string()) for n in ("zone_id", "name", "zone_class", "geom_wkt")])


def write(path, rows, schema):
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(rows, schema=schema), path,
                   compression="snappy", version="1.0", use_dictionary=False,
                   coerce_timestamps="ms", allow_truncated_timestamps=False)


def point(track, step):
    # Fictional paths; central paths cross synthetic zones and sensor rings.
    base_lat = 31.85 + (track % 80) * 0.004
    base_lon = 34.65 + ((track // 80) % 80) * 0.004
    return (base_lat + 0.02 * math.sin(step / 6),
            base_lon + 0.02 * math.cos(step / 6))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--scale", choices=["smoke", "presentation"], default="smoke")
    a = p.parse_args()
    if a.output.exists() and any(a.output.iterdir()):
        p.error("Output must be new or empty; refusing to overwrite data")
    tracks = 200 if a.scale == "smoke" else 50000
    totals = {"tracks": 0, "coop_reports": 0, "sensor_sites": 4, "zones": 3}
    sensors = [{"sensor_id": f"SNS-{i+1:02d}", "lat": 32.0 + i * 0.025,
                "lon": 34.8 + i * 0.025, "type": "SYNTHETIC",
                "nominal_range_km": 25.0} for i in range(4)]
    zones = []
    for i in range(3):
        x, y = 34.72 + i * 0.05, 31.92 + i * 0.05
        zones.append({"zone_id": f"ZONE-{i+1:02d}", "name": f"Synthetic zone {i+1}",
                      "zone_class": "DEMO",
                      "geom_wkt": f"POLYGON(({x} {y},{x+.06} {y},{x+.06} {y+.06},{x} {y+.06},{x} {y}))"})
    write(a.output / "sensor_sites/part-0.parquet", sensors, SENSOR)
    write(a.output / "zones/part-0.parquet", zones, ZONE)
    for day in range(14):
        date = dt.datetime(2026, 8, day + 1)
        rows, coop = [], []
        for t in (2 * pair + parity for pair in range(day, tracks // 2, 14) for parity in (0, 1)):
            for step in range(40):
                lat, lon = point(t, step)
                ts = date + dt.timedelta(hours=8, seconds=step * 60 + t % 30)
                rows.append({"track_id": f"TRK-{t:06d}", "sensor_id": f"SNS-{t%4+1:02d}",
                             "ts": ts, "lat": lat, "lon": lon, "alt_m": float(1000 + t % 8000),
                             "speed_kt": float(180 + t % 200), "heading_deg": float(t % 360),
                             "rcs": 1.0, "class_code": "SYNTHETIC", "confidence": 0.9})
                if t % 2 == 0 and step < 23:
                    coop.append({"contact_id": f"COOP-{t:06d}", "ts": ts, "lat": lat,
                                 "lon": lon, "sog": float(180 + t % 200),
                                 "cog": float(t % 360), "contact_type": "SYNTHETIC",
                                 "declared_id": f"DEMO-{t:06d}"})
        day_key = date.strftime("%Y-%m-%d")
        write(a.output / f"tracks/dt={day_key}/part-0.parquet", rows, TRACK)
        write(a.output / f"coop_reports/dt={day_key}/part-0.parquet", coop, COOP)
        totals["tracks"] += len(rows)
        totals["coop_reports"] += len(coop)
        print(f"{day_key}: tracks={len(rows)}, cooperative_reports={len(coop)}", flush=True)
    manifest = {"provenance": "reconstructed synthetic data; not exported from lab",
                "scale": a.scale, "distinct_tracks": tracks, "objects": 30, "rows": totals,
                "time_range": ["2026-08-01", "2026-08-14"],
                "warning": "Correlation results and timings are not the original lab results"}
    (a.output / "DATASET.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
