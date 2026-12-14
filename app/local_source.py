"""Local CSV source contract. No S3 SDK, network access or PyArrow dependency."""
import csv
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DAYS = [f"2026-08-{d:02d}" for d in range(1, 15)]
SCHEMAS = {
    "tracks": "track_id text, sensor_id text, ts timestamp, lat float8, lon float8, alt_m float8, speed_kt float8, heading_deg float8, rcs float8, class_code text, confidence float8",
    "coop_reports": "contact_id text, ts timestamp, lat float8, lon float8, sog float8, cog float8, contact_type text, declared_id text",
    "sensor_sites": "sensor_id text, lat float8, lon float8, type text, nominal_range_km float8",
    "zones": "zone_id text, name text, zone_class text, geom_wkt text",
}


def specs():
    result = [("sensor_sites", "src_sensor_sites", "sensor_sites", "sensor_sites/part-0.csv.gz"),
              ("zones", "src_zones", "zones", "zones/part-0.csv.gz")]
    for group, prefix in (("tracks", "tracks"), ("coop_reports", "coop")):
        for day in DAYS:
            result.append((f"{prefix}_{day}", f"src_{prefix}_{day.replace('-', '')}",
                           group, f"{group}/dt={day}/part-0.csv.gz"))
    return result


def dataset_root(scale):
    if scale not in ("smoke", "presentation"):
        raise ValueError("Dataset must be smoke or presentation")
    return ROOT / "data" / "csv" / scale


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def validate(scale):
    root = dataset_root(scale).resolve()
    if not root.is_relative_to(ROOT.resolve()):
        raise ValueError("Local dataset must remain inside the repository")
    manifest = json.loads((root / "DATASET.json").read_text())
    expected_paths = {s[3] for s in specs()}
    entries = manifest.get("files", [])
    if len(entries) != 30 or {e["path"] for e in entries} != expected_paths:
        raise ValueError("Dataset must contain the exact 30 source files")
    indexed = {entry["path"]: entry for entry in entries}
    expected = {"smoke": (8000, 2300, 200), "presentation": (2000000, 575000, 50000)}[scale]
    totals = dict(tracks=0, coop_reports=0, sensor_sites=0, zones=0)
    for _, _, group, relative in specs():
        path = (root / relative).resolve()
        if not path.is_relative_to(root) or sha256(path) != indexed[relative]["sha256"]:
            raise ValueError(f"Dataset file missing, outside root or checksum mismatch: {relative}")
        if indexed[relative]["rows"] <= 0:
            raise ValueError("Dataset file must contain rows")
        with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
            header = next(csv.reader(f))
        columns = [item.strip().split()[0] for item in SCHEMAS[group].split(",")]
        if header != columns:
            raise ValueError(f"Unexpected CSV header: {relative}")
        totals[group] += indexed[relative]["rows"]
    if totals != dict(tracks=expected[0], coop_reports=expected[1], sensor_sites=4, zones=3):
        raise ValueError("Unexpected dataset row-count contract")
    if manifest.get("scale") != scale or manifest.get("distinct_tracks") != expected[2]:
        raise ValueError("Unexpected dataset identity")
    return root, indexed


def load(connect, scale, progress):
    """Each file is loaded atomically via client-side COPY; never server-side file COPY."""
    root, entries = validate(scale)  # Validate every source before the first DB mutation.
    for item_id, table, group, relative in specs():
        progress({"id": item_id, "status": "running"})
        c = connect()
        try:
            # Keep DROP/CREATE/COPY/count atomic per source, including on repeat loads.
            c.autocommit = False
            with c:
                with c.cursor() as q:
                    q.execute(f"DROP TABLE IF EXISTS {table}")
                    q.execute(f"CREATE TABLE {table} ({SCHEMAS[group]}) DISTRIBUTED RANDOMLY")
                    with gzip.open(root / relative, "rt", encoding="utf-8", newline="") as f:
                        q.copy_expert(f"COPY {table} FROM STDIN WITH (FORMAT CSV, HEADER TRUE)", f)
                    q.execute(f"SELECT count(*) FROM {table}")
                    rows = q.fetchone()[0]
                    if rows != entries[relative]["rows"]:
                        raise ValueError(f"Loaded row count mismatch: {relative}")
            progress({"id": item_id, "status": "done", "rows": rows})
        finally:
            c.close()
    return {"message": "30 local CSV files loaded via COPY FROM STDIN; no S3 or PXF",
            "source_mode": "local", "dataset": scale}
