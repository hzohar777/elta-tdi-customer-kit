# Validation record — disconnected update, 2026-12-14
## Executed successfully
- **38 automated tests** on the existing isolated macOS ARM / CPython 3.12 environment, Flask 3.1.2 and psycopg2-binary 2.9.10. No new external environment/package installation was performed during this update.
- Local API import/startup without S3/AWS/source-mode settings; default local config and CSV inventory; optional S3 Parquet inventory preserved.
- All 30 local COPY calls exercised with mocked DB connections while reading the actual smoke CSV streams. Explicit file counts, closure and error/transaction-context paths checked. This is **not a real Greenplum COPY test**.
- Corrupt hash/manifest path/invalid scale rejected before DB mutation; incomplete source stage rejected before analytical DROP statements; local reset uses TABLE rather than EXTERNAL TABLE DDL.
- Offline setup rejects --online before invoking pip. Connected wheel staging rejects execution without explicit opt-in. Setup source uses no-index, binary-only resolution and disabled pip version checks. Local preflight does not query PXF capabilities.
- Local CLI plan works without DB credentials or site-packages; --apply without confirmation fails before application/DB import.
- Deep validation of all **60 CSV/gzip files**: hashes, headers, actual row counts, coordinates, per-day dates and distinct track counts.
- Smoke: 8,000 track observations / 2,300 cooperative reports / 200 distinct tracks / 4 sensors / 3 zones.
- Presentation: 2,000,000 / 575,000 / 50,000 / 4 / 3.
- Python AST, Bash syntax, every inline JavaScript block and Git whitespace checks passed. No browser rendering claim is made.
- 36 deck slide references resolve; UI/deck HTML has no external resource references; Markdown links resolve. Historical images/recordings may still describe AWS/lab content.
- Selected credential-pattern screening of repository text and PPTX XML found no AWS key IDs, private-key headers, quoted password/secret assignments or password-bearing PostgreSQL URLs. This is not exhaustive security review and does not interpret audio/images.
## Previously prepared, unchanged dependencies
Nine local wheels target Linux x86-64 CPython 3.11, including optional PyArrow. Initial packaging resolved all nine via pip dry-run/no-index with target-platform flags. The default local path uses Flask/psycopg2 and transitive wheels only; CSV generator/validator needs only Python standard library. Python 3.14 is not supported by the pinned psycopg2 wheel baseline.
## Not executed / not claimed
- No actual Greenplum/PXF/PostGIS installation, live DB COPY/materialization/query/reset, S3 upload or customer/lab mutation.
- No matching Linux-native runtime or clean OS-level network-disabled target installation. Static flags/mocked tests are not that certification.
- No vendor entitlement/media completeness, actual customer OS/CPU/Python compatibility, performance or security/classification sign-off.
- No changes to prior external ZIPs, lab hosts/services, customer environment or system configuration. Only this repository is updated/published.
## Repeat safely
From repo root after app setup: `.venv/bin/python -B -m unittest discover -s tests -v`.
Without third-party libraries or DB: `python3 -B scripts/verify_csv.py` and `python3 -B scripts/load_local.py --scale smoke`.
`python3 -B scripts/build_transfer.py --metadata-only` regenerates in-repo HTML/inventory/checksums, without creating an outside ZIP. Verify with `sha256sum -c SHA256SUMS` (macOS shasum -a 256 -c SHA256SUMS).
Full customer acceptance requires the target inventory and preinstalled platform or separately supplied matching offline vendor/OS/runtime media as listed in offline/PLATFORM_MEDIA_REQUIRED.json.
