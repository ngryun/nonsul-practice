"""Print the supplemental questions and the site's own paginated model plans with Playwright."""
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "output/pdf/education-planning-cases.pdf"

CSS = """
body { background: white; padding: 0; margin: 0; display: block; print-color-adjust: exact; }
body > section { width: 210mm; height: 296.8mm !important; position: relative; break-inside: avoid; }
body > section + section { break-before: page; }
.case-page {
  padding: 13mm 16mm 18mm; color: #172e43; word-break: keep-all;
  font: 11pt/1.62 'Apple SD Gothic Neo', sans-serif;
}
.case-page p { margin: 0; }
.case-head, .case-foot { display: flex; justify-content: space-between; font-size: 10pt; color: #315266; }
.case-head { border-bottom: 2px solid #175986; padding-bottom: 2.5mm; }
.case-foot { position: absolute; bottom: 9mm; left: 16mm; right: 16mm; padding-top: 2mm; border-top: 1px solid #a2bdce; }
.case-foot a { color: #145884; text-decoration: none; }
.case-topic { font-size: 20pt; font-weight: bold; letter-spacing: -.02em; margin: 5mm 0 3mm; }
.case-task { padding: 3.5mm 4mm; background: #eef5fa; font-size: 12pt; font-weight: 600; }
.case-page .case-materials { font-size: inherit; line-height: inherit; }
.case-page strong { color: #145884; font-size: 11.5pt; display: block; margin: 4mm 0 1mm; }
.case-page .case-materials :is(td,th) { padding: 1.6mm 3mm; }
.case-page .case-materials table { margin: 2mm 0 4mm; }
.case-page .case-materials small { font-size: 9pt; margin-top: 1mm; }
.case-page ol { margin: 0; padding-left: 1.5em; }
.case-page li + li { margin-top: 1mm; }
.case-page li::marker { color: #145884; font-weight: 600; }
.case-lines { background: repeating-linear-gradient(transparent 0 8.7mm, #c8d5de 8.7mm 9mm); }
.plan-identification { color: #315266; border-color: #a2bdce; }
"""

BUILD = r"""() => {
  const questions = [], answers = [];
  document.title = '강원교육을 생각하다 · 자료 분석형 기획 모의문항';
  for (const [i, item] of dataCases.entries()) {
    const lesson = lessonById.get(item.id + ':plan');
    selectTopic(lesson.id, false);
    const rows = paginatePlan(lesson.answer);
    if (rows.length !== 4) throw Error(item.id + ' has ' + rows.length + ' pages');
    const question = document.createElement('section');
    question.className = 'case-page';
    const first = dataCases.length + answers.length + 1;
    const number = String(i + 1).padStart(2, '0');
    question.innerHTML = `
      <div class="case-head"><b>강원교육을 생각하다</b><span>자료 분석형 기획　모의문항 ${number}</span></div>
      <div class="case-topic">${item.caseStudy.short}</div>
      <div class="case-task">${lesson.question}</div>
      <div class="case-conditions"><strong>작성 조건</strong><ol></ol></div>
      <div class="case-memo"><strong>구상 메모</strong><div class="case-lines"></div></div>
      <div class="case-foot"><span>연습 기준　80분 · A4 4쪽 이내</span>
        <a href="#answer-${i}">예시답안　${first}~${first + rows.length - 1}쪽</a><b>${i + 1}</b></div>`;
    question.querySelector('.case-conditions').before(caseMaterials(lesson));
    const condition = $('planCondition').textContent;
    if (!condition.startsWith(lesson.plan.condition)) throw Error('Wrong prompt for ' + item.id);
    for (const line of [lesson.plan.condition, condition.slice(lesson.plan.condition.length).trim()]) {
      const li = document.createElement('li');
      li.textContent = line;
      question.querySelector('ol').append(li);
    }
    questions.push(question);
    rows.forEach((lines, n) => {
      const sheet = makePlanSheet(lines, first + n);
      if (n === 0) sheet.id = 'answer-' + i;
      const [brand, counter] = sheet.querySelectorAll('.plan-identification span');
      brand.textContent = '강원교육을 생각하다　·　' + item.caseStudy.short;
      counter.textContent = '기획 예시답안　' + (n + 1) + ' / ' + rows.length;
      answers.push(sheet);
    });
  }
  document.body.replaceChildren(...questions, ...answers);
  for (const q of questions) {
    const lines = q.querySelector('.case-lines');
    const room = q.querySelector('.case-foot').offsetTop - lines.offsetTop - 12;
    if (room < 0) throw Error('Question exceeds page by ' + (-room) + 'px');
    if (room < 35) lines.parentElement.remove();
    else lines.style.height = Math.floor(room / 34.02) * 9 + 'mm';
  }
  for (const sheet of answers) {
    const text = sheet.querySelector('.plan-typeset');
    if (text.scrollHeight > text.clientHeight + 1) throw Error('Answer exceeds page ' + sheet.innerText.slice(0, 55));
  }
  return questions.length + answers.length;
}"""


def build():
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(reduced_motion="reduce")
        page.route("https://**/*", lambda route: route.abort())
        page.goto((ROOT / "index.html").as_uri())
        page.add_style_tag(content=CSS)
        page.emulate_media(media="print")
        page.evaluate("document.fonts.ready")
        pages = page.evaluate(BUILD)
        DEST.parent.mkdir(parents=True, exist_ok=True)
        page.pdf(path=DEST, prefer_css_page_size=True, print_background=True)
        browser.close()
        print(f"{pages} pages prepared for {DEST}")


if __name__ == "__main__":
    build()
