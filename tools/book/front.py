"""Print the two front pages of the book: the 35-day schedule and the weekly review record.

The measurements were taken from the front pages of the first edition. The titles come from the site and the
number of pages a day from bind.py, so neither a renamed topic nor a longer day needs these pages redrawn by hand."""
import json

CSS = r"""
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: #fff; }
body { font-family: "Apple SD Gothic Neo", sans-serif; word-break: keep-all; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.page { position: relative; width: 210mm; height: 296.8mm; overflow: hidden; break-after: page; color: #22394a; }
.page > * { position: absolute; left: 51px; width: 692px; }
.head { top: 40px; height: 31px; border-bottom: 1.4px solid #274a65; display: flex; align-items: center; padding-bottom: 9px; color: #214863; font-weight: 700; }
.head b { font-size: 16px; line-height: 20px; letter-spacing: -.02em; }
.head i { width: 1px; height: 16px; margin: 0 14px; background: #99acb9; }
.head span { font-size: 12.8px; line-height: 20px; }
.head u { margin-left: auto; text-decoration: none; font-size: 12px; font-weight: 500; color: #355168; white-space: pre; }
h1 { top: 84px; margin: 0; font-size: 26.7px; line-height: 34px; font-weight: 700; letter-spacing: -.045em; color: #16374e; }
.foot { top: 1064px; display: flex; font-size: 11.7px; line-height: 18px; color: #475f70; }
.foot b { width: 100px; font-size: 12px; color: #254a62; }
.foot span { flex: 1; text-align: center; }
.foot i { width: 100px; text-align: right; font-family: Georgia, serif; font-style: normal; }

.dates { top: 94px; display: flex; justify-content: flex-end; gap: 22px; font-size: 12.5px; line-height: 20px; color: #354f62; font-weight: 600; }
.dates div { display: flex; }
.dates p { margin: 0 0 0 9px; width: 128px; height: 22.5px; border-bottom: 1px solid #90a2ac; display: flex; justify-content: flex-end; gap: 22px; font-weight: 400; color: #53707f; }
table { border-collapse: collapse; table-layout: fixed; }
.days { top: 129.5px; border-bottom: 1.4px solid #42657d; }
.days thead th { height: 31.5px; padding: 0; background: #e9f0f4; border-top: 1.4px solid #42657d; border-bottom: 1.2px solid #5b798e; font-size: 12.6px; font-weight: 700; color: #243e51; }
.days :is(th, td) { padding: 0; border-left: 1px solid #c3d0d7; text-align: center; vertical-align: middle; }
.days tr > :first-child:not(.no) { border-left: 0; }
.days tbody tr { height: 25.28125px; }
.days tbody td { height: 25.28125px; border-top: 1px solid #c3d0d7; font-size: 13.4px; line-height: 20px; }
.days tbody tr.first > * { border-top: 1.2px solid #5b798e; }
.days .week { font-size: 13.3px; font-weight: 600; color: #244f6c; background: #eef4f7; }
.days .week.even { color: #2b6350; background: #f2f6f4; }
.days .no { font: 700 12.7px/20px "Helvetica Neue", sans-serif; color: #30485a; }
.days .date { color: #92a0a8; font-family: "Helvetica Neue", sans-serif; }
.days .name { padding-left: 11px; text-align: left; }
.days td.name { font-weight: 500; color: #18222b; }
.days .pages { font-size: 12px; color: #385264; }
.days .box:before { content: ""; display: block; width: 17px; height: 17px; margin: 0 auto; border: 1.2px solid #4c616c; border-radius: 2px; }

.lead { top: 125px; margin: 0; font-size: 13.6px; line-height: 20px; color: #364e60; }
.aside { top: 94px; font-size: 13.3px; line-height: 20px; font-weight: 600; color: #182834; text-align: right; }
.weekly h2 { margin: 0; height: 38px; padding: 0 11px; display: flex; align-items: center; background: #edf3f6; border-top: 1px solid #5b798e; font-size: 14.7px; font-weight: 700; color: #294a61; }
.weekly h2 small { margin-left: 11px; font-size: 12.3px; font-weight: 400; white-space: pre; }
.counts { margin-left: auto; display: flex; gap: 20px; font-size: 12.5px; font-weight: 600; }
.counts span { display: flex; align-items: flex-end; }
.counts u { width: 28px; margin: 0 7px 3px 5px; border-bottom: 1px solid #637989; }
.weekly p { margin: 0; height: 38.4px; padding: 3px 11px 0; display: flex; align-items: center; border-bottom: 1px solid #b8c9d2; font-size: 12.6px; color: #475f70; }
.weekly p span { margin-left: auto; margin-right: 24px; white-space: pre; }
.total { top: 995px; height: 40.5px; padding: 0 13px; display: flex; align-items: center; border: 1px solid #aebfc9; border-radius: 5px; font-size: 13.3px; font-weight: 700; color: #264960; }
.total .counts { font-size: 13.3px; }
.total .counts u { width: 34px; }
.rule { top: 1055px; border-top: 1px solid #a7bac5; }
"""

BUILD = r"""data => {
  document.head.innerHTML = '<meta charset="utf-8"><title>강원교육을 생각하다</title><style>' + data.css + '</style>';
  const el = (tag, cls, ...kids) => { const e = document.createElement(tag); if (cls) e.className = cls; e.append(...kids); return e; };
  const two = n => String(n).padStart(2, '0');
  const { titles, perDay } = data, week = 7, last = titles.length * perDay;
  const range = (from, to) => (from * perDay + 1) + '~' + to * perDay;
  const formats = ['논술', '기획', '면접'];
  const page = (title, left, middle, number) => {
    const sheet = el('section', 'page');
    sheet.append(
      el('div', 'head', el('b', '', '강원교육을 생각하다'), el('i'), el('span', '', '교육전문직 선발 대비'), el('u', '', data.format)),
      el('h1', '', title), el('div', 'foot', el('b', '', left), el('span', '', middle), el('i', '', number)));
    document.body.append(sheet);
    return sheet;
  };
  document.body.replaceChildren();

  const first = page('35일 학습 계획표', '5주 · 35개 주제', '학습을 마친 항목에 체크하세요. PDF에서는 주제를 누르면 해당 논술이 열립니다.', 'i');
  const date = name => el('div', '', name, el('p', '', ...['년', '월', '일'].map(unit => el('span', '', unit))));
  const table = el('table', 'days'), cols = el('colgroup');
  for (const width of [45, 46, 72, 308, 79, 47, 47, 48]) { const col = el('col'); col.style.width = width + 'px'; cols.append(col); }
  const names = el('tr', '', ...['주차', '일차', '날짜', '학습 주제', '본문 쪽수', ...formats].map(text => el('th', '', text)));
  names.children[3].className = 'name';
  const body = el('tbody');
  titles.forEach((title, day) => {
    const row = el('tr', day % week ? '' : 'first');
    if (day % week === 0) {
      const cell = el('td', 'week' + (day / week % 2 ? ' even' : ''), day / week + 1 + '주');
      cell.rowSpan = week;
      row.append(cell);
    }
    row.append(el('td', 'no', two(day + 1)), el('td', 'date', '/'), el('td', 'name', title), el('td', 'pages', range(day, day + 1)),
      ...formats.map(() => el('td', 'box')));
    body.append(row);
  });
  table.append(cols, el('thead', '', names), body);
  first.append(el('div', 'dates', date('시작일'), date('종료일')), table);

  const second = page('주간 복습 기록', '본문 1~' + last + '쪽', '계획표와 복습 기록 다음부터 본문 쪽수가 시작됩니다.', 'ii');
  const counts = total => el('div', 'counts', ...formats.map(name => el('span', '', name, el('u'), '/ ' + total)));
  second.append(el('div', 'aside', '35일 학습 계획표'), el('p', 'lead', '주마다 논술·기획·면접을 각각 며칠씩 공부했는지 적고, 다시 연습할 주제와 보완할 점을 기록하세요.'));
  for (let i = 0; i * week < titles.length; i++) {
    const box = el('div', 'weekly'), from = i * week, to = from + week;
    box.style.top = 169 + 164.75 * i + 'px';
    box.append(
      el('h2', '', i + 1 + '주차', el('small', '', (from + 1) + '~' + to + '일차   ·   본문 ' + range(from, to) + '쪽'), counts(week)),
      el('p', '', '다시 볼 주제', el('span', '', '복습일               /')), el('p', '', '보완할 점'), el('p', '', '다음에 할 일'));
    second.append(box);
  }
  second.append(el('div', 'total', '35일 학습 합계', counts(titles.length)), el('div', 'rule'));

  // Where the rows of the schedule are, in points from the top left corner, for the links of bind.py.
  const top = first.getBoundingClientRect().top;
  return [...body.rows].map(row => {
    const name = row.querySelector('.name').getBoundingClientRect(), pages = row.querySelector('.pages').getBoundingClientRect();
    return [name.left, name.top - top, pages.right, name.bottom - top].map(px => px * .75);
  });
}"""


def print_front(browser, titles, per_day, out):
    """Write front.pdf (2 pages) and front.json (the place of each row of the schedule) into the folder `out`."""
    sheet = browser.new_page(viewport={"width": 1150, "height": 860})
    sheet.goto("about:blank")
    rows = sheet.evaluate(BUILD, {"css": CSS, "titles": titles, "perDay": per_day,
                                  "format": "논술 2쪽   ·   기획 4쪽   ·   면접 1쪽"})
    sheet.pdf(path=str(out / "front.pdf"), prefer_css_page_size=True, print_background=True)
    sheet.close()
    (out / "front.json").write_text(json.dumps(rows), encoding="utf-8")
