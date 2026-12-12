# Operations, security, offline staging and rollback
## Security boundaries
- Bind only to 127.0.0.1 and use SSH tunneling. The demo has no user authentication/TLS/reverse proxy; do not expose port 8899 directly on customer networks. A real remote service requires customer-approved authentication/TLS and hardening first.
- No wildcard CORS. Browser mutations require a custom acknowledgement header and same-origin checks. These are not authorization against a local process/operator.
- Explicit dedicated `elta_demo` DB, dedicated non-admin owner, 10-second connection timeout, 10-minute query timeout. Network/role isolation remains required; the name check is not a full authorization system.
- Write flags default off. Table recreation requires a second flag; monitor actions require a third. Queries may still consume significant resources even when called “read-only”.
- All API sessions use application_name `elta-demo`; monitor cancellation filters by database, role and this label, but that label alone is not a security boundary.
- One API process only: jobs, stage lock and live feed live in memory. Do not use multiple workers or replicas. Restart loses job tracking and stops the synthetic writer; database queries/commits may have completed partially, so inspect state before retrying.
- The original application's error/connection cleanup is demo-grade. Inspect service/database logs and cancel outstanding demo queries after failed stages. No automatic customer-data cleanup is performed.
- Protect credential files and logs, sanitize support bundles, keep credentials/certificates outside this transferable directory, and use the customer's secret-management policy.
## Offline readiness
The included wheelhouse targets Linux x86-64 CPython 3.11. It contains pinned direct packages and resolved transitive wheels at packaging time. Hashes cover them in SHA256SUMS; full wheel filenames/versions are in MANIFEST.json. Obtain customer license/security approval before use.
On the target, `scripts/setup.sh --offline` installs app requirements with `--no-index`. Data is already generated; regeneration additionally needs `pip install --no-index --find-links offline/wheels -r requirements-data.txt` in the chosen venv. The wheelhouse does not install Python, lib-system dependencies, OS, Java, Greenplum, PXF, PostGIS, psql or AWS CLI.
If rebuilding on a connected staging machine, run `scripts/stage_wheels.sh`; adjust platform/Python flags for the real target. Test a clean installation on an identical target image with network disabled. Rebuild hashes/archive after every change.
Do not call this kit fully air-gap ready until all platform/OS/tool media, CAs and dependencies have been approved, staged and tested offline. The static deck does not require a live database; ignore its optional online backup link.
## Troubleshooting
- API health succeeds but tables fail: health is process-only. Run read-only preflight; check DB route/TLS/auth and `live_tracks` bootstrap.
- HTTP 403: disabled flags, missing custom header, or cross-origin request. Use the served dashboard; enable only the approved flags and restart.
- HTTP 409: another background stage owns the process lock. Poll its job and wait.
- PXF formatter/profile missing: DBA verifies the matching PXF installation/DB registration; do not swap PostgreSQL packages into Greenplum.
- S3 read failure: verify exact bucket paths, endpoint, S3 policy, path-style configuration, every PXF host's connectivity and its JVM CA trust. AWS CLI success from the laptop is not sufficient.
- Parquet type mismatch: confirm matching generated files, PXF version and Parquet timestamp support. Start with smoke data. Do not mix World Cup data or both dataset versions.
- `permission denied`: verify dedicated object ownership and release-specific external-table privileges. Do not change API user to gpadmin.
- GiST/append-only/partition DDL errors: the recovered materialization SQL is version-sensitive, uses column-oriented zstd track tables and GiST indexes. Have the DBA check the **actual Greenplum release's** support for this combination. Any approved storage/index adaptation must be re-tested and documented before claiming readiness.
- Correlation too slow: stop/cancel only demo queries, lower dataset size or concurrency and inspect the plan with the DBA. Replicated cooperative data and overlapping synthetic paths can be expensive.
- Live feed not growing: bootstrap table/permissions, inspect `/api/live/status` error, ensure only one API process and verify write flags.
- Old embedded dashboard “View Script” snippets mention stored procedures: these are labeled historical examples. The shipped Python files are authoritative; kit live control uses no stored functions.
## Shutdown and rollback
1. Stop the live feed and wait for it to stop. Finish/cancel outstanding demo-only database jobs using approved procedures.
2. Ctrl-C the foreground API, or have the administrator stop its optional service. Close SSH tunnels.
3. Return protected environment write flags to `no`.
4. Retain logs, acceptance results and as-built settings without credentials.
5. Remove the application venv/directory only if customer policy allows and no required logs are lost.
6. The DBA may remove the **entire dedicated demo database/role** only after verifying target identity, ownership, dependencies and explicit customer approval. No automatic DROP DATABASE or cluster teardown script is supplied.
7. Storage administrators may remove only the isolated synthetic objects/bucket after explicit approval. The uploader never deletes objects, and rollback is not implemented as a blanket S3 delete.
Partial stages commit file-by-file. A failed load is not atomic; correct the issue and recreate/materialize the isolated demo tables rather than assuming a rollback occurred.
