# Disconnected customer readiness worksheet
Complete with ELTA; do not enter passwords.
## Owners and scope
- Customer DBA/platform/network/security contacts and acceptance owner: TBD
- Approved transfer/scanning route, maintenance window and POC scope: TBD
- Existing Greenplum? Version/build/topology/health: TBD
- Existing PostGIS? Matching package on required hosts and active in elta_demo: TBD
- Actual OS/release/CPU, glibc and Python/venv/pip versions: TBD
- Missing-media inventory and customer signature/license approval: see offline/PLATFORM_MEDIA_REQUIRED.json
## Database and runtime
- Dedicated database: elta_demo; dedicated non-admin object owner: TBD
- Coordinator hostname/port, internal DNS/NTP/PKI and server CA file: TBD
- Protected libpq passfile/secret-delivery method: TBD
- Approved app host and browser/tunnel access: TBD
- Expected baseline: Linux x86-64 CPython 3.11; matching app wheels already bundled
- PostGIS in public-visible search path, heap/partition/GiST support and demo DDL rights: DBA to verify
## Local data mode
ELTA_SOURCE_MODE=local, initially ELTA_DATASET=smoke. No bucket/PXF/AWS settings needed. Thirty CSV files become ordinary src_* tables. They consume DB storage in addition to analytical tables. Approve disk/index/temporary-query headroom before presentation-scale loading.
## Network flows — internal only
- Browser to local API/tunnel: loopback TCP 8899.
- Presenter to approved bastion/app host: SSH 22 if tunneling.
- API/loader to coordinator: internal TCP 5432 or approved configured port.
- Greenplum cluster inter-node flows: vendor topology/firewall matrix, not just 5432.
- Approved internal DNS/NTP/PKI/identity services as required by platform policy.
No internet destinations are required by local ingestion or the offline UI. No Airflow/RabbitMQ/OpenMetadata/OpenSearch is required.
## Optional storage path only
If separately demonstrating object storage, identify INTERNAL S3-compatible endpoint, bucket, matching PXF build, credentials/policy and JVM CA trust on every required host. This is not needed for local CSV.
## Go/no-go
Sign off platform/media inventory, dedicated DB, target-wheel compatibility, network/TLS and smoke acceptance before enabling larger loads. Do not activate external repositories to repair missing dependencies inside ELTA.
