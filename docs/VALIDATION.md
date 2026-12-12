# Validation record — 2026-12-12
## Executed successfully
- **18 automated tests** using Flask test client / unittest on macOS ARM, CPython 3.12, Flask 3.1.2, psycopg2-binary 2.9.10. No live DB needed; all database actions mocked or forbidden during these tests.
- Python source AST parsing, Bash syntax checks, inline JavaScript `node --check` (3 blocks) and PXF template XML parsing.
- All 36 deck slide-manifest references exist, all local HTML resource links resolve, and no external resource references were found in the offline deck HTML.
- Deep reading of all 60 Parquet files, exact manifest row counts, distinct track counts, coordinate bounds, per-file date/partition agreement and nonempty daily objects.
- Smoke: 8,000 track points / 2,300 cooperative reports / 200 tracks / 4 sensors / 3 zones.
- Presentation: 2,000,000 track points / 575,000 cooperative reports / 50,000 tracks / 4 sensors / 3 zones.
- Operational app/scripts/config/SQL contain no original lab IP prefix. Dashboard requests use the API origin.
- Selected credential-pattern screening of text and PPTX XML found no matches for AWS key IDs, private-key headers, quoted password/secret assignments or password-bearing PostgreSQL URLs. This is a pattern screen, **not** a comprehensive security review; it does not interpret audio or images.
- Nine offline wheels staged for Linux x86-64 CPython 3.11, including app and data-generator dependencies. A pip dry-run with `--no-index`, explicit target-platform/Python flags and `--ignore-installed` resolved all nine packages successfully using only the bundled wheelhouse.
## Adaptations and issues encountered
The Mac's default Python was 3.14; the pinned psycopg2 2.9.10 had no matching wheel and source compilation failed due to unavailable OpenSSL linker configuration. No system Python packages were changed. Validation moved to an isolated CPython 3.12 venv and passed. The documented customer baseline remains **CPython 3.11 on Linux x86-64**, not Python 3.14.
The source app used Flask 2.2.5 in its shared Airflow venv. This kit instead declares Flask 3.1.2 and locally tests the recovered/adapted routes on that baseline.
## Not executed / not claimed
- Greenplum/PXF/PostGIS end-to-end installation or execution: source database refused connections.
- Real S3 uploads, customer bucket provisioning, query runs, reset/materialization or live feed against a real DB.
- Linux-native runtime test or installation on a matching air-gapped target. Wheel staging/resolution is not that test.
- Browser rendering, visual regression or interactive slideshow playback; resource and JavaScript checks are static.
- Customer licensing, security approval, capacity/performance acceptance or vendor compatibility certification.
## Repeat the checks
From the kit root after app setup: `.venv/bin/python -B -m unittest discover -s tests -v`.
After installing data requirements: `.venv/bin/python -B scripts/verify_data.py`.
Transfer integrity: `sha256sum -c SHA256SUMS` (or macOS `shasum -a 256 -c SHA256SUMS`).
`scripts/build_transfer.py` regenerates the printable handbook, inventory/checksums and ZIP, and checks archive CRC integrity. Rebuilding an archive requires a new output filename so an existing transfer is not silently overwritten.
