#!/usr/bin/env python3
"""
ELTA TDI demo control API, v2: per-file / per-partition progress.

Key design point: a single giant INSERT INTO ... SELECT ... is one Postgres
transaction, so an outside observer sees nothing until it all commits at
once -- no way to show real incremental "filling" for that. So both the
external-table stage and the materialize stage are restructured to work
through the archive one file/day at a time, each committed individually,
which is also what genuinely happened when this file-set was written (one
Parquet file per day per dataset). That gives:
  - 30 real S3 objects: sensor_sites (1) + zones (1) + tracks dt=01..14 (14)
    + coop_reports dt=01..14 (14)
  - The exact same 30 units used again for materialization, each a real,
    separately committed INSERT that a polling connection can actually see.

Run from the approved application host (local source is the default):
  nohup .venv/bin/python3 -u \
    app/elta_control_api.py > elta_api.log 2>&1 &
"""
import os
import re
import concurrent.futures
import threading
import time
import uuid

import psycopg2
from flask import Flask, jsonify, request, send_from_directory
import live_feed
import local_source

DSN = os.environ["ELTA_GP_DSN"]
_target = psycopg2.extensions.parse_dsn(DSN)
if _target.get("dbname") != "elta_demo" or _target.get("user") in ("gpadmin", "postgres", None):
    raise ValueError("Use a dedicated elta_demo database and a non-administrator demo owner")
SOURCE_MODE = os.environ.get("ELTA_SOURCE_MODE", "local")
DATASET = os.environ.get("ELTA_DATASET", "smoke")
if SOURCE_MODE not in ("local", "s3"):
    raise ValueError("ELTA_SOURCE_MODE must be local or s3")
local_source.dataset_root(DATASET)
BUCKET = os.environ.get("ELTA_S3_BUCKET", "")
PXF_SERVER = os.environ.get("ELTA_PXF_SERVER", "elta_s3")
if SOURCE_MODE == "s3" and not re.fullmatch(r"[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]", BUCKET):
    raise ValueError("ELTA_S3_BUCKET must be a valid bucket name without a prefix")
if not re.fullmatch(r"[A-Za-z0-9_-]+", PXF_SERVER):
    raise ValueError("Invalid ELTA_PXF_SERVER")
DAYS = [f"2026-08-{d:02d}" for d in range(1, 15)]  # 14 days, matches the real archive

app = Flask(__name__)


@app.route("/")
def dashboard():
    return send_from_directory(app.static_folder, "index.html")


@app.before_request
def safety_gate():
    if request.method != "POST":
        return None
    if os.environ.get("ELTA_ENABLE_WRITES") != "yes":
        return jsonify(error="Demo writes are disabled; see installation guide"), 403
    if request.headers.get("X-ELTA-Demo") != "approved":
        return jsonify(error="Missing X-ELTA-Demo: approved header"), 403
    origin = request.headers.get("Origin")
    if origin and origin.rstrip("/") != request.host_url.rstrip("/"):
        return jsonify(error="Cross-origin writes are forbidden"), 403
    if request.path in ("/api/step/reset", "/api/step/materialize",
                        "/api/step/create_external"):
        if os.environ.get("ELTA_ALLOW_RESET") != "yes":
            return jsonify(error="Destructive table changes disabled"), 403
    if request.path.startswith("/api/monitor/"):
        if os.environ.get("ELTA_ALLOW_MONITOR_CONTROL") != "yes":
            return jsonify(error="Monitoring control disabled"), 403

JOBS = {}
MAX_WORKERS = max(1, min(8, int(os.environ.get("ELTA_MAX_WORKERS", "2"))))
_emit_lock = threading.Lock()
_stage_lock = threading.Lock()


def db():
    return psycopg2.connect(DSN, application_name="elta-demo", connect_timeout=10,
                           options="-c search_path=public -c statement_timeout=600000")


def source_name(external_name):
    return external_name.replace("ext_", "src_", 1) if SOURCE_MODE == "local" else external_name


def new_job():
    job_id = str(uuid.uuid4())
    JOBS[job_id] = {"state": "running", "started": time.time(), "progress": []}
    return job_id


def background_response(fn):
    job_id = run_bg(fn)
    if job_id is None:
        return jsonify(error="Another stage is running; wait for completion"), 409
    return jsonify(job_id=job_id)


def emit(job_id, item):
    """Append/update one progress entry. `item['id']` identifies the box.
    Thread-safe: multiple worker threads update this concurrently."""
    with _emit_lock:
        prog = JOBS[job_id]["progress"]
        for i, existing in enumerate(prog):
            if existing["id"] == item["id"]:
                prog[i] = item
                return
        prog.append(item)


def finish(job_id, result=None, error=None):
    if error:
        JOBS[job_id]["state"] = "error"
        JOBS[job_id]["error"] = error
    else:
        JOBS[job_id]["state"] = "done"
        JOBS[job_id]["result"] = result
    JOBS[job_id]["elapsed"] = time.time() - JOBS[job_id]["started"]


def run_bg(fn):
    if not _stage_lock.acquire(blocking=False):
        return None
    job_id = new_job()
    def execute():
        try:
            fn(job_id)
        finally:
            _stage_lock.release()
    threading.Thread(target=execute, daemon=True).start()
    return job_id


@app.route("/api/health")
def health():
    return jsonify({"ok": True})


@app.route("/api/config")
def config():
    return jsonify(source_mode=SOURCE_MODE, dataset=DATASET, max_workers=MAX_WORKERS)


@app.route("/api/job/<job_id>")
def job_status(job_id):
    j = JOBS.get(job_id)
    if not j:
        return jsonify({"state": "unknown"}), 404
    out = dict(j)
    if out["state"] == "running":
        out["elapsed"] = time.time() - out["started"]
    return jsonify(out)


@app.route("/api/status")
def status():
    c = db(); cur = c.cursor()
    out = {}
    for t in ["ext_sensor_sites", "ext_zones", "track_points", "coop_points",
              "zones", "sensor_sites", "live_tracks"]:
        t = source_name(t) if t.startswith("ext_") else t
        try:
            cur.execute(f"SELECT count(*) FROM {t}")
            out[t] = cur.fetchone()[0]
        except Exception:
            c.rollback()
            out[t] = None
    c.close()
    return jsonify(out)


@app.route("/api/inventory")
def inventory():
    """The real, static shape of the S3 archive -- used by the frontend to
    draw the box grid up front, before any data has been touched."""
    if SOURCE_MODE == "local":
        return jsonify(items=[{"id": item, "group": group, "label": relative}
                              for item, _, group, relative in local_source.specs()])
    items = [{"id": "sensor_sites", "group": "sensor_sites", "label": "sensor_sites/part-0.parquet"},
             {"id": "zones", "group": "zones", "label": "zones/part-0.parquet"}]
    for d in DAYS:
        items.append({"id": f"tracks_{d}", "group": "tracks", "label": f"tracks/dt={d}/part-0.parquet"})
    for d in DAYS:
        items.append({"id": f"coop_{d}", "group": "coop_reports", "label": f"coop_reports/dt={d}/part-0.parquet"})
    return jsonify({"items": items})


# ---------------------------------------------------------------------------
# Full reset -- wipes every artifact the demo touches so a fresh run starts
# from nothing: stops the live feed, truncates live_tracks, drops the four
# native tables, and drops all 30 PXF external tables.
# ---------------------------------------------------------------------------
def _ext_table_names():
    names = ["ext_sensor_sites", "ext_zones"]
    for d in DAYS:
        names.append(f"ext_tracks_{d.replace('-', '')}")
    for d in DAYS:
        names.append(f"ext_coop_{d.replace('-', '')}")
    return [source_name(name) for name in names]


def _reset_job(job_id):
    try:
        c = db(); c.autocommit = True; cur = c.cursor()

        emit(job_id, {"id": "live_feed", "status": "running"})
        t0 = time.time()
        msg = live_feed.stop()
        emit(job_id, {"id": "live_feed", "status": "done", "rows": msg, "seconds": round(time.time() - t0, 1)})

        emit(job_id, {"id": "live_tracks", "status": "running"})
        t0 = time.time()
        try:
            cur.execute("TRUNCATE TABLE live_tracks")
        except Exception:
            c.rollback()
        emit(job_id, {"id": "live_tracks", "status": "done", "seconds": round(time.time() - t0, 1)})

        for t in ["track_points", "coop_points", "zones", "sensor_sites"]:
            emit(job_id, {"id": t, "status": "running"})
            t0 = time.time()
            cur.execute(f"DROP TABLE IF EXISTS {t}")
            emit(job_id, {"id": t, "status": "done", "seconds": round(time.time() - t0, 1)})

        for name in _ext_table_names():
            box_id = f"drop_{name}"
            emit(job_id, {"id": box_id, "status": "running"})
            t0 = time.time()
            kind = "TABLE" if SOURCE_MODE == "local" else "EXTERNAL TABLE"
            cur.execute(f"DROP {kind} IF EXISTS {name}")
            emit(job_id, {"id": box_id, "status": "done", "seconds": round(time.time() - t0, 1)})

        c.close()
        finish(job_id, result={"message": "Full reset complete -- all native and external demo tables "
                                           "dropped, live_tracks truncated, live feed stopped."})
    except Exception as e:
        finish(job_id, error=str(e))


@app.route("/api/step/reset", methods=["POST"])
def step_reset():
    return background_response(_reset_job)


# ---------------------------------------------------------------------------
# Stage 1: create external tables -- all 30 files read concurrently via a
# thread pool, each worker with its own DB connection (independent PXF reads,
# no shared state between files, so this is safe to parallelize).
# ---------------------------------------------------------------------------
def _create_one_external(job_id, box_id, name, cols, path):
    c = None
    try:
        emit(job_id, {"id": box_id, "status": "running"})
        t0 = time.time()
        c = db(); c.autocommit = True; cur = c.cursor()
        cur.execute(f"DROP EXTERNAL TABLE IF EXISTS {name}")
        cur.execute(f"""
            CREATE EXTERNAL TABLE {name} ({cols})
            LOCATION ('pxf://{BUCKET}/{path}?PROFILE=s3:parquet&SERVER={PXF_SERVER}')
            FORMAT 'CUSTOM' (FORMATTER='pxfwritable_import')
        """)
        cur.execute(f"SELECT count(*) FROM {name}")
        rows = cur.fetchone()[0]
        c.close()
        emit(job_id, {"id": box_id, "status": "done", "rows": rows, "seconds": round(time.time() - t0, 1)})
    except Exception as e:
        emit(job_id, {"id": box_id, "status": "error", "error": str(e)})
    finally:
        if c is not None:
            c.close()


def _create_external_job(job_id):
    try:
        if SOURCE_MODE == "local":
            result = local_source.load(db, DATASET, lambda item: emit(job_id, item))
            finish(job_id, result=result)
            return
        track_cols = ("track_id text, sensor_id text, ts timestamp, lat float8, lon float8, alt_m float8, "
                      "speed_kt float8, heading_deg float8, rcs float8, class_code text, confidence float8")
        coop_cols = ("contact_id text, ts timestamp, lat float8, lon float8, sog float8, cog float8, "
                     "contact_type text, declared_id text")

        tasks = [
            ("sensor_sites", "ext_sensor_sites",
             "sensor_id text, lat float8, lon float8, type text, nominal_range_km float8", "sensor_sites/"),
            ("zones", "ext_zones",
             "zone_id text, name text, zone_class text, geom_wkt text", "zones/"),
        ]
        for d in DAYS:
            tasks.append((f"tracks_{d}", f"ext_tracks_{d.replace('-', '')}", track_cols,
                          f"tracks/dt={d}/part-0.parquet"))
        for d in DAYS:
            tasks.append((f"coop_{d}", f"ext_coop_{d.replace('-', '')}", coop_cols,
                          f"coop_reports/dt={d}/part-0.parquet"))

        with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
            futures = [pool.submit(_create_one_external, job_id, *t) for t in tasks]
            concurrent.futures.wait(futures)

        errors = [p for p in JOBS[job_id]["progress"] if p["status"] == "error"]
        if errors:
            finish(job_id, error=f"{len(errors)} file(s) failed, e.g. {errors[0]}")
        else:
            finish(job_id, result={"message": f"All 30 S3 objects read via PXF ({MAX_WORKERS}-way parallel)"})
    except Exception as e:
        finish(job_id, error=str(e))


@app.route("/api/step/create_external", methods=["POST"])
def step_create_external():
    return background_response(_create_external_job)


# ---------------------------------------------------------------------------
# Stage 2: materialize -- 28 independent per-day loads run concurrently,
# each a real, separately-committed INSERT on its own connection.
# ---------------------------------------------------------------------------
def _load_one_partition(job_id, box_id, target_table, select_cols, ext_table):
    c = None
    try:
        emit(job_id, {"id": box_id, "status": "running"})
        t0 = time.time()
        c = db(); c.autocommit = True; cur = c.cursor()
        cur.execute(f"INSERT INTO {target_table} SELECT {select_cols} FROM {ext_table}")
        inserted = cur.rowcount
        cur.execute(f"SELECT count(*) FROM {target_table}")
        total = cur.fetchone()[0]
        c.close()
        emit(job_id, {"id": box_id, "status": "done", "rows": inserted,
                      "running_total": total, "seconds": round(time.time() - t0, 1)})
    except Exception as e:
        emit(job_id, {"id": box_id, "status": "error", "error": str(e)})
    finally:
        if c is not None:
            c.close()


def _materialize_job(job_id):
    c = None
    try:
        if SOURCE_MODE == "local":
            _, source_entries = local_source.validate(DATASET)
        c = db(); c.autocommit = True; cur = c.cursor()
        if SOURCE_MODE == "local":
            for _, table, _, relative in local_source.specs():
                cur.execute(f"SELECT count(*) FROM {table}")
                if cur.fetchone()[0] != source_entries[relative]["rows"]:
                    raise ValueError("Complete local Stage 1 successfully before materializing")

        for t in ["track_points", "coop_points", "zones", "sensor_sites"]:
            cur.execute(f"DROP TABLE IF EXISTS {t}")

        storage = "WITH (appendonly=false)" if SOURCE_MODE == "local" else "WITH (appendonly=true, orientation=column, compresstype=zstd)"
        cur.execute(f"""
            CREATE TABLE track_points (
              track_id text, sensor_id text, ts timestamp, lat float8, lon float8, alt_m float8,
              speed_kt float8, heading_deg float8, rcs float8, class_code text, confidence float8,
              geog geography(Point,4326)
            ) {storage}
            DISTRIBUTED BY (track_id)
            PARTITION BY RANGE (ts)
            (START ('2026-08-01'::timestamp) INCLUSIVE END ('2026-08-15'::timestamp) EXCLUSIVE
             EVERY (INTERVAL '1 day'), DEFAULT PARTITION extra)
        """)
        cur.execute("""
            CREATE TABLE coop_points (
              contact_id text, ts timestamp, lat float8, lon float8, sog float8, cog float8,
              contact_type text, declared_id text, geog geography(Point,4326)
            ) DISTRIBUTED REPLICATED
        """)
        cur.execute("CREATE TABLE zones (zone_id text, name text, zone_class text, "
                    "geom geometry(Polygon,4326)) DISTRIBUTED REPLICATED")
        cur.execute("CREATE TABLE sensor_sites (sensor_id text, lat float8, lon float8, type text, "
                    "nominal_range_km float8, geog geography(Point,4326)) DISTRIBUTED REPLICATED")

        emit(job_id, {"id": "sensor_sites", "status": "running"})
        t0 = time.time()
        cur.execute("INSERT INTO sensor_sites SELECT sensor_id, lat, lon, type, nominal_range_km, "
                    f"ST_SetSRID(ST_MakePoint(lon, lat), 4326)::geography FROM {source_name('ext_sensor_sites')}")
        cur.execute("SELECT count(*) FROM sensor_sites")
        emit(job_id, {"id": "sensor_sites", "status": "done", "rows": cur.fetchone()[0],
                      "seconds": round(time.time() - t0, 1)})

        emit(job_id, {"id": "zones", "status": "running"})
        t0 = time.time()
        cur.execute("INSERT INTO zones SELECT zone_id, name, zone_class, "
                    f"ST_SetSRID(ST_GeomFromText(geom_wkt), 4326) FROM {source_name('ext_zones')}")
        cur.execute("SELECT count(*) FROM zones")
        emit(job_id, {"id": "zones", "status": "done", "rows": cur.fetchone()[0],
                      "seconds": round(time.time() - t0, 1)})
        c.close()

        # The 28 per-day loads (14 track_points partitions + 14 coop_points
        # batches) are fully independent -- different partitions/no shared
        # rows -- so they run concurrently, each on its own connection.
        tasks = []
        for d in DAYS:
            tasks.append((f"tracks_{d}", "track_points",
                          "track_id, sensor_id, ts, lat, lon, alt_m, speed_kt, heading_deg, rcs, "
                          "class_code, confidence, ST_SetSRID(ST_MakePoint(lon, lat), 4326)::geography",
                          source_name(f"ext_tracks_{d.replace('-', '')}")))
        for d in DAYS:
            tasks.append((f"coop_{d}", "coop_points",
                          "contact_id, ts, lat, lon, sog, cog, contact_type, declared_id, "
                          "ST_SetSRID(ST_MakePoint(lon, lat), 4326)::geography",
                          source_name(f"ext_coop_{d.replace('-', '')}")))

        with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
            futures = [pool.submit(_load_one_partition, job_id, *t) for t in tasks]
            concurrent.futures.wait(futures)

        errors = [p for p in JOBS[job_id]["progress"] if p["status"] == "error"]
        if errors:
            finish(job_id, error=f"{len(errors)} partition(s) failed, e.g. {errors[0]}")
            return

        c = db(); c.autocommit = True; cur = c.cursor()
        emit(job_id, {"id": "indexes", "status": "running"})
        t0 = time.time()
        cur.execute("CREATE INDEX track_points_geog_gix ON track_points USING GIST (geog)")
        cur.execute("CREATE INDEX coop_points_geog_gix ON coop_points USING GIST (geog)")
        cur.execute("CREATE INDEX zones_geom_gix ON zones USING GIST (geom)")
        cur.execute("CREATE INDEX sensor_sites_geog_gix ON sensor_sites USING GIST (geog)")
        cur.execute("ANALYZE track_points; ANALYZE coop_points; ANALYZE zones; ANALYZE sensor_sites")
        index_seconds = round(time.time() - t0, 1)
        emit(job_id, {"id": "indexes", "status": "done", "seconds": index_seconds})

        cur.execute("SELECT count(*) FROM track_points")
        tp = cur.fetchone()[0]
        cur.execute("SELECT count(*) FROM coop_points")
        cp = cur.fetchone()[0]
        c.close()
        finish(job_id, result={"track_points": tp, "coop_points": cp, "index_seconds": index_seconds})
    except Exception as e:
        finish(job_id, error=str(e))
    finally:
        if c is not None:
            c.close()


@app.route("/api/step/materialize", methods=["POST"])
def step_materialize():
    return background_response(_materialize_job)


# ---------------------------------------------------------------------------
# Beat queries (unchanged from v1)
# ---------------------------------------------------------------------------
@app.route("/api/step/zone_incursion", methods=["POST"])
def step_zone_incursion():
    c = db(); c.autocommit = True; cur = c.cursor()
    t0 = time.time()
    cur.execute("""
        SELECT z.zone_id, z.name, count(*) AS incursions
        FROM track_points t JOIN zones z ON ST_Intersects(t.geog::geometry, z.geom)
        GROUP BY z.zone_id, z.name ORDER BY z.zone_id
    """)
    rows = [{"zone_id": r[0], "name": r[1], "incursions": r[2]} for r in cur.fetchall()]
    elapsed = round(time.time() - t0, 2)
    c.close()
    return jsonify({"rows": rows, "seconds": elapsed})


@app.route("/api/step/range_ring", methods=["POST"])
def step_range_ring():
    sensor_id = request.args.get("sensor_id", "SNS-01")
    c = db(); c.autocommit = True; cur = c.cursor()
    t0 = time.time()
    cur.execute("""
        SELECT t.track_id, t.class_code, min(ST_Distance(t.geog, s.geog)) AS cpa_m
        FROM track_points t, sensor_sites s
        WHERE s.sensor_id = %s AND ST_DWithin(t.geog, s.geog, 25000)
        GROUP BY t.track_id, t.class_code ORDER BY cpa_m ASC LIMIT 10
    """, (sensor_id,))
    rows = [{"track_id": r[0], "class_code": r[1], "cpa_m": round(r[2], 1)} for r in cur.fetchall()]
    elapsed = round(time.time() - t0, 2)
    c.close()
    return jsonify({"sensor_id": sensor_id, "rows": rows, "seconds": elapsed})


def _correlation_job(job_id):
    try:
        c = db(); c.autocommit = True; cur = c.cursor()
        cur.execute("SET optimizer = off;")
        t0 = time.time()
        cur.execute("""
            WITH matched_tracks AS (
              SELECT DISTINCT t.track_id FROM track_points t
              WHERE EXISTS (
                SELECT 1 FROM coop_points c
                WHERE ST_DWithin(t.geog, c.geog, 500)
                  AND abs(extract(epoch FROM t.ts - c.ts)) <= 120
              )
            )
            SELECT
              (SELECT count(DISTINCT track_id) FROM track_points) AS total_tracks,
              (SELECT count(*) FROM matched_tracks) AS matched_tracks,
              (SELECT count(DISTINCT track_id) FROM track_points) - (SELECT count(*) FROM matched_tracks)
                AS unmatched_tracks
        """)
        total, matched, unmatched = cur.fetchone()
        elapsed = round(time.time() - t0, 1)
        c.close()
        finish(job_id, result={"total_tracks": total, "matched_tracks": matched,
                                "unmatched_tracks": unmatched, "seconds": elapsed})
    except Exception as e:
        finish(job_id, error=str(e))


@app.route("/api/step/correlation", methods=["POST"])
def step_correlation():
    return background_response(_correlation_job)


# ---------------------------------------------------------------------------
# Live feed + monitoring (unchanged from v1)
# ---------------------------------------------------------------------------
@app.route("/api/live/start", methods=["POST"])
def live_start():
    return jsonify(message=live_feed.start(db))


@app.route("/api/live/stop", methods=["POST"])
def live_stop():
    return jsonify(message=live_feed.stop())


@app.route("/api/live/status")
def live_status():
    c = db(); c.autocommit = True; cur = c.cursor()
    cur.execute("SELECT count(*), max(ts) FROM live_tracks")
    count, max_ts = cur.fetchone()
    c.close()
    return jsonify({
        **live_feed.status(),
        "live_tracks_count": count, "latest_ts": max_ts.isoformat() if max_ts else None,
    })


@app.route("/api/monitor/activity")
def monitor_activity():
    c = db(); c.autocommit = True; cur = c.cursor()
    cur.execute("""
        SELECT pid, usename, state, extract(epoch FROM now() - query_start) AS running_for,
               left(query, 140) AS query
        FROM pg_stat_activity
        WHERE state = 'active' AND query NOT ILIKE '%pg_stat_activity%'
          AND datname = current_database() AND usename = current_user
          AND application_name = 'elta-demo'
        ORDER BY query_start
    """)
    rows = [{"pid": r[0], "usename": r[1], "state": r[2], "running_for": round(r[3] or 0, 1),
             "query": r[4]} for r in cur.fetchall()]
    c.close()
    return jsonify({"rows": rows})


@app.route("/api/monitor/kill/<int:pid>", methods=["POST"])
def monitor_kill(pid):
    c = db(); c.autocommit = True; cur = c.cursor()
    cur.execute("""SELECT pg_cancel_backend(pid) FROM pg_stat_activity
                   WHERE pid = %s AND datname = current_database()
                     AND usename = current_user AND application_name = 'elta-demo'
                     AND pid <> pg_backend_pid()""", (pid,))
    row = cur.fetchone()
    ok = bool(row and row[0])
    c.close()
    return jsonify({"pid": pid, "cancelled": ok})


@app.route("/api/monitor/fire_runaway", methods=["POST"])
def fire_runaway():
    def _runaway():
        c = db(); c.autocommit = True; cur = c.cursor()
        cur.execute("""
            SELECT DISTINCT t.track_id FROM track_points t
            WHERE NOT EXISTS (
              SELECT 1 FROM coop_points c
              WHERE ST_DWithin(t.geog, c.geog, 500)
                AND abs(extract(epoch FROM t.ts - c.ts)) <= 120
            )
        """)
        cur.fetchall()
        c.close()
    threading.Thread(target=_runaway, daemon=True).start()
    return jsonify({"message": "Runaway query fired in background -- check monitoring in a couple seconds"})


if __name__ == "__main__":
    app.run(host=os.environ.get("ELTA_BIND", "127.0.0.1"),
            port=int(os.environ.get("ELTA_PORT", "8899")), threaded=True)
