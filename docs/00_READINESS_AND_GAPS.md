# Readiness and gaps — read before taking the kit onsite
## Included
- ELTA dashboard and API recovered from the lab, then adapted for customer configuration.
- Offline HTML presentation, editable PPTX, PDF, English and Hebrew recordings, narration/subtitles.
- Both generated datasets already included; PyArrow is needed only to regenerate them.
- Dependency wheels staged for **Linux x86-64 / CPython 3.11**. Universal wheels plus compatible manylinux wheels are included; these are not Mac/Windows/ARM packages.
- PXF configuration example, application setup/preflight, bootstrap SQL, acceptance SQL, manifest and checksums.
## Reconstructed, not recovered from the original database
- Synthetic data generator and both datasets. Their columns/object paths match the recovered API.
- `app/live_feed.py`: an in-process synthetic writer, approximately 20 rows every 2 seconds with 15-minute retention. It does **not** reproduce the original `live_poller.py`, S3 streaming or stored functions.
- Live-table SQL bootstrap. Original live-feed database functions are deliberately not required.
## Customer must supply / approve
1. Exact licensed TDI/Greenplum release and deployment architecture; platform installer, entitlements and approved vendor documentation. Reference lab skill described GP 7.7.1/PostGIS 3.3.2, but the database was unavailable and those versions could not be independently verified at packaging time.
2. Vendor-supported PXF build and `s3:parquet` compatibility; PostGIS extension binaries matching that Greenplum/OS release; PXF extension/formatter registration.
3. Linux OS and repository packages, Python 3.11 with venv/pip, AWS CLI if using the included uploader, DNS/NTP, certificates and CA truststores.
4. Existing isolated S3-compatible bucket, actual endpoint/vendor/version, tested path-style/TLS settings, capacity and access policies. The deck proposes vSAN S3-compatible storage; the actual customer implementation must be confirmed.
5. Demo database owner, authentication method, database/PXF object privileges, network rules and a maintenance/demo window.
6. Third-party license/security review and customer transfer/scanning approval for decks, media, Python wheels and synthetic geospatial content.
7. End-to-end acceptance at the customer, first with smoke data, then presentation data. Current package validation does not substitute for this.
## Not bundled
- TDI controller OVA, Greenplum/PostGIS/PXF installers, licenses, OS images, AWS CLI/Python installers, Java packages or customer certificates.
- Original Parquet objects, original database dump, original live poller/functions, credentials, SSH keys, lab service configuration, customer production data.
- Unrelated World Cup/Retail demos, commercial proposals or pricing.
## Platform vs POC scope
The existing TDI Installation SOW v1.2 describes installation/initial configuration and explicitly excludes POC data loading, use-case workflows and query development. This kit includes POC application material; agree a separate customer-approved demo/POC scope rather than treating it as automatically covered by that SOW.
## Release status
Prepared for transfer and target testing, **not certified air-gapped and not customer-installed**. See `VALIDATION.md` for tests actually executed. Do not promise original counts of matched/unmatched tracks, original screenshots or original timings with reconstructed data.
