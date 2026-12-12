# Source and adaptation record
Prepared 2026-12-12 for customer installation preparation.
## Recovered source
- API: lab airflow host `/home/terasky/elta_control_api.py`, recovered read-only over SSH. Embedded DB credentials were replaced **before transfer to the kit**. No original credential-bearing copy is included.
- Browser control page: local ELTA project `elta_demo_dashboard.html`. Adapted to same-origin serving and labeled historical code examples.
- Editable summary: `ELTA_TDI_Demo_Summary.pptx` from local Downloads; PDF from local ELTA project.
- Offline presentation: complete `ELTA_TDI_deck_offline` directory, including slide images, architecture animation and scenario pages.
- English video: `ELTA_TDI_Demo_Lab_—_English_narration_(haggai_voice).mp4`; Hebrew video: `ELTA_TDI_Demo_Summary_Hebrew.mp4`. Original local narration TXT/SRT files copied alongside.
## Customer-kit adaptations
- Environment-driven DB/bucket/PXF server, explicit isolated database/role checks, loopback binding, same-origin dashboard, no wildcard CORS.
- Mutations require an acknowledgement header and server write flag; recreation and monitor control have separate flags.
- Background stages serialized per API process, default parallel load workers reduced from 8 to 2.
- Query/connection timeouts and monitor listing/cancellation limited to demo role/database/application.
- Original live-feed stored-function calls replaced with an explicitly reconstructed Python synthetic writer.
## Newly authored
Install/preflight/upload/data-generation scripts, live bootstrap/acceptance SQL, environment/PXF/systemd templates, runbooks, manifests and test suite.
Synthetic data is **not a lab export**, despite matching headline volumes. Generated coordinates/names are illustrative, not actual sensor placement or customer data. Historical dates are deliberately fixed to the recovered API's 1–14 August 2026 partition contract.
## Verification limits
The lab Greenplum endpoint refused TCP connections during research. No schema dump, original Parquet export, original live-function definitions, current database version verification or full end-to-end run was possible.
The reference skill described GP 7.7.1/PostGIS 3.3.2 and other extensions; ELTA functionality needs PostGIS/PXF, not every unrelated lab extension/service.
Decks/videos are historical presentation assets; embedded bucket names/endpoints or timing statements in recorded content are not live customer configuration. Review presentation content/classification with ELTA before use. No commercial proposal or installation SOW is redistributed.
