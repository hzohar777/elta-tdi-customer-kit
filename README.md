# ELTA TDI Customer Kit
Installation and handover assets for the **ELTA geospatial demo**: S3-compatible Parquet storage → PXF → Greenplum/PostGIS → spatial and time-correlation queries.

## Start here
- [Kit overview](START_HERE.md)
- [Readiness and outstanding prerequisites](docs/00_READINESS_AND_GAPS.md)
- [Customer configuration worksheet](docs/01_CUSTOMER_WORKSHEET.md)
- [Installation instructions](docs/02_INSTALLATION.md)
- [Presenter runbook and acceptance checks](docs/03_DEMO_RUNBOOK.md)
- [Operations, security and rollback](docs/04_OPERATIONS_SECURITY.md)
- [Source provenance](docs/05_PROVENANCE.md)
- [Validation results and limitations](docs/VALIDATION.md)

After cloning or downloading the repository, open `OPEN_KIT.html` locally for the printable handbook, interactive offline deck, PowerPoint, PDF and English/Hebrew videos. GitHub does not execute the HTML presentation.

## Included
- Configurable demo API/dashboard and reconstructed synthetic live writer.
- Ready-made smoke and presentation-scale Parquet datasets, plus regeneration tooling.
- SQL/bootstrap helpers, configuration templates and installation/preflight scripts.
- Editable PowerPoint, PDF, 36-slide offline HTML deck, videos and narration.
- Offline wheels targeting Linux x86-64 / CPython 3.11.
- File manifest and SHA-256 checksums for the original transfer kit.

## Important limitations
This is **not a turnkey or customer-validated appliance**. Licensed Greenplum/PXF/PostGIS packages, OS/tool prerequisites, customer endpoints, credentials and certificates are not included. The source database was unavailable during packaging; the datasets and live writer are explicitly reconstructed, not original lab exports.

Use a dedicated `elta_demo` database and non-administrator owner. The application binds locally and disables mutations by default. Read the security and installation documents before enabling writes.

The supplied datasets contain synthetic data only. Presentation recordings describe the historical lab; their results and timings are not customer-environment acceptance evidence.

## Local checks
After application setup, run `.venv/bin/python -B -m unittest discover -s tests -v` from the repository root. For deep Parquet checks, install the data requirements and run `.venv/bin/python -B scripts/verify_data.py`.

The original `MANIFEST.json` and `SHA256SUMS` describe the transfer kit before Git initialization; repository metadata, this README and `.gitattributes` are additional. To regenerate the complete inventory, handbook and transfer ZIP, use `scripts/build_transfer.py` with a new output archive path outside the repository.

## Distribution
Keep the repository private. Obtain customer and third-party license/security approval before redistributing the presentation media or dependency wheels. Do not commit customer secrets, certificates, live data or protected configuration.
