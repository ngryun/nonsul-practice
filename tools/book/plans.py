"""Print the 35 model plans of the book, four A4 pages each, with the site's own plan pagination."""

STYLE = """
.plan-identification { font-size:10pt; font-weight:600; color:#343b48; border-bottom-color:#737985; top:8mm; }
.plan-folio { font-size:10pt; justify-content:space-between; border-top:1px solid #adb4bb; padding-top:2.6mm; bottom:6.5mm; }
.plan-folio span {font-size:9pt}
"""

# The book names the source plan without its year and "(안)", as the essay and interview pages do.
BUILD = r"""() => {
  const sheets = $("planPrintSheets");
  sheets.replaceChildren();
  lessons.forEach((lesson, i) => {
    const text = lessonById.get(lesson.id + ':plan').answer.replaceAll('2027 강원교육 주요업무계획(안)', '강원교육 주요업무계획');
    const pages = paginatePlan(text);
    if (pages.length !== 4) throw new Error(lesson.id + ' takes ' + pages.length + ' pages, not 4');
    const title = String(i + 1).padStart(2, '0') + '   ' + lesson.title;
    pages.forEach((rows, j) => {
      const sheet = makePlanSheet(rows, j + 1);
      const head = sheet.querySelector('.plan-identification');
      head.firstChild.textContent = '강원교육을 생각하다   /   교육기획 예시 답안';
      head.lastChild.textContent = title.replace('IB', '국제 바칼로레아').replace('AI', '인공지능');
      const foot = sheet.querySelector('.plan-folio');
      foot.innerHTML = '<span>강원교육 주요업무계획</span><strong></strong>';
      if (j === 3) foot.firstChild.textContent = '';
      foot.lastChild.textContent = (j + 1) + '  /  4';
      sheets.appendChild(sheet);
    });
  });
  return sheets.children.length;
}"""


def print_plans(browser, index, out):
    """Write plans.pdf (140 pages) into the folder `out`."""
    page = browser.new_page(viewport={"width": 1150, "height": 860})
    page.route("https://**/*", lambda route: route.abort())
    page.goto(index.as_uri())
    page.click('[data-format="plan"]')
    page.click("#planPreviewButton")
    page.add_style_tag(content=STYLE)
    sheets = page.evaluate(BUILD)
    assert sheets == 140, sheets
    page.pdf(path=str(out / "plans.pdf"), prefer_css_page_size=True, print_background=True)
    page.close()
