# Presenter runbook and acceptance — local mode
## Accurate story
Local fictitious CSV files are streamed into Greenplum source tables using COPY FROM STDIN, then materialized into spatial analytical tables. This demonstrates ingestion, MPP analytics, PostGIS queries and a separate synthetic live writer. It does NOT demonstrate PXF/S3 federation. Recordings/decks describe the historical S3 lab, not current target evidence.
## Run order
1. Verify platform/media, target role/database, integrity checks, preflight and selected dataset; keep the offline deck/videos as fallback.
2. Explicitly enable write/recreation flags after DBA approval. Use one API process, no concurrent CLI loaders.
3. Optional Reset is destructive: stops writer, truncates live data, drops four analytical tables and the 30 active-mode source objects. Wait for done.
4. Stage 1: **Load Local Source Files**. All 30 CSV files must load successfully. These are real src_* tables; no external objects are read.
5. Stage 2: materialize into track_points / coop_points / zones / sensor_sites, enrich spatial types, create GiST indexes and analyze. Local track storage is heap with daily partitions. Wait for done.
6. Zone incursion: inspect point/polygon intersections. Range/CPA: choose SNS-01..04, nearest tracks within 25 km. Correlation: ≤500 m and ≤120 seconds, background job with optimizer off and 10-minute query timeout. Do not promise recorded timings or exactly half unmatched.
7. Optional Live: 20 locally generated synthetic observations approximately every 2 seconds, 15-minute retention. Bootstrap live_tracks first; Start/Stop is not S3 polling.
8. Monitoring shows this owner/database/application only. Load-generation/cancellation controls remain disabled unless explicitly approved. Never cancel unrelated sessions.
9. Stop feed and API or restore flags=no. Retain sanitized evidence.
## Acceptance
For an optional psql-only query walkthrough after loading, use `sql/03_demo_queries.sql`. It is read-only, uses no external sources and should be run on smoke data first.
- All source hashes/headers and deep CSV checks pass. Stage 1 completes all 30 ordinary local source tables.
- Smoke: 8,000 track observations / 2,300 cooperative reports / 200 distinct tracks / 4 sensors / 3 zones.
- Presentation: 2,000,000 / 575,000 / 50,000 / 4 / 3.
- sql/02_acceptance.sql: expected counts, no invalid coordinates/geometries, spatial indexes present. Catalog index totals vary by partition implementation.
- Zone/range return structured results; correlation matched+unmatched equals total. Timings/hardware are recorded from the actual customer test.
- Live timestamp/count advances then stops after Stop. Bootstrap-missing live functions are not silently treated as available.
- Disabled writes/header/origin checks yield 403; background contention yields 409. Cancellation is scoped to own demo sessions.
## API
GET /api/health is process-only; /api/config reports actual mode/dataset. GET /api/inventory, /api/status, /api/job/<id>, /api/live/status, /api/monitor/activity.
POST stage/reset/create_external/materialize/query and live routes retain the original API names for compatibility. In local mode **/api/step/create_external loads local source tables**, despite its historical route name. POST requires X-ELTA-Demo: approved, enabled server flags and appropriate origin. The custom header is acknowledgement, not authentication.
Poll jobs to done/error. Do not confuse submission with completed data loading. Optional mode=s3 is separately documented; UI labels follow /api/config.
