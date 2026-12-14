# ELTA TDI — offline installation and handover
Updated 14 December 2026. Default mode is **local CSV → Greenplum/PostGIS**, not S3/PXF and not the unrelated World Cup demo.
## Read in order
1. `docs/06_AIRGAP_HE.md` — Hebrew disconnected-installation guide, including installed/missing platform scenarios.
2. `docs/00_READINESS_AND_GAPS.md` and `docs/01_CUSTOMER_WORKSHEET.md` — platform/media readiness.
3. `docs/02_INSTALLATION.md` — English installation procedure.
4. `docs/03_DEMO_RUNBOOK.md` and `docs/04_OPERATIONS_SECURITY.md` — presenting, acceptance and rollback.
5. `docs/VALIDATION.md` — what was actually tested and what was not.
## Repository contents
- `app/`: API, dashboard and synthetic live writer; default `ELTA_SOURCE_MODE=local`.
- `data/csv/smoke/` and `data/csv/presentation/`: 30 ready-made local CSV/gzip files per dataset, schemas/checksums in each manifest.
- `scripts/generate_csv.py`, `scripts/verify_csv.py`: standard-library-only source generation/validation.
- `scripts/load_local.py`: plan by default; explicit confirmed apply loads local data without cloud services.
- `offline/wheels/`: Linux x86-64 CPython 3.11 app packages; install with `scripts/setup.sh --offline` only.
- `offline/PLATFORM_MEDIA_REQUIRED.json`: explicit missing platform/OS/tool installer inventory.
- `presentations/` and `media/`: existing editable/offline decks, PDF and English/Hebrew recordings.
- Original Parquet/S3 tooling remains an optional alternative, not a local-path dependency.
## Important boundaries
Greenplum and PostGIS must already exist or be installed by the customer/platform team from preapproved offline vendor media. No installer/license/OS/Python image is fabricated or included. If already installed, do not reinstall them.
The app streams local files using COPY FROM STDIN; no manual file distribution to Segments. It requires internal database connectivity, not internet. Mutations are disabled by default and restricted to an isolated demo database.
Historical data/live-feed artifacts could not be exported; the source datasets and writer are reconstructed synthetic replacements. Recorded results/timings are not ELTA measurements.
## Presentation only
Open `presentations/offline-deck/index.html` in an approved browser, or serve that directory on loopback with the already installed Python using `python3 -m http.server 8000 --bind 127.0.0.1`. PowerPoint/PDF/videos need no database. The live control dashboard must instead be served by the API.
## העיקר בעברית
מעבירים את כל תוכן הריפו פנימה בתהליך מאושר. מתקינים את חבילות היישום מקומית בלבד, ובוחרים קובצי CSV מוכנים. אין צורך באמזון, S3 או PXF. אם Greenplum/PostGIS חסרים, יש להכין מראש את חבילות הספק התואמות; אם מותקנים, רק לבדוק ולא להתקין מחדש. המדריך העברי מסביר את שלושת המצבים.
