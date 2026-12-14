# Provenance and adaptation record
Original kit prepared 2026-12-12; disconnected/local-source update 2026-12-14.
## Recovered assets
Lab ELTA control API recovered read-only; embedded DB credentials removed before the original transfer. Local ELTA dashboard, editable summary PowerPoint/PDF, complete 36-slide offline HTML deck, English/Hebrew recordings and narration were retained. No commercial proposal/customer secrets/live customer data are included.
## Reconstructed assets
Original database was unavailable during initial packaging: no original data dump, live poller or stored-function exports. Parquet and now CSV/gzip files are reconstructed fictitious datasets; CSV is generated deterministically with Python standard library and follows the recovered column/date contract. These are not original lab results despite matching headline volumes.
The Python live writer remains reconstructed; it is not S3/event-stream replication. The historical partition dates are deliberately fixed to 1–14 August 2026.
## Disconnected path
Default local source, no mandatory bucket/PXF variables; ordinary src_* tables loaded by COPY FROM STDIN, followed by spatial materialization. CSV hashes/paths/headers/counts verified. Local track table uses heap storage with daily partitioning for its GiST-indexed demo; optional S3 path retains recovered storage SQL.
Dashboard labels and script summaries reflect active mode. Optional S3/PXF route remains, not required. Offline-only setup uses bundled Python wheels; connected staging tool is separate and requires explicit opt-in.
## Verification and scope
Only repository files are changed/published by this update. No lab/customer service, database, cloud resource or previous external transfer kit is modified, and no real database loading is performed. See VALIDATION.md for actual tests. Licensed platform/OS/Python/PostGIS installers remain separate prerequisites when missing; nothing fabricated is labeled as vendor media.
Historical recordings/slides can mention AWS, lab counts/timings or endpoints; they are presentation history, not operational customer configuration or a claim that the local run used PXF.
