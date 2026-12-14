# Operations, security and rollback — disconnected deployment
## Boundaries
Bind API to 127.0.0.1; use an approved tunnel or separately secured authenticated gateway. This demo has no production authentication/TLS stack. No wildcard CORS; POST acknowledgement/origin/write flags are not substitutes for OS/network/role isolation.
Dedicated elta_demo and non-admin owner only. Local mode requires no cloud settings; it validates source-file allowlist/headers/hashes and checks counts before analytic replacement. Each local source load is a transaction; the full 30-file load and materialization are NOT atomic. Stage errors can leave partial state; correct the issue and rerun on the isolated demo, not on customer data.
One API process, one operator: in-memory jobs/locks/live writer do not coordinate across processes or survive restart. Do not run the CLI loader with the API active. DB connections use application_name=elta-demo, 10-second connect timeout, 10-minute statement timeout. Monitoring filters own DB/user/app; the application label alone is not an authorization boundary.
Protect secrets/certificates outside the transferable kit, pass credentials through approved libpq/secret mechanisms, redact support logs and do not publish customer configuration/data to GitHub. All platform installs require the customer's DBA/security process.
## Strict offline installation
scripts/setup.sh accepts offline only. It resolves binary packages from offline/wheels, uses --no-index, disables pip version checks and rejects --online. It does not invoke yum/dnf/apt/npm/docker or download Python/OS/platform packages. Existing Python/pip/venv and compatible Linux x86-64 CPython 3.11 are prerequisites. Wrong target/missing wheel must fail, not use an internet fallback.
Connected staging tools are separate and explicit opt-in. They are never a customer install step. Before transfer verify signatures/licenses and inventory of vendor/OS/runtime packages if those components are missing. Do not enable external repositories inside ELTA.
The old Parquet/S3 assets are optional. PyArrow is unnecessary for CSV generation/verification/loading. Static presentations use local assets; historical references in pictures/recordings are not live network dependencies.
## Troubleshooting
- Health OK, DB fails: health is process-only; run preflight and check internal network, TLS/CA, protected authentication, dedicated role/database and PostGIS.
- Local CSV checksum/header/path failure: use the full approved repo copy, check SHA256SUMS and dataset identity; do not bypass integrity checks.
- Stage 2 source count failure: complete Stage 1 with the same selected dataset first; it intentionally checks before dropping analytics.
- 403: write/recreation/monitor flags, acknowledgement header or origin. Restart after protected environment changes. Use the served dashboard, not file://.
- 409: wait for the current background stage; do not start another loader process to bypass the lock.
- COPY error: confirm UTF-8/header columns, owner rights, supported GP COPY syntax and complete files. Data flows over the DB connection, not through server-side file paths or COPY PROGRAM.
- Partition/GiST DDL error: DBA checks exact GP/PostGIS version. Local mode uses heap storage; optional recovered S3 DDL uses column-oriented zstd and needs independent compatibility validation.
- Correlation slow: lower dataset/concurrency, inspect plans with DBA, cancel only demo jobs. Replicated cooperative data and overlapping synthetic paths can be expensive.
- Live not growing: bootstrap sql/01_bootstrap.sql, inspect /api/live/status error, writer flags and table ownership.
- PXF errors in local mode: unexpected; verify ELTA_SOURCE_MODE=local. PXF troubleshooting only applies to separately enabled S3 mode.
## Shutdown / rollback
Stop live writer; finish/cancel only approved demo DB jobs; stop API/CLI/tunnel; restore write flags=no. Preserve sanitized logs/acceptance/as-built evidence. No automatic cluster teardown, DROP DATABASE or S3 deletion script is provided. DBA removes dedicated demo objects/database/role only after explicit target/ownership/customer approval. System/platform package rollback follows vendor/customer procedure, not this application script.
## Repeatable in-repo metadata
Use python3 -B scripts/build_transfer.py --metadata-only to regenerate handbook, inventory and checksums without an archive. This repository update does not modify previous external transfer ZIPs or any lab/customer system.
