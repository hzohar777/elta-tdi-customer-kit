# ELTA TDI — Customer Installation & Demo Kit
Prepared 12 December 2026. **Geospatial ELTA demo**, not the World Cup streaming demo.
## Start with these documents
1. `docs/00_READINESS_AND_GAPS.md` — what is included, what is reconstructed, and what must be supplied before travel.
2. `docs/01_CUSTOMER_WORKSHEET.md` — customer infrastructure, network, certificates and approvals.
3. `docs/02_INSTALLATION.md` — ordered platform/application installation procedure.
4. `docs/03_DEMO_RUNBOOK.md` — presenter steps and acceptance criteria.
5. `docs/04_OPERATIONS_SECURITY.md` — security, troubleshooting, shutdown and rollback.
6. `docs/05_PROVENANCE.md` and `docs/VALIDATION.md` — sources and actual validation results.
## What is in the folder
- `app/`: recovered and adapted Flask API, browser dashboard, reconstructed live writer.
- `data/smoke/`: ready-made small Parquet dataset, 8,000 track points / 2,300 cooperative reports.
- `data/presentation/`: ready-made larger dataset, 2,000,000 track points / 575,000 cooperative reports / 50,000 distinct tracks.
- `scripts/`: setup, read-only preflight, data generation, explicit upload and offline staging.
- `sql/`: reconstructed live-table bootstrap and read-only acceptance queries.
- `config/`: customer environment, PXF S3-compatible and optional Linux service templates.
- `presentations/`: editable ELTA PowerPoint, PDF and complete interactive offline HTML deck.
- `media/`: English/Hebrew videos and original narration/subtitles.
- `offline/wheels/`: staged third-party Python wheels for Linux x86-64 CPython 3.11, not an OS/Python installer.
- `MANIFEST.json`, `SHA256SUMS`: file inventory and integrity checks.
## Important boundaries
This is an **installation/handover bundle, not a tested customer appliance**. Licensed Greenplum, PXF and PostGIS packages, OS packages, target Python, AWS CLI, customer secrets and certificates must be supplied separately. No licensed controller OVA is included.
The original database was unreachable during packaging. The application was recovered, but original data and live-feed functions could not be exported. Replacement datasets and live-feed code are explicitly reconstructed. Do not present their query results or timings as the original lab measurements.
Writes, table recreation and query cancellation are disabled by default. Use only a dedicated `elta_demo` database with a dedicated non-admin object owner. Never target a production/shared database.
## Presentation-only option (no database required)
Open `presentations/offline-deck/index.html` in Chrome, or run a local static server from that directory using `python3 -m http.server 8000 --bind 127.0.0.1` and open `http://127.0.0.1:8000`. Videos and PowerPoint also work independently of the live environment. Content describes the recorded lab; it is not proof of customer deployment.
## תקציר בעברית
זו ערכת התקנה והעברת ידע לדמו הגיאו־מרחבי של ELTA: קוד, קובצי Parquet סינתטיים, הוראות, תבניות הגדרה, מצגת אופליין, PowerPoint, PDF וסרטונים בעברית ובאנגלית.
לפני הגעה ללקוח יש להשלים את מסמך המוכנות, פרטי התשתית, חבילות הרישוי והתעודות. סביבת הלקוח טרם נבדקה. הנתונים ומנגנון ה־Live שוחזרו לצורך הערכה ואינם ייצוא מהמעבדה המקורית. פעולות מחיקה וטעינה חסומות כברירת מחדל.
