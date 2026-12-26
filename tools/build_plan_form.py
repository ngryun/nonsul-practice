"""Rebuild study-2027-plan-form.pdf, the blank four-page plan practice sheet, from the site's plan template.

    python3 tools/build_plan_form.py

The sheet is the site's empty plan (planText() without a topic) with a writing line after each label.
Run it after changing the plan template in index.html. It prints with Playwright, then adds the title and
bookmarks with pypdf; pdfenv.py says how the two libraries are found.

study-2027-plan-form.hwpx, the same form for Hangul, is edited by hand, and tools/bundle_rhwp.py turns it
into assets/rhwp/plan-form.js.
"""
import re
import sys
import tempfile
from pathlib import Path

DEST_NAME = "study-2027-plan-form.pdf"
PARTS = ["배경부터 개요표까지", "추진과제 1과 교육과정 연계", "중점학교 운영과 교원 역량 강화", "지원 체계와 행정 사항"]
TIPS = [
    "개요표의 사업명과 다음 쪽 세부 사업명을 맞추세요.",
    "누가 언제 무엇을 실행하고 결과를 어떻게 확인할지 적으세요.",
    "연수에서 배운 내용을 학교에서 실천할 방법을 적으세요.",
    "산출내역을 계산해 각 사업의 금액과 총액을 확인하세요.",
]
# Rows of each page that get a second writing line, counted from 0 in the site's pagination of the empty plan.
DOUBLE = [[2, 3, 8], [11, 12, 13, 17, 18, 19, 23], [4, 5, 6, 27], [7, 8, 9, 13, 14, 28, 29]]

CSS = """
.plan-identification {font-size:10.5pt; color:#29465b; border-bottom:1.3px solid #677d8f}
.plan-identification strong {font-weight:700; margin-right:4mm;}
.plan-identification .details {font-size:9.5pt; color:#455667}
.plan-folio {justify-content:space-between; border-top:1px solid #afbec8; color:#465969; padding-top:2mm; font-size:10pt}
.plan-folio strong {font-weight:600;font-size:10pt}
.plan-typeset .sheet-section {color:#132d43}
.plan-typeset .sheet-subhead {color:#1f3949}
.plan-typeset > div.space {display:flex; align-items:stretch; text-indent:0; padding:0; gap:7px;}
.space:after {content:''; display:block; flex:1; border-bottom:0.55pt solid #b3c0ca; margin-bottom:3.5px;}
.space.sheet-title:after {display:none;}
.space.sheet-title {justify-content:center; padding-inline:8mm !important;}
.space.sheet-title span {margin:0 2mm; flex:1; border-bottom:0.7pt solid #9cabb5; margin-bottom:3.5px;}
.plan-typeset .extra {min-height:1.6em; margin-left:11mm}
.sheet-map > span,.sheet-vision > span {line-height:1.57; padding-block:1px}
.sheet-agenda > span {line-height:1.75}
.plan-typeset > .sheet-cost {min-height:1.7em;}
"""

BUILD = r"""({ parts, tips, double }) => {
  document.title = '교육기획 공통 연습지';
  const pages = paginatePlan(planText());
  $("planPrintSheets").replaceChildren(...pages.map((items, j) => {
    const rows = [];
    items.forEach((row, n) => {
      // A label that ends with a space is waiting for the writer's own words.
      if (!row.children.length && row.textContent.endsWith(' ')) row.classList.add('space');
      if (j === 0 && n === 0) {
        row.classList.add('space');
        row.innerHTML = '2027학년도<span></span>계획';
      }
      rows.push(row);
      if (double[j].includes(n)) {
        const extra = document.createElement('div');
        extra.className = 'space extra';
        rows.push(extra);
      }
    });
    const sheet = makePlanSheet(rows, j + 1);
    sheet.querySelector('.plan-identification').innerHTML = '<span><strong>교육기획 연습지</strong>' + parts[j]
      + '</span><span class="details">작성일　　 년　  월　  일　　 성명　　　　　　 </span>';
    sheet.querySelector('.plan-folio').innerHTML = '<span>' + tips[j] + '</span><strong>' + (j + 1) + ' / 4</strong>';
    return sheet;
  }));
}"""

# How far down its page the last row of each sheet ends. Over 1 the sheet spills; far under it the page looks empty.
FILL = "sheets => sheets.map(s => (s.lastElementChild.getBoundingClientRect().bottom - s.getBoundingClientRect().top) / s.clientHeight)"


def print_sheets(printed):
    from playwright.sync_api import sync_playwright
    from pdfenv import INDEX

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1200, "height": 850})
        page.route("https://**/*", lambda route: route.abort())
        page.goto(INDEX.as_uri())
        page.click('[data-format="plan"]')
        page.click("#planPreviewButton")
        page.add_style_tag(content=CSS)
        page.evaluate(BUILD, {"parts": PARTS, "tips": TIPS, "double": DOUBLE})
        page.emulate_media(media="print")
        fill = page.locator("#planPrintSheets .plan-typeset").evaluate_all(FILL)
        assert len(fill) == 4 and max(fill) < 1.001 and min(fill) > .83, fill
        page.pdf(path=printed, prefer_css_page_size=True, print_background=True, outline=False)
        browser.close()


def finish(printed, dest):
    """Give the printed sheets a title and one bookmark a page. Runs in the Python that has pypdf."""
    from pypdf import PdfReader, PdfWriter

    # The form uses only the numbering of a Korean official document: no Roman numerals, bullets or Latin letters.
    # (Read from a reader of its own: reading text from the pages that are then copied changes the bytes written.)
    text = "".join(page.extract_text() for page in PdfReader(printed).pages)
    assert not re.search("[Ⅰ-ⅿA-Za-z○●□■※①-⑳㉠-㉻|]", text), text[:250]
    sheets = PdfReader(printed)
    assert len(sheets.pages) == 4
    form = PdfWriter()
    form.append(sheets, import_outline=False)
    form.add_metadata({"/Title": "교육기획 연습지 | 9개 항목 공통 서식", "/Author": "강원교육을 생각하다"})
    for i, part in enumerate(PARTS):
        form.add_outline_item(part, i)
    form.write(dest)


def build():
    from pdfenv import ROOT, pdf_python, run_pdf_step

    pdf_python()
    with tempfile.TemporaryDirectory() as temporary:
        printed = Path(temporary) / "sheets.pdf"
        print_sheets(printed)
        run_pdf_step(__file__, "--finish", printed, ROOT / DEST_NAME)
    print(f"wrote {ROOT / DEST_NAME}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--finish"]:
        finish(sys.argv[2], sys.argv[3])
    else:
        build()
