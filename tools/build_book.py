"""Rebuild study-2027.pdf, the 284-page book, from the site's current text.

    python3 tools/build_book.py              print, bind and check the book, then replace study-2027.pdf
    python3 tools/build_book.py --check      only check that the existing study-2027.pdf carries the site's text
    python3 tools/build_book.py --keep DIR   also keep the printed parts and the new book in DIR

Run it after changing a question or an answer in study-2027.js. The book is the two front pages, eight
pages a day for 35 days (essay question, essay answer, plan question, four plan pages, interview) and a two-page
appendix.
The steps are in tools/book:

    front.py     the 35-day schedule and the weekly record   Playwright
    pages.py     essay, plan question, interview, appendix   Playwright
    plans.py     plan pages, with the site's own pagination  Playwright
    bind.py      page numbers, labels, bookmarks and links   pypdf
    check.py     every page against the site's text          pypdfium2
    compare.py   what changed since the last edition         pypdf, pypdfium2

pdfenv.py says how the two sets of libraries are found.
"""
import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

from book.front import print_front
from book.pages import APPENDIX, print_pages
from book.plans import print_plans
from pdfenv import INDEX, ROOT, pdf_python, run_pdf_step

BOOK = ROOT / "study-2027.pdf"
STEPS = Path(__file__).resolve().parent / "book"
PER_DAY = 8  # pages a day, as bind.py puts them together

TOPICS = r"""() => lessons.map((lesson, i) => {
  const get = format => lessonById.get(lesson.id + ':' + format);
  // Everything a question sheet must show besides the question, piece by piece.
  const pieces = format => [...essayMaterials(get(format)).querySelectorAll('strong, th, td, p, li, [role=rowheader], [role=cell], [role=columnheader]')]
    .map(part => part.textContent).filter(text => text && text !== '작성 조건'); // the sheet numbers the conditions instead
  // The line under the materials that says where they come from.
  const note = format => essayMaterials(get(format)).querySelector('small').textContent;
  return {
    no: i + 1, id: lesson.id, title: lesson.title,
    essayQuestion: get('essay').question, essay: get('essay').answer,
    essaySheet: pieces('essay'), essayNote: note('essay'),
    planQuestion: get('plan').question, planSheet: pieces('plan'), planNote: note('plan'), plan: get('plan').answer,
    interviewPrompt: lesson.interviewMaterials?.flatMap(source => source.text) || [],
    interviewQuestion: get('interview').question, interview: get('interview').answer,
    outline: get('interview').outline, individual: lesson.individualQuestion
  };
})"""


def read_site(browser):
    """What the book must show: every day's questions and answers, and the appendix."""
    page = browser.new_page()
    page.route("https://**/*", lambda route: route.abort())
    page.goto(INDEX.as_uri())
    site = {"topics": page.evaluate(TOPICS), "appendix": page.evaluate(APPENDIX)}
    page.close()
    return site


def build(keep=None, check_only=False):
    pdf_python()  # fail before the printing when the PDF libraries are missing
    sys.stdout.reconfigure(line_buffering=True)  # keep these lines in step with the steps' own output
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(keep) if keep else Path(temporary)
        work.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            site = read_site(browser)
            (work / "site.json").write_text(json.dumps(site, ensure_ascii=False), encoding="utf-8")
            if not check_only:
                print("printing the front, question, essay, interview and appendix pages")
                print_front(browser, [topic["title"] for topic in site["topics"]], PER_DAY, work)
                print_pages(browser, INDEX, work)
                print("printing the plan pages")
                print_plans(browser, INDEX, work)
            browser.close()
        if check_only:
            print(f"checking {BOOK.name}")
            run_pdf_step(STEPS / "check.py", BOOK, work / "site.json")
            return
        new = work / "book.pdf"
        print("binding")
        run_pdf_step(STEPS / "bind.py", work, new)
        run_pdf_step(STEPS / "check.py", new, work / "site.json")
        if BOOK.is_file():
            print(f"comparing with the existing {BOOK.name}")
            run_pdf_step(STEPS / "compare.py", BOOK, new)
        shutil.copyfile(new, BOOK)
        print(f"wrote {BOOK}")


if __name__ == "__main__":
    options = argparse.ArgumentParser(description="Rebuild study-2027.pdf from the site's current text.")
    options.add_argument("--check", action="store_true", help="only check the existing book against the site")
    options.add_argument("--keep", metavar="DIR", help="keep the printed parts and the new book in this folder")
    arguments = options.parse_args()
    build(keep=arguments.keep, check_only=arguments.check)
