# Readiness and gaps — disconnected customer
## Included and required for the default path
All demo source code, synthetic CSV files, generation/verification scripts, SQL, configuration templates, presentations and local Python wheels are in the repository. Local CSV mode needs Greenplum/PostGIS and the Python app dependencies, not Amazon, S3, PXF, AWS CLI, PyArrow, Docker, npm or CDN access.
## Already installed? Do not reinstall
Have the DBA check Greenplum version and PostGIS activation **in the demo database**. Existing matching platform components need verification/permissions only. PostGIS files installed on hosts and the extension activated in a database are different checks.
## Missing platform components
Read `06_AIRGAP_HE.md` and `02_INSTALLATION.md`: obtain matching authorized Greenplum/PostGIS packages and every OS/runtime dependency in an approved staging environment, verify signatures/licenses, transfer through customer controls and install without external repositories. There is no generic safe platform installer here.
`offline/PLATFORM_MEDIA_REQUIRED.json` explicitly lists what is not bundled: licensed Greenplum, matching PostGIS build, OS/Python/venv/pip installers and supported psql if needed. A controller OVA is not a substitute for a working Greenplum cluster. Do not claim bare-machine readiness until this inventory is complete.
## Target compatibility
The bundled app wheels target Linux x86-64 CPython 3.11. Full optional PyArrow regeneration also requires the included manylinux_2_28 wheel's glibc baseline; the local CSV path does not use it. Mac/Windows/ARM/other Python wheels and OS installers are not included. Customer OS, CPU, Python and Greenplum/PostGIS versions remain to be confirmed.
## Source and deployment limits
Data/live writer are reconstructed, not original exports. Default local track storage uses heap with daily partitions and GiST indexes; optional S3 retains recovered column-store DDL. Check actual Greenplum/PostGIS version support, privileges and capacity; replication and indexes consume more space than compressed files.
No customer installation, DB load, platform update or live environment mutation was performed as part of the repository update. Full isolated target/runtime/performance acceptance is pending. Pattern screening/unit tests are not security certification.
## Scope and approval
Agree POC data loading and demonstration scope separately from platform installation. Transfer only approved synthetic/public presentation material; no live customer information or secrets in this repository.
