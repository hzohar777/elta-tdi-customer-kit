# Customer readiness worksheet
Complete these fields with ELTA before installation; do not put passwords here.
## Ownership and approvals
- Customer technical owner / DBA / storage / network / security contacts: TBD
- Approved POC scope and acceptance owner: TBD
- Maintenance/demo window, transfer method and scanning approval: TBD
- Internet restricted or fully air-gapped? Approved dependency-staging route: TBD
- OS / CPU architecture / Python version: proposed Linux x86-64, CPython 3.11; confirm.
## Platform
- Licensed TDI and Greenplum versions/builds and vendor deployment guide: TBD
- Coordinator/standby/segment inventory, sizing, storage policy and headroom: TBD
- Vendor-approved PXF version, deployment topology, config directory and Java truststore: TBD
- PostGIS package version, extension schema and GiST support: TBD
- Database hostname/port: TBD / 5432
- Database: `elta_demo` (dedicated, newly created)
- Non-admin object owner: `elta_demo` or customer-approved dedicated name
- SSL mode / CA / certificate hostname / credential delivery: TBD
- DBA approval for demo owner DDL, PXF external-table creation, PostGIS execution and own-session cancellation: TBD
## Object storage
- Product/version and S3-compatible endpoint: TBD
- Dedicated existing bucket: proposed `elta-demo`
- TLS CA/certificate hostname and path-style compatibility: TBD
- App/staging uploader profile: TBD; no credentials in this worksheet.
- PXF credential provider/secret delivery on every participating host: TBD
- Policy: PXF read/list only; uploader put/list only as approved; no blanket admin/delete rights.
- Select exactly one dataset per bucket root: smoke OR presentation. They use the same 30 keys.
## Network flows
- Presenter browser → local SSH tunnel: TCP 8899, loopback only.
- Presenter → approved bastion/app host: SSH 22, if using the recommended tunnel.
- API host → Greenplum coordinator: TCP 5432 or approved configured port.
- Greenplum/PXF hosts → object endpoint: HTTPS 443 or actual configured port.
- Staging/uploader host → object endpoint: same HTTPS endpoint.
- Greenplum cluster internode ports and PXF service ports: use the approved vendor topology/firewall matrix; do not assume only 5432 is sufficient.
- DNS/NTP/PKI/identity/dependency mirror: customer-approved ports/endpoints.
No Airflow, RabbitMQ, OpenMetadata or OpenSearch is required by this ELTA demo application. Those belonged to other lab demos.
## Capacity
Record CPU/RAM/disk for app host and Greenplum segments and measure a smoke load. The application uses 2 concurrent loads by default, configurable up to 8. Native geospatial columns, GiST indexes, replication of cooperative data and temporary query space can exceed compressed Parquet size substantially. Replication increases storage on every segment. Do not size from MP4 or Parquet size alone; have the DBA approve presentation-scale capacity.
## Go/no-go
Do not enable writes until the customer confirms the dedicated database, object ownership, bucket isolation, network/TLS, packages, backup/rollback expectations and demo window. Obtain sign-off after smoke acceptance before loading the larger dataset.
