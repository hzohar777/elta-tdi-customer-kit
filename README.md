# ELTA TDI — disconnected customer kit
**Default: local CSV → Greenplum/PostGIS. No Amazon, S3, PXF, internet package index or CDN is required by this path.**

## Start here
- [מדריך התקנה מלא בעברית לסביבה מנותקת](docs/06_AIRGAP_HE.md)
- [Installation procedure](docs/02_INSTALLATION.md)
- [Readiness and gaps](docs/00_READINESS_AND_GAPS.md)
- [Customer worksheet](docs/01_CUSTOMER_WORKSHEET.md)
- [Presenter runbook and acceptance](docs/03_DEMO_RUNBOOK.md)
- [Operations and security](docs/04_OPERATIONS_SECURITY.md)
- [Provenance](docs/05_PROVENANCE.md) · [Validation](docs/VALIDATION.md)

Copy the complete repository through the customer's approved transfer process. No Git/GitHub access is needed inside the disconnected network. Open `OPEN_KIT.html` locally for the printable handbook and existing presentations/videos. GitHub does not execute the HTML deck.

## What is included
- Application source, configurable dashboard, reconstructed synthetic live writer and offline-only Python setup.
- Ready-made **CSV/gzip source files** in `data/csv/smoke` and `data/csv/presentation`, plus a Python-standard-library generator and deep verifier.
- Smoke: 8,000 track observations, 2,300 cooperative reports, 200 distinct tracks. Presentation: 2,000,000 observations, 575,000 reports, 50,000 tracks. Both have 4 sensors and 3 zones.
- Source CSV is streamed through `COPY FROM STDIN` into real `src_*` staging tables. The Coordinator distributes data; do not copy files to individual Segments. Stage 2 creates spatial analytical tables/indexes.
- SQL, guarded CLI loader, preflight, templates, editable PPTX/PDF, 36-slide offline deck and English/Hebrew videos.
- Local Python wheels for Linux x86-64 CPython 3.11. No PyArrow is needed for local CSV loading/generation.
- Original Parquet datasets and optional S3-compatible/PXF code remain available, but are **not required**.

## Platform: installed vs missing
If Greenplum and PostGIS are present, verify them; do not reinstall the cluster. If PostGIS is missing, obtain a vendor-supported package matching the actual Greenplum/OS/architecture and all dependencies before transfer, then have the DBA install/activate it. If Greenplum is missing, the licensed platform must be provisioned separately from approved offline media using its version-specific guide. Full conditional instructions are in the Hebrew and English guides.
**Greenplum/PostGIS/OS/Python installers are not bundled.** See `offline/PLATFORM_MEDIA_REQUIRED.json`. They cannot be generated from demo source. This is not a certified bare-machine air-gap appliance, and target OS/Python versions remain unconfirmed.

## Safety and verification
Use only dedicated `elta_demo`, a non-admin owner, protected credentials and an internal/local connection. Writes/table replacement/monitor control default off. No customer data or credentials belong in GitHub.
After app setup run `.venv/bin/python -B -m unittest discover -s tests -v`. Deep source validation: `python3 -B scripts/verify_csv.py` (standard library only). Load plan without a DB connection: `python3 -B scripts/load_local.py --scale smoke`.
The included recordings describe the historical S3 lab, not the local-source run or customer measurements. Data and live writer are explicitly reconstructed. Real Greenplum/target acceptance is still required.

## Repository-only metadata update
`python3 -B scripts/build_transfer.py --metadata-only` regenerates the handbook, file inventory and checksums **inside this repository**, without creating an external ZIP. `SHA256SUMS` covers every distributable file except itself and Git metadata. Never distribute customer credentials or platform packages without their separate approvals.
