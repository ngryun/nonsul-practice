"""Rebuild the local practice assets. Python 3.9+.
    npm pack --ignore-scripts @rhwp/core@0.9.3
    python3 tools/bundle_rhwp.py rhwp-core-0.9.3.tgz
Without an archive, refresh only the exercise form after a template change.
"""
import base64
import gzip
import hashlib
import json
from pathlib import Path
import sys
import tarfile
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "assets" / "rhwp"
VERSION = "0.9.3"
DIGEST = "6e4d77579599fedbe753af95303a3114b8e1126f20bb7aae6f2f891237334d8d"


def b64(data):
    return base64.b64encode(data).decode("ascii")


def bundle(archive):
    # Keep the upstream module and WASM byte-for-byte. Classic script transport
    # also works when the HTML is opened directly via file:// without a server.
    if hashlib.sha256(archive.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Unexpected @rhwp/core archive")
    with tarfile.open(archive) as package:
        def read(name):
            return package.extractfile("package/" + name).read()

        (DEST / "LICENSE").write_bytes(read("LICENSE"))
        with zipfile.ZipFile(DEST / "notices.zip", "w") as notices:
            for member in sorted(package.getmembers(), key=lambda m: m.name):
                if member.isfile() and member.name.startswith("package/notices/"):
                    name = member.name.removeprefix("package/")
                    notices.writestr(zipfile.ZipInfo(name), read(name), zipfile.ZIP_DEFLATED)
        parts = [b64(gzip.compress(read(name), compresslevel=9, mtime=0))
                 for name in ("rhwp.js", "rhwp_bg.wasm")]
        (DEST / "core.min.js").write_text(
            f"// @rhwp/core {VERSION} (MIT) | See LICENSE, notices.zip and tools/bundle_rhwp.py\n"
            "window.rhwpPacked = " + json.dumps(parts) + ";\n", encoding="utf-8")


def form():
    source = ROOT / "study-2027-plan-form.hwpx"
    with zipfile.ZipFile(source) as doc:
        section = ET.fromstring(doc.read("Contents/section0.xml"))
    # Paragraphs and cells keep their document indices. An empty paragraph or
    # a trailing space in this form identifies an answer field.
    rows = []
    for paragraph in section:
        table = paragraph.find(".//{*}tbl")
        if table is None:
            rows.append("".join(paragraph.itertext()))
        else:
            rows.append([[[int(cell.find("{*}cellSpan").get("colSpan")),
                           ["".join(p.itertext()) for p in cell.findall(".//{*}p")]]
                          for cell in row.findall("{*}tc")] for row in table.findall("{*}tr")])
    assert len(rows) == 87 and [i for i, row in enumerate(rows) if isinstance(row, list)] == [
        16, 18, 20, 34, 49, 51, 63, 79]
    data = {"rows": rows, "document": b64(source.read_bytes())}
    (DEST / "plan-form.js").write_text(
        "// Generated from study-2027-plan-form.hwpx by tools/bundle_rhwp.py\n"
        "window.rhwpPlan = " + json.dumps(data, ensure_ascii=False) + ";\n", encoding="utf-8")


if __name__ == "__main__":
    DEST.mkdir(exist_ok=True)
    form()
    if len(sys.argv) > 1:
        bundle(Path(sys.argv[1]))
