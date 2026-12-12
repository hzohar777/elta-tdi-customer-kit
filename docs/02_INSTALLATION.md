# Installation — ordered procedure
Run these steps only after completing the readiness worksheet. Examples assume Bash on an approved Linux x86-64 app host, CPython 3.11, kit at `/opt/elta-demo` and a **new isolated database**. Adjust paths with customer approval. This document does not authorize changes to production.
## 1. Verify the transfer
From the kit root, run `sha256sum -c SHA256SUMS` (on macOS use `shasum -a 256 -c SHA256SUMS`). Review `docs/VALIDATION.md` and all unresolved readiness items.
## 2. Install the licensed platform separately
The customer/platform team installs its licensed Greenplum/TDI release following the version-specific vendor procedure, including coordinator/segments, service accounts, OS/kernel/storage/network settings and cluster validation. Install matching PostGIS and PXF packages, configure/initialize PXF on every required host and register its formatter/extension in the demo database as prescribed by that release. Verify `s3:parquet` support.
There is no safe generic Greenplum installer in this kit. A controller OVA alone is not a substitute for the selected data-platform installation. Never run PostgreSQL-only DDL as a replacement: this app uses Greenplum distribution and partitioning.
## 3. Create the isolated database and owner (DBA)
Provision `elta_demo`, owned by a dedicated non-admin role. Deny unrelated users access. Install PostGIS in the schema visible through `search_path=public`; register PXF in this database and grant the exact version-specific external-table capabilities required by the dedicated owner. Grant database/schema create/use and ownership of its demo objects, not platform superuser.
Verify privileges by creating a disposable object in the isolated database using the dedicated role, then removing it. Do not grant `gpadmin` to make a permissions error disappear. The API refuses `gpadmin`/`postgres`, and requires `dbname=elta_demo` explicitly in its DSN.
## 4. Configure S3-compatible storage and PXF
Have the storage team provision a dedicated bucket. Configure the `elta_s3` server (or chosen `ELTA_PXF_SERVER`) using `config/pxf-s3-site.xml.example`, replacing endpoint and confirming its keys against the installed PXF version. Configure the vendor-approved credential provider on all relevant PXF hosts. Install the customer CA into the truststore used by the PXF JVM; OS/AWS trust alone is not enough.
Synchronize/reload PXF using the release-specific vendor procedure. Test endpoint/DNS/TLS/access from **every PXF host**, not just from the laptop. Keep TLS verification enabled. Do not embed access keys in this distributed kit.
## 5. Configure the application environment
Copy `config/customer.env.example` to a protected location outside the kit; set its permissions to 600. Set the actual coordinator hostname/port, explicit dedicated database/owner, verified SSL settings, CA path, bucket, PXF server and S3 endpoint/profile. Defaults keep all writes off.
Provide database credentials through a protected libpq passfile (`PGPASSFILE`) or approved secret injection. Do not put passwords on command lines, in DSNs, in shell history or into this handover folder.
Source the protected shell environment in the terminal used below. For an optional systemd service, use a separate protected file of `KEY=value` entries **without `export`**; the shell template is not directly systemd-compatible.
## 6. Install app dependencies
From the kit root run `bash scripts/setup.sh --offline`. This uses only staged wheels and installs Flask/psycopg2 into `.venv`. The supplied wheelhouse targets Linux x86-64 CPython 3.11. On a different architecture/Python version, stage the correct approved wheels first.
For an approved connected installation, `bash scripts/setup.sh --online` is available. Python/venv/pip must already be installed. No OS packages are installed by the script.
Run `.venv/bin/python scripts/preflight.py`. It performs read-only DB/extension checks, not a full PXF read. Missing live table before bootstrap is informational. Resolve all other issues.
## 7. Bootstrap the reconstructed live table
With a vendor-supported `psql` client and protected authentication, run `psql "$ELTA_GP_DSN" -v ON_ERROR_STOP=1 -f sql/01_bootstrap.sql` as the dedicated demo owner. The DSN must contain **no password**. This creates only `live_tracks` and its timestamp index. Other tables are created by the staged demo workflow.
The customer build uses the Python live writer; do not install guessed `start_live_feed()`/`stop_live_feed()` functions or the unavailable lab poller.
## 8. Upload the smoke dataset (explicit customer change)
First verify the approved S3 profile and permission using the customer storage procedure. Run `.venv/bin/python scripts/upload_data.py --dataset data/smoke` to inspect the plan; this makes no network call and no changes.
Only after approval run `.venv/bin/python scripts/upload_data.py --dataset data/smoke --apply --confirm-bucket "$ELTA_S3_BUCKET"`. It checks that the bucket already exists and uploads exactly 30 objects, overwriting matching keys. It does not create buckets or delete objects. Select **one** dataset: both variants use the same object names. `DATASET.json` is a local manifest and is not uploaded.
If AWS CLI is not approved, use the approved S3 transfer tool to copy only the four top-level dataset directories to the bucket root, preserving case and paths. The app expects `tracks/dt=2026-08-01/part-0.parquet` etc. Bucket prefixes are not configurable.
## 9. Start in read-only-safe mode
With all write flags still `no`, run `bash scripts/start.sh` and leave it running. Open `http://127.0.0.1:8899/` on the API host, or establish an approved tunnel from the presenter laptop: `ssh -N -L 8899:127.0.0.1:8899 USER@APP_HOST`.
Open the same localhost URL on the laptop. Do not open the live HTML dashboard as a `file://` page; it now calls its own origin. `/api/health` checks the API process only, not DB/PXF readiness.
## 10. Enable the approved isolated demo and test
Stop the foreground API with Ctrl-C. In the protected environment set `ELTA_ENABLE_WRITES=yes` and `ELTA_ALLOW_RESET=yes`, source it and restart. Leave `ELTA_ALLOW_MONITOR_CONTROL=no` unless query cancellation/load demonstration is approved.
Follow `03_DEMO_RUNBOOK.md`: create/read external tables, wait for success, materialize, wait for success, then queries/live feed. Reset and materialize **drop demo tables**. Do not use them for upgrades or against real data.
## 11. Scale only after smoke sign-off
Stop the live feed. Upload `data/presentation` using the same explicit uploader procedure, then recreate external tables and materialize. Expected track rows: 2,000,000; cooperative rows: 575,000; distinct tracks: 50,000; sensors: 4; zones: 3. Timings and correlation outcomes will differ from the recorded lab.
## 12. Handover
Record actual platform versions, installed paths, endpoints, certificates/credential-delivery method, package inventory, test outcomes and owner sign-off without secrets. Return write flags to `no` when not presenting. Use the optional service template only after local startup is verified; the Flask demo remains local-only and is not production-hardened.
