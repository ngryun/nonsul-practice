"""Shared by the PDF build tools: the site's folder and the Python that binds and checks PDFs.

Printing pages needs Playwright. Binding and checking them needs pypdf and pypdfium2. When one Python has
all three, nothing needs setting. When they sit in two Pythons, run the tool with the one that has
Playwright and name the other in the environment variable PDF_PYTHON:

    PDF_PYTHON=/path/to/python3 python3 tools/build_book.py
"""
import os
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"


@lru_cache(maxsize=None)
def pdf_python():
    """The Python that can import pypdf and pypdfium2: PDF_PYTHON when it is set, otherwise this one."""
    python = os.environ.get("PDF_PYTHON") or sys.executable
    found = subprocess.run([python, "-c", "import pypdf, pypdfium2"], capture_output=True)
    if found.returncode:
        raise SystemExit(
            f"{python} cannot import pypdf and pypdfium2.\n"
            "Install them (pip install pypdf pypdfium2), or set PDF_PYTHON to a Python that has them.")
    return python


def run_pdf_step(script, *arguments):
    """Run one of the pypdf scripts. A step that fails ends the build with that step's message."""
    step = subprocess.run([pdf_python(), str(script), *map(str, arguments)])
    if step.returncode:
        raise SystemExit(f"{Path(script).name} failed")
