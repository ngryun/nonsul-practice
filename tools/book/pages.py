"""Print the essay, plan question, interview and appendix pages of the book from the site's current text.

The site has no view that looks like these pages, so they are laid out here: two A4 pages for each essay (the
question sheet with its materials, then the answer), one question sheet for each plan, one page for each interview
answer, and two pages for the appendix (the extra interview question of day 35)."""

from pathlib import Path

CHARTS = Path(__file__).resolve().parents[2] / "assets/charts.css"

CSS = r"""
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: #fff; }
body { font-family: "Apple SD Gothic Neo", sans-serif; color: #18222b; word-break: keep-all; overflow-wrap: break-word;
  -webkit-print-color-adjust: exact; print-color-adjust: exact; }
p { margin: 0; }
.page { position: relative; width: 210mm; height: 296.8mm; overflow: hidden; break-after: page; --accent: #274e70; --tint: #f1f5f8; }
.page.interview, .page.extra { --accent: #12635c; --tint: #f0f6f4; }
.page > * { position: absolute; left: 17mm; width: 176mm; }
.num { font-family: "Helvetica Neue", "Apple SD Gothic Neo", sans-serif; font-weight: 700; color: var(--accent); }

.head { top: 46px; height: 28px; border-bottom: 1px solid var(--accent); font-size: 9.5pt; line-height: 15px;
  display: flex; align-items: flex-start; color: var(--accent); font-weight: 700; white-space: pre; letter-spacing: .01em; }
.head i { width: 1px; height: 15px; background: #9da8af; margin: 0 14.3px 0 14.4px; }
.head span { margin-left: auto; color: #48535e; font-weight: 400; letter-spacing: 0; }

h1 { top: 93px; margin: 0; font-size: 18.5pt; line-height: 30px; font-weight: 700; letter-spacing: -.035em; white-space: nowrap; }
h1 .num { margin-right: 14px; }

.ask { top: 140px; background: var(--tint); border-left: 2px solid var(--accent); padding: 10.5px 13.6px 12.5px;
  display: flex; gap: 13.2px; font-size: 11.5pt; line-height: 22px; font-weight: 600; letter-spacing: -.016em; }
.ask b { flex: none; font-size: 10pt; font-weight: 700; color: var(--accent); letter-spacing: 0; }

.foot { top: 1052px; height: 40px; border-top: 1px solid #adb7bf; padding-top: 11.4px; font-size: 8.75pt; line-height: 14px;
  color: #4d5b65; display: flex; align-items: baseline; }
.foot span + span { margin-left: auto; }
.foot i { font-style: normal; margin-right: 6.5px; }
.foot .num { position: relative; top: 1px; font-size: 9pt; margin-left: 22.7px; letter-spacing: .03em; }

/* Essay: the text fills the page from the question to the footer. */
.essay .body { top: 223px; font-family: "AppleMyungjo", serif; font-size: 14.53px; line-height: 22px; color: #16191e; text-align: justify; word-break: normal; letter-spacing: -.014em; }
.essay .body p { text-indent: 1em; }
.essay .body p + p { margin-top: calc(var(--line) / 3); }
.essay .body b { font-weight: 700; color: var(--accent); }

/* Essay and plan questions: the two materials, the question with its conditions, and rows to plan the answer in. */
.sheet .flow { top: 140px; height: 883px; display: flex; flex-direction: column; font-size: 10.4pt; line-height: 21px; color: #1b262e; }
.ask small { display: block; margin-top: 3px; font-size: 9.7pt; line-height: 18px; font-weight: 400; color: #485c61; }
/* An interview scene stands above its question in the same box. */
.ask.with-scene { display: grid; grid-template-columns: auto 1fr; row-gap: 7px; }
.ask .scene { font-size: 10.6pt; line-height: 20.5px; font-weight: 400; }
.with-scene ~ .body { font-size: 12.3pt; }
.sheet .ask { position: static; width: auto; margin-top: 14px; }
.sheet .case-materials strong { display: block; margin: 0 0 6px; font-size: 10.6pt; line-height: 20px; color: var(--accent); }
.sheet .case-materials :is(table, p, ul, .case-chart) + strong { margin-top: 15px; }
.sheet table { width: 100%; border-collapse: collapse; table-layout: fixed; margin: 0 0 7px; }
.sheet :is(th, td) { padding: 3.6px 9px; border: 1px solid #bccad5; font-size: 10pt; line-height: 19px; text-align: center; vertical-align: middle; }
.sheet thead th { background: var(--tint); color: #274e70; font-weight: 700; }
.sheet tbody th { font-weight: 500; text-align: left; }
.sheet :is(th:first-child, .case-text) { text-align: left; }
.sheet :is(ul, ol) { margin: 0; padding: 0; list-style: none; }
.sheet .case-chart { margin: 0 0 7px; font-size: 10pt; }
.sheet .case-chart.raised { margin-top: -25px; }
.sheet .case-voices li { margin-top: 2px; }
.sheet .case-voices b { margin-right: 8px; font-weight: 700; color: #38546d; }
.sheet .case-conditions { counter-reset: n; margin-top: 9px; padding: 0 13.6px; font-size: 10.6pt; line-height: 21.5px; }
.sheet .case-conditions li:before { counter-increment: n; content: "조건 " counter(n); margin-right: 12px; font-weight: 700; color: var(--accent); }
.sheet .memo { flex: 1; min-height: 0; margin-top: 15px; display: flex; flex-direction: column; border-top: 1px solid #a5b4c0; }
.sheet .memo div { flex: 1; display: flex; border-bottom: 1px solid #d3dce3; padding-top: 6px; font-size: 9.4pt; line-height: 16px; color: #536673; }
/* Where the materials come from: a line of its own above the footer's rule, clear of the page number under it.
   The mark sets it apart from the rows to write in, and a second line hangs under the first word. */
.sheet .origin { bottom: calc(296.8mm - 1044px); box-sizing: border-box; padding-left: 15px; text-indent: -15px;
  font-size: 8.75pt; line-height: 14px; color: #4d5b65; }
.sheet .origin:before { content: "※"; display: inline-block; width: 15px; text-indent: 0; }

/* Interview: the answer above, the outline and the individual question anchored to the foot of the page. */
.interview .label { top: 229px; display: flex; align-items: baseline; font-size: 11pt; line-height: 18px; font-weight: 700; color: var(--accent); }
.interview .label span { margin-left: auto; position: relative; top: -1px; font-size: 9.5pt; font-weight: 400; color: #5b656d; }
.interview .body { top: 258px; font-size: 12.85pt; line-height: 1.8; letter-spacing: -.012em; color: #16191e; }
.interview .body p { text-wrap: pretty; }
.interview .body p + p { margin-top: var(--gap, 20.7px); }
.interview .body b { font-weight: 700; color: var(--accent); }
.interview .tail { bottom: 93.75px; }
.tail > div { display: flex; }
.tail h2 { flex: none; width: 26mm; margin: 0; position: relative; top: -1px; font-size: 10pt; line-height: 22px; font-weight: 700; color: var(--accent); }
.tail .plan { height: 92px; border-top: 1px solid #a1b0ae; padding-top: 12px; }
.tail ol { margin: 0; padding: 0; list-style: none; font-size: 10.6pt; line-height: 22px; }
.tail li .n { margin-right: 12.1px; font-size: 9pt; line-height: 1; font-weight: 700; color: var(--accent); }
.tail .mine { border-top: 1px solid #ccd4d4; padding-top: 13.7px; }
.tail .own { flex: 1; }
.tail .own p { font-size: 11pt; line-height: 22px; font-weight: 600; }
.tail .rows { margin-top: .8px; }
.tail .rows div { display: flex; align-items: flex-end; height: 44px; font-size: 9.2pt; line-height: 15px; color: #536569; }
.tail .rows div:after { content: ""; flex: 1; margin: 0 0 1px 11.2px; border-bottom: 1px dotted #8b9a9a; }
.tail.tight .rows { margin-top: .3px; }
.tail.tight .rows div { height: 38.5px; }
.with-scene ~ .tail .rows div { height: 33px; }

/* Appendix: the extra interview prompt of the last day, as a worksheet and its answer. */
.extra { color: #1b2d38; }
.extra .head i { margin: 0 13.6px 0 14.1px; }
.extra .head span u { text-decoration: none; margin: 0 10.7px; }
.extra .flow { top: 75px; }
.extra h1 { position: static; margin: 21px 0 0; position: relative; top: -1px; font-size: 19pt; line-height: 32px; letter-spacing: -.037em; color: #18222b; }
.extra .sub { position: relative; top: -1px; margin-top: 7px; font-size: 9.7pt; line-height: 18px; color: #485c61; }
.extra .sub i { font-style: normal; margin-left: 11px; }
.extra h2 { margin: 0; font-size: 12pt; line-height: 20px; font-weight: 700; color: var(--accent); }
.extra h2 small { margin-left: 13.8px; font-size: 9.7pt; font-weight: 400; color: #485c61; }
.extra .passage { margin-top: 8px; padding: 14.5px 15px 14.5px 15px; background: #f1f6f5; border-left: 2px solid var(--accent); font-size: 11.6pt; line-height: 24.5px; }
.extra .passage p + p { margin-top: 7px; }
.extra .q { margin-top: 8px; font-size: 12pt; line-height: 25px; font-weight: 700; }
.extra table { width: 100%; border-collapse: collapse; table-layout: fixed; margin-top: 8px; }
.extra td, .extra th { border: 1px solid #acbfbd; }
.extra .six td { height: 40px; padding: 9px 7.6px 0; vertical-align: top; font-size: 10.3pt; line-height: 20px; color: #496864; }
.extra .memo { width: 664px; }
.extra .memo th { height: 36px; padding: 0; background: #eff5f4; font-size: 10.3pt; line-height: 20px; font-weight: 700; color: #205954; text-align: center; }
.extra .memo td { height: 83px; }
.extra .note { margin-top: 13px; font-size: 9.7pt; line-height: 18px; color: #485c61; }
.extra .answer { margin-top: 17px; font-size: 12pt; line-height: 25.65px; }
.extra .answer p + p { margin-top: 9.5px; }
.extra .answer b { font-weight: 700; color: var(--accent); }
.extra .meaning { margin-top: 9px; padding: 9.3px 13.2px; background: #f1f6f5; font-size: 10.6pt; line-height: 25.4px; }
.extra .meaning div { display: flex; }
.extra .meaning b { flex: none; width: 132.2px; font-weight: 700; color: #205954; }
.extra .source { margin-top: 6px; font-size: 9.7pt; line-height: 18px; color: #485c61; }
.extra .source i { font-style: normal; margin-right: 11px; }
.extra .foot i { margin-right: 9.9px; }
.extra .alt { margin-top: 8px; font-size: 10.9pt; line-height: 22.5px; }
.extra .mine { display: flex; margin-top: 16px; padding-top: 13px; border-top: 1px solid #c4d2d1; font-size: 11pt; line-height: 22.7px; }
.extra .mine b { flex: none; width: 26mm; font-weight: 700; color: var(--accent); }
.extra .foot { top: 1050px; padding-top: 13.4px; }
.extra .foot b { margin-left: auto; font-weight: 700; color: var(--accent); }
.extra .foot b i { margin-right: 10.1px; }
"""

BUILD = r"""data => {
  document.head.innerHTML = '<meta charset="utf-8"><title>강원교육을 생각하다</title><style>' + data.css + '</style>';
  document.body.replaceChildren();
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const two = n => String(n).padStart(2, '0');
  function frame(kind, name, item, note) {
    const page = el('section', 'page ' + kind);
    const head = el('div', 'head');
    head.append('강원교육을 생각하다', el('i'), name, el('span', '', item.policy));
    const title = el('h1');
    title.append(el('span', 'num', two(item.no)), item.title);
    const foot = el('div', 'foot');
    const side = el('span');
    side.append(...note);
    foot.append(el('span', '', '강원교육 주요업무계획'), side, el('span', 'num', two(item.no) + ' / ' + data.items.length));
    page.append(head, title, foot);
    return page;
  }
  function ask(tag, text) {
    const box = el('div', 'ask');
    box.append(el('b', '', tag), el('p', '', text));
    return box;
  }
  // A paragraph that opens with one of the problems or measures shows that sentence in the accent colour.
  function paragraph(text, cases, join) {
    const p = el('p');
    const found = cases.map(c => c.problem).find(problem => text.includes(problem));
    if (!found) { p.textContent = text.replace(/\n/g, ' '); return p; }
    const end = text.indexOf(found) + found.length;
    p.append(el('b', '', text.slice(0, end)), text.slice(end).replace(/\n/g, join));
    return p;
  }
  // Each main point of an answer opens its paragraph with the claim, from '첫째' to '넷째'.
  function claim(text) {
    const p = el('p'), named = text.match(/^(첫째|둘째|셋째|넷째), [^.]+\./);
    if (named) p.append(el('b', '', named[0]), text.slice(named[0].length)); else p.textContent = text;
    return p;
  }
  const count = text => '공백·줄바꿈 포함 ' + text.length.toLocaleString('en-US') + '자';
  const report = [];
  if (data.kind === 'extra') {
    const x = data.extra;
    function sheet(no, side, title, lead, footnote) {
      const page = el('section', 'page extra'), head = el('div', 'head'), right = el('span'), flow = el('div', 'flow'), foot = el('div', 'foot');
      right.append('35일차', el('u', '', '/'), side);
      head.append('강원교육을 생각하다', el('i'), '면접 부록', right);
      const sub = el('p', 'sub');
      sub.append(...lead);
      flow.append(el('h1', '', title), sub);
      const mark = el('b');
      mark.append(el('i', '', '부록'), no + ' / 2');
      const left = el('span');
      left.append(...footnote);
      foot.append(left, mark);
      page.append(head, flow, foot);
      document.body.append(page);
      return flow;
    }
    const heading = (text, top, small) => { const h = el('h2', '', text); h.style.marginTop = top + 'px'; if (small) h.append(el('small', '', small)); return h; };
    const first = sheet(1, '구상형 연습', x.title, [x.context, el('i', '', '구상 연습 5분')], ['응시 경험을 바탕으로 재구성한 연습 문제']);
    const passage = el('div', 'passage');
    passage.append(...x.passage.map(text => el('p', '', text)));
    const six = el('table', 'six');
    for (const row of [[1, 2, 3], [4, 5, 6]]) { const tr = el('tr'); tr.append(...row.map(n => el('td', '', n))); six.append(tr); }
    const memo = el('table', 'memo'), cols = el('colgroup'), top = el('tr');
    cols.append(...[133, 153, 212, 166].map(w => { const c = el('col'); c.style.width = w + 'px'; return c; }));
    top.append(...['선택한 역량', '제시문의 단서', '교육전문직원의 지원', '학생의 변화'].map(text => el('th', '', text)));
    memo.append(cols, top);
    for (let i = 0; i < 3; i++) { const tr = el('tr'); tr.append(el('td'), el('td'), el('td'), el('td')); memo.append(tr); }
    first.append(heading('제시문', 20), passage, heading('구상형 질문', 17.5), el('p', 'q', x.question), heading('여섯 가지 역량 떠올리기', 19), six,
      heading('세 가지 역량을 골라 구상하기', 18), memo, el('p', 'note', '답변을 녹음한 뒤 다음 쪽과 비교하세요. 역량을 고른 이유가 제시문에서 드러나는지 확인합니다.'));
    const lead = el('i', '', '어떤 역량을 골랐는지보다 그 이유와 지원 방안이 잘 연결되는지 살펴보세요.');
    const second = sheet(2, '답변과 해설', '구상형 예시 답변', ['공백과 줄바꿈 포함 ' + x.answer.length.toLocaleString('en-US') + '자', el('i', '', '·'), lead],
      [el('i', '', '역량 근거'), '강원특별자치도교육청 고시 제2026-17호 및 제2026-20호']);
    const answer = el('div', 'answer');
    answer.append(...x.answer.split('\n\n').map(claim));
    const meaning = el('div', 'meaning');
    meaning.append(...x.competencies.map(([name, text]) => { const row = el('div'); row.append(el('b', '', name), el('span', '', text)); return row; }));
    const source = el('p', 'source'), alt = el('p', 'alt', x.alternative), mine = el('div', 'mine');
    source.append(el('i', '', '출처'), x.source);
    mine.append(el('b', '', '개별형 연습'), el('p', '', x.individualQuestion));
    second.append(answer, heading('핵심역량 여섯 가지의 뜻', 17, '지침 요약'), meaning, source, heading('다른 선택 예시', 20), alt, mine);
    // Both pages must end above the footer.
    return [...document.querySelectorAll('.flow')].map(flow => Math.round(1050 - flow.getBoundingClientRect().bottom + flow.parentNode.getBoundingClientRect().top));
  }
  // A question sheet with its materials. Returns the height of one planning row.
  function sheet(item, name, materials, tag, question, rows) {
    const flow = el('div', 'flow');
    flow.innerHTML = materials;
    // The note under the materials stands above the footer. The footer has no room for it beside the page number.
    const note = flow.querySelector('small'), origin = el('p', 'origin', note.textContent);
    note.remove();
    const page = frame('sheet', name, item, []);
    // The site lists the conditions under the materials. Here they follow the question.
    const conditions = flow.querySelector('.case-conditions'), memo = el('div', 'memo');
    conditions.previousElementSibling.remove();
    memo.append(...rows.map(text => el('div', '', text)));
    flow.append(ask(tag, question), conditions, memo);
    page.append(flow, origin);
    document.body.append(page);
    // A note of two lines takes its second line from the rows above it.
    const room = origin.getBoundingClientRect().top - flow.getBoundingClientRect().top - 7;
    if (room < flow.getBoundingClientRect().height) flow.style.height = room + 'px';
    // The key of a chart stands beside the caption when the line has room for both.
    for (const chart of flow.querySelectorAll('.case-chart')) {
      const caption = document.createRange(), key = chart.querySelector('.chart-key').children;
      caption.selectNodeContents(chart.previousElementSibling);
      chart.classList.toggle('raised', caption.getClientRects().length === 1 && caption.getBoundingClientRect().right + 20 < key[0].getBoundingClientRect().left);
    }
    return Math.round(memo.getBoundingClientRect().height / memo.children.length);
  }
  for (const item of data.items) {
    if (data.kind === 'task') {
      report.push([item.no, sheet(item, '기획 문제', item.planMaterials, '과제', item.planQuestion,
        ['필요성 · 목적', '추진과제 1', '추진과제 2', '추진과제 3', '추진과제 4', '예산 · 기대 효과'])]);
    } else if (data.kind === 'essay') {
      // One slot for each main point of the model essay: three on some days, four on others.
      const points = item.essay.split('\n\n').map(text => text.match(/^(첫째|둘째|셋째|넷째), /)).filter(Boolean).map(found => found[1]);
      const row = sheet(item, '논술 문제', item.materials, '논제', item.essayQuestion, ['서론 · 현실과 관점', ...points, '결론 · 핵심은 ~에 있다']);
      const page = frame('essay', '논술 예시답안', item, [count(item.essay)]);
      const body = el('div', 'body');
      body.append(...item.essay.split('\n\n').map(claim));
      page.append(ask('논제', item.essayQuestion), body);
      document.body.append(page);
      // The question may take one line or three: the text starts 16px under it.
      const box = page.querySelector('.ask').getBoundingClientRect(), top = page.getBoundingClientRect().top;
      const start = box.bottom - top + 17;
      body.style.top = start + 'px';
      // The lines spread to fill the page down to the footer, with a third of a line between paragraphs.
      body.style.lineHeight = '20px';
      const rows = [...body.children].reduce((sum, p) => sum + Math.round(p.getBoundingClientRect().height / 20), 0);
      const spacing = Math.min(26, (1023 - start) / (rows + (body.children.length - 1) / 3));
      body.style.setProperty('--line', spacing + 'px');
      body.style.lineHeight = spacing + 'px';
      report.push([item.no, rows, +spacing.toFixed(2), row]);
    } else {
      const page = frame('interview', '면접 예시답변', item, [el('i', '', '연습 기준'), ' 구상 5분 · 두 문항 답변 합계 5분']);
      const label = el('div', 'label');
      label.append('구상형 예시 답변', el('span', '', count(item.interview)));
      const body = el('div', 'body');
      body.append(...item.interview.split('\n\n').map(text => paragraph(text, item.interviewCases, ' ')));
      const tail = el('div', 'tail');
      const outline = el('div', 'plan'), list = el('ol');
      item.outline.forEach((text, i) => { const li = el('li'); li.append(el('span', 'n', two(i + 1)), text); list.append(li); });
      outline.append(el('h2', '', '답변 개요'), list);
      const own = el('div', 'mine'), side = el('div', 'own'), rows = el('div', 'rows');
      rows.append(...['상황과 내 역할', '내가 한 일', '변화와 배운 점'].map(text => el('div', '', text)));
      side.append(el('p', '', item.individual), rows);
      own.append(el('h2', '', '개별형 연습'), side);
      tail.append(outline, own);
      const question = ask('구상형 질문', item.interviewQuestion);
      // A scene of the interview's own stands above its question. The materials it shares are on the essay's sheet.
      if (item.prompt) {
        question.classList.add('with-scene');
        question.prepend(el('b', '', '제시문'), el('p', 'scene', item.prompt.join(' ')));
      }
      else if (item.interviewSheet) question.lastChild.append(el('small', '', '자료 1·2는 이날 논술 문제지에 있습니다.'));
      page.append(question, label, body, tail);
      document.body.append(page);
      const box = page.querySelector('.ask').getBoundingClientRect(), top = page.getBoundingClientRect().top;
      const shift = box.bottom - top - 207;
      label.style.top = (229 + shift) + 'px';
      body.style.top = (258 + shift) + 'px';
      // A long answer takes the tighter practice rows, then closer lines, then closer paragraphs.
      const room = () => tail.getBoundingClientRect().top - body.getBoundingClientRect().bottom;
      let spacing = 30.84, gap = 20.7;
      if (room() < 35) tail.classList.add('tight');
      while (room() < 30 && spacing > (item.prompt ? 25 : 27)) body.style.lineHeight = (spacing -= .5) + 'px';
      while (room() < 24 && gap > 12) body.style.setProperty('--gap', (gap -= .5) + 'px');
      report.push([item.no, spacing, tail.classList.contains('tight'), Math.round(room())]);
    }
  }
  return report;
}"""

DATA = r"""() => lessons.map((l, i) => {
  const [essay, plan, interview] = ['essay', 'plan', 'interview'].map(format => lessonById.get(l.id + ':' + format));
  const tidy = text => text.replaceAll('2027 강원교육 주요업무계획안', '강원교육 주요업무계획').replaceAll('2027 강원교육 주요업무계획(안)', '강원교육 주요업무계획');
  return {
    no: i + 1, title: l.title,
    policy: l.task ? l.task + ' ' + STUDY_POLICIES[+l.task[0]] : STUDY_POLICIES[0],
    materials: essayMaterials(essay).outerHTML,
    essayQuestion: essay.question, essay: tidy(essay.answer),
    planMaterials: essayMaterials(plan).outerHTML, planQuestion: plan.question,
    interviewQuestion: interview.question, interview: tidy(interview.answer), interviewCases: l.interviewCases,
    interviewSheet: interviewSheet(interview), prompt: l.interviewMaterials?.flatMap(source => source.text),
    outline: interview.outline, individual: l.individualQuestion
  };
})"""


APPENDIX = """() => {
  const x = STUDY_COMPETENCY_INTERVIEW;
  return Object.fromEntries(['title', 'context', 'passage', 'question', 'source', 'competencies', 'outline', 'answer', 'focus',
    'alternative', 'individualQuestion'].map(k => [k, x[k]]));
}"""


def print_pages(browser, index, out):
    """Write essays.pdf (70 pages), tasks.pdf and interviews.pdf (35 pages each) and appendix.pdf (2 pages) into `out`."""
    page = browser.new_page(viewport={"width": 1150, "height": 860})
    page.route("https://**/*", lambda route: route.abort())
    page.goto(index.as_uri())
    items = page.evaluate(DATA)
    extra = page.evaluate(APPENDIX)
    page.close()
    assert len(items) == 35
    for kind, name in (("essay", "essays"), ("task", "tasks"), ("interview", "interviews"), ("extra", "appendix")):
        sheet = browser.new_page(viewport={"width": 1150, "height": 860})
        sheet.goto("about:blank")
        report = sheet.evaluate(BUILD, {"css": CHARTS.read_text(encoding="utf-8") + CSS, "items": items, "kind": kind, "extra": extra})
        if kind == "essay":
            # Each row is [day, lines of the answer, line height in px, height of a planning row on the question sheet].
            # The lines of the answer are spread to fill the page.
            lines = [row[1] for row in report]
            print(f"  essays: {min(lines)}~{max(lines)} lines a page, tightest on day {lines.index(max(lines)) + 1}")
            cramped = [row[0] for row in report if row[2] < 19.5]
            assert not cramped, f"essays too long for one page (lines closer than 19.5px): days {cramped}"
            print(f"  question sheets: planning rows {min(row[3] for row in report)}~{max(row[3] for row in report)}px high")
            full = [row[0] for row in report if row[3] < 34]
            assert not full, f"question sheets with no room left to plan the answer: days {full}"
        elif kind == "task":
            # Each row is [day, height of a planning row].
            print(f"  plan question sheets: planning rows {min(row[1] for row in report)}~{max(row[1] for row in report)}px high")
            full = [row[0] for row in report if row[1] < 26]
            assert not full, f"plan question sheets with no room left for an outline: days {full}"
        elif kind == "interview":
            # The last number of a row is the room left between the answer and the outline. Below zero they overlap.
            short = [i + 1 for i, row in enumerate(report) if row[-1] < 0]
            assert not short, f"interview answers too long for the page: days {short}"
        else:
            # Room left at the foot of the two appendix pages, in px.
            assert min(report) > 20, f"appendix page is full: {report}"
        sheet.pdf(path=str(out / (name + ".pdf")), prefer_css_page_size=True, print_background=True)
        sheet.close()
