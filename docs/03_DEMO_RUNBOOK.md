# Presenter runbook and acceptance
## Story
Synthetic sensor detections and cooperative position reports arrive as Parquet in S3-compatible storage. PXF exposes 30 objects without materializing them; Greenplum then materializes, distributes and spatially indexes them. PostGIS answers zone-incursion, range/closest-point and spatio-temporal correlation questions. A separately reconstructed synthetic writer demonstrates live ingestion and monitoring.
## Before the meeting
Verify transfer integrity, customer readiness and installed platform. Keep the PPTX/PDF, offline HTML deck and videos available as a fallback. Know which dataset is loaded; do not show recorded timings as measurements from ELTA. Use a dedicated database and have the DBA present for the first run.
## Live order
1. Open the dashboard through its local/tunneled API origin.
2. Confirm the intended isolated target with the operator. Writes/recreation must be explicitly enabled; monitoring control can stay disabled.
3. Optional Initialize/Reset: **destructive**, drops four native and thirty external tables, truncates live data and stops the writer. Use only on the dedicated demo database. Wait for its background job to finish.
4. Stage 1 — Create/Refresh External Tables: reads all 30 objects via PXF. Every item must finish successfully. Zero row counts are not assumed failures, but supplied datasets should have nonempty daily files.
5. Stage 2 — Materialize: drops/recreates and loads four native tables, then builds spatial indexes and analyzes. Wait for success before queries. Track data is distributed by ID and partitioned daily; cooperative/reference data is replicated.
6. Zone Incursion: explain point/polygon intersection; inspect results rather than promising specific counts.
7. Range Ring/CPA: select SNS-01 through SNS-04; show nearest tracks within 25 km.
8. Correlation: explain match conditions, distance ≤500 m and time difference ≤120 seconds. It runs in a background job. The API sets optimizer off for this query and a 10-minute statement timeout. Do not start another stage until completion.
9. Live Feed: Start, observe row count/latest timestamp increase, then Stop. This kit generates 20 synthetic observations about every 2 seconds locally and retains 15 minutes. It is not an S3 event-stream reproduction.
10. Monitoring: lists only active queries belonging to this demo owner/application/database. If separately approved, enable monitor control and demonstrate a query cancellation. Never cancel arbitrary production sessions.
11. Stop the feed, return write flags to `no` and restart/stop the API.
## Acceptance evidence
- Integrity checks pass; preflight has no unresolved issues.
- PXF sees exactly 30 objects, correct layout/schema and successful reads from all participating hosts.
- Small dataset: track_points 8,000; coop_points 2,300; distinct tracks 200; zones 3; sensors 4.
- Larger dataset: track_points 2,000,000; coop_points 575,000; distinct tracks 50,000; zones 3; sensors 4.
- Run `sql/02_acceptance.sql` with the dedicated owner. Confirm no invalid coordinates/geometries and expected GiST index definitions. Index catalog counts may vary by partition implementation.
- Zone/range requests return successful structured results. Correlation returns `matched_tracks + unmatched_tracks = total_tracks`; do not assume exactly half unmatched because spatial paths can overlap.
- Live count/latest timestamp advances while active and stops advancing after Stop. Existing rows remain until reset or the next retention sweep.
- Disabled mutation headers/flags yield HTTP 403; concurrent background stages yield HTTP 409; monitoring cannot cancel outside the demo owner/database/app scope.
- Record actual timings and hardware; no original-lab performance commitment.
## API quick reference
GET `/api/health`, `/api/inventory`, `/api/status`, `/api/job/<id>`, `/api/live/status`, `/api/monitor/activity`.
POST `/api/step/reset`, `/api/step/create_external`, `/api/step/materialize`, `/api/step/zone_incursion`, `/api/step/range_ring`, `/api/step/correlation`, `/api/live/start`, `/api/live/stop`.
Restricted POST `/api/monitor/fire_runaway`, `/api/monitor/kill/<pid>`.
All POST calls require `X-ELTA-Demo: approved` plus enabled server flags. This header is a browser-safety acknowledgement, **not authentication**. The dashboard adds it automatically.
Background stages return `job_id`; poll `/api/job/<id>` until `state` is `done` or `error`. Do not treat HTTP 200 on job submission as successful loading.
