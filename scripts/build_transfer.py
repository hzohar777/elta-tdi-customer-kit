#!/usr/bin/env python3
"""Build portable HTML documentation, file inventory, checksums and a verified ZIP."""
import argparse
import hashlib
import html
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def inline(text):
    text = html.escape(text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)


def render(path):
    lines = []
    for line in path.read_text().splitlines():
        if line.startswith("#"):
            n = len(line) - len(line.lstrip("#"))
            lines.append(f"<h{n}>{inline(line[n:].strip())}</h{n}>")
        elif line.startswith("- "):
            lines.append(f"<p class='bullet'>• {inline(line[2:])}</p>")
        elif line.strip():
            lines.append(f"<p>{inline(line)}</p>")
    return "\n".join(lines)


def files():
    return sorted(p for p in ROOT.rglob("*")
                  if p.is_file() and "__pycache__" not in p.parts
                  and ".venv" not in p.parts and p.name != ".DS_Store"
                  and not p.is_symlink() and ".git" not in p.parts
                  and p.name not in (".env", ".pgpass", "customer.env")
                  and p.suffix not in (".pyc", ".log", ".env", ".pem", ".key", ".p12", ".pfx"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=ROOT.parent / f"{ROOT.name}.zip")
    parser.add_argument("--metadata-only", action="store_true",
                        help="Update HTML, manifest and checksums in the repo; do not create an archive")
    a = parser.parse_args()
    if not a.metadata_only and a.output.exists():
        parser.error("Archive already exists; choose a new output filename")
    if not a.metadata_only and a.output.resolve().is_relative_to(ROOT.resolve()):
        parser.error("Archive must be outside the kit directory")
    docs = [ROOT / "START_HERE.md"] + sorted((ROOT / "docs").glob("*.md"))
    style = """body{font:16px/1.6 system-ui,sans-serif;max-width:1100px;margin:40px auto;padding:0 24px;color:#182b49}
    h1,h2{color:#154b78}code{background:#eef2f6;padding:2px 4px;overflow-wrap:anywhere}
    section{border-top:2px solid #d5dfe9;margin-top:36px;padding-top:12px}
    .bullet{margin-left:18px}a{color:#075b99}@media print{section{break-before:page}nav{display:none}}"""
    sections = "".join(f"<section dir='auto' id='doc{i}'>{render(p)}</section>" for i, p in enumerate(docs))
    nav = "<nav>" + " | ".join(f"<a href='#doc{i}'>{html.escape(p.stem)}</a>"
                               for i, p in enumerate(docs)) + "</nav>"
    handbook = ("<!doctype html><html lang='en'><meta charset='utf-8'>"
                "<title>ELTA TDI Installation Handbook</title><style>" + style +
                "</style><body><h1>ELTA TDI — Installation &amp; Handover Handbook</h1>" +
                nav + sections + "</body></html>")
    (ROOT / "INSTALLATION_HANDBOOK.html").write_text(handbook)
    landing = """<!doctype html><html lang="en"><meta charset="utf-8">
<title>ELTA TDI Customer Kit</title><style>body{font:18px/1.7 system-ui;max-width:900px;margin:60px auto;padding:24px;color:#183452}a{color:#075b99}</style>
<h1>ELTA TDI — Customer Kit</h1>
<p>Updated 14 December 2026 · Local CSV → Greenplum · No external services required by the local demo</p>
<ol>
<li><a href="docs/06_AIRGAP_HE.md">מדריך התקנה לסביבה מנותקת — עברית (also included in the handbook)</a></li>
<li><a href="INSTALLATION_HANDBOOK.html">Installation &amp; handover handbook — start here (printable)</a></li>
<li><a href="presentations/offline-deck/index.html">Interactive offline presentation — 36 slides</a></li>
<li><a href="presentations/ELTA_TDI_Demo_Summary.pptx">Editable PowerPoint</a></li>
<li><a href="presentations/ELTA_TDI_Demo_Summary.pdf">PDF demo summary</a></li>
<li><a href="media/ELTA_Demo_English.mp4">English demo video</a></li>
<li><a href="media/ELTA_Demo_Hebrew.mp4">Hebrew demo video</a></li>
</ol>
<p><strong>Platform must be present:</strong> licensed platform media and customer configuration are separate.
Original DB export was unavailable; data and live writer are explicitly reconstructed.
Read readiness/gaps before travel. The live dashboard must be served by the application, not opened as a local file.</p></html>"""
    (ROOT / "OPEN_KIT.html").write_text(landing)
    content = [p for p in files() if p.name not in ("MANIFEST.json", "SHA256SUMS")]
    entries = [{"path": p.relative_to(ROOT).as_posix(), "bytes": p.stat().st_size,
                "sha256": digest(p)} for p in content]
    manifest = {"kit": ROOT.name, "prepared": "2026-12-14",
                "status": "customer integration pending; reconstructed data/live feed",
                "offline_wheel_target": "Linux x86-64 CPython 3.11",
                "files": entries}
    (ROOT / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
    checksum_files = content + [ROOT / "MANIFEST.json"]
    (ROOT / "SHA256SUMS").write_text("".join(
        f"{digest(p)}  {p.relative_to(ROOT).as_posix()}\n" for p in sorted(checksum_files)))
    if a.metadata_only:
        print(json.dumps({"metadata_only": True, "files": len(files()),
                          "scope": "repository files only; no ZIP created"}, indent=2))
        return
    with zipfile.ZipFile(a.output, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in files():
            compression = zipfile.ZIP_STORED if p.suffix in (".mp4", ".whl", ".parquet") else zipfile.ZIP_DEFLATED
            z.write(p, Path(ROOT.name) / p.relative_to(ROOT), compress_type=compression)
    with zipfile.ZipFile(a.output) as z:
        bad = z.testzip()
        if bad:
            raise RuntimeError(f"Archive CRC error: {bad}")
    archive_hash = digest(a.output)
    a.output.with_suffix(a.output.suffix + ".sha256").write_text(
        f"{archive_hash}  {a.output.name}\n")
    print(json.dumps({"folder": str(ROOT), "archive": str(a.output),
                      "files": len(files()), "folder_bytes": sum(p.stat().st_size for p in files()),
                      "archive_bytes": a.output.stat().st_size, "archive_sha256": archive_hash,
                      "archive_crc": "PASS"}, indent=2))


if __name__ == "__main__":
    main()
