// The parts shared by the problem sheets of the case topics and of the essays.
function materialTable({ caption, headers, rows }) {
  const table = document.createElement("table");
  table.setAttribute("aria-label", caption);
  const row = table.createTHead().insertRow();
  for (const name of headers) {
    const th = document.createElement("th");
    th.scope = "col";
    th.textContent = name;
    row.append(th);
  }
  const tbody = table.createTBody();
  for (const [label, ...values] of rows) {
    const tr = tbody.insertRow();
    const th = document.createElement("th");
    th.scope = "row";
    th.textContent = label;
    tr.append(th);
    for (const value of values) tr.insertCell().textContent = value;
  }
  return table;
}
// Figures that can be compared at a glance are drawn instead of listed. Every value stays written beside its mark,
// so the chart reads the same on paper and by a screen reader. A material names its chart in `chart`:
//   a list with one bar for each row, [count, asked] or [count, asked, whole]. The light part of a bar is everyone
//     asked, and `whole` is the length they are drawn against when a row asks only some of the people of another row.
//     A row with two groups lists two bars. A row that counts something else has null and keeps its figure only;
//   "stack" for the parts of a count in the last three columns;
//   "months" for two columns of months.
function materialChart({ caption, headers, rows, chart }) {
  const part = (name, role = "", text = "") => {
    const item = document.createElement(["table", "row", ""].includes(role) ? "div" : "span");
    if (name) item.className = name;
    if (role) item.setAttribute("role", role);
    item.textContent = text;
    return item;
  };
  // Half-width letters and figures take about .6em, Korean letters almost a full em.
  const width = text => [...text].reduce((sum, letter) => sum + (letter > "\u2000" ? .96 : letter === " " ? .28 : letter === "%" ? .95 : .62), 0);
  const longest = texts => Math.max(...texts.map(width)).toFixed(1) + "em";
  const bars = Array.isArray(chart) ? chart.map(row => row && (Array.isArray(row[0]) ? row : [row])) : null;
  const series = bars ? bars.find(Boolean).length : chart === "stack" ? 3 : 2;
  const names = headers.length - series, kinds = ["one", "two", "three"];
  const box = part("case-chart", "table");
  box.setAttribute("aria-label", caption);
  box.style.setProperty("--tag", longest(rows.map(row => row[0])));
  // The names take the room of the longest one, and with a short first column that of both.
  const second = Math.max(...rows.map(row => width(row.slice(1, names).join(""))));
  box.style.setProperty("--names", (Math.max(...rows.map(row => width(row[0]))) + (second && second + .7)).toFixed(1) + "em");
  box.style.setProperty("--value", bars ? longest(rows.flatMap(row => row.slice(names))) : "0em");
  const line = (cells, marks) => {
    const row = part("", "row"), head = part("chart-names");
    head.append(...cells);
    row.append(head, marks);
    box.append(row);
  };

  const key = part("chart-key");
  if (series > 1) key.append(...kinds.slice(0, series).map((kind, i) => part(kind, "columnheader", headers[names + i])));
  else {
    for (const [kind, text] of [["one", "해당"], ["rest", "전체"]]) key.append(part(kind, "presentation", text));
    key.setAttribute("aria-hidden", "true");
  }
  line([], key);

  const months = text => [...text.matchAll(/(\d+)(?:~(\d+))?월/g)].map(([, from, to]) => [+from, +(to || from)]);
  const dates = chart === "months" ? rows.flatMap(row => row.slice(names).flatMap(months).flat()) : [];
  const start = Math.min(...dates), count = Math.max(...dates) - start + 1;
  if (chart === "months") {
    box.style.setProperty("--months", count);
    const axis = part("chart-months chart-axis");
    axis.setAttribute("aria-hidden", "true");
    for (let month = start; month < start + count; month += 1) axis.append(part("", "presentation", month + "월"));
    line([], axis);
  }
  const most = chart === "stack" ? Math.max(...rows.map(row => row.slice(names).reduce((sum, text) => sum + parseInt(text), 0))) : 0;

  rows.forEach((row, i) => {
    const marks = part(chart === "stack" ? "chart-stack" : "chart-bars");
    row.slice(names).forEach((text, j) => {
      const cell = part("", "cell");
      const mark = (parent, style) => Object.assign(parent.appendChild(document.createElement("i")).style, style);
      if (chart === "stack") {
        const amount = parseInt(text);
        cell.className = kinds[j];
        cell.style.width = 100 * amount / most + "%";
        cell.setAttribute("aria-label", text);
        if (amount) cell.textContent = amount;
        else cell.hidden = true;
      } else if (chart === "months") {
        cell.className = "chart-months " + kinds[j];
        const spans = months(text);
        for (const [from, to] of spans) mark(cell, { gridColumn: from - start + 1 + " / " + (to - start + 2) });
        const label = cell.appendChild(document.createElement("b"));
        label.textContent = text;
        label.style.gridColumn = spans[0][1] - start + 2 + " / -1";
      } else {
        const figures = bars[i]?.[j];
        cell.className = "chart-bar " + kinds[j] + (figures ? "" : " plain");
        if (figures) {
          const [amount, asked, whole = asked] = figures;
          const track = cell.appendChild(document.createElement("i"));
          mark(track, { width: 100 * asked / whole + "%" });
          mark(track.firstChild, { width: 100 * amount / asked + "%" });
          // A published rate keeps its decimal place.
          track.title = +(100 * amount / asked).toFixed(Number.isInteger(amount) ? 0 : 1) + "%";
        }
        cell.appendChild(document.createElement("b")).textContent = text;
      }
      marks.append(cell);
    });
    line(row.slice(0, names).map((text, j) => part("", j ? "cell" : "rowheader", text)), marks);
  });
  return box;
}
function materialVoices(voices, quoted = true) {
  const list = document.createElement("ul");
  list.className = "case-voices";
  for (const [speaker, words] of voices) {
    const line = document.createElement("li");
    const name = document.createElement("b");
    name.textContent = speaker;
    line.append(name, quoted ? "“" + words + "”" : words);
    list.append(line);
  }
  return list;
}
function materialConditions(conditions) {
  const list = document.createElement("ol");
  list.className = "case-conditions";
  for (const text of conditions) {
    const li = document.createElement("li");
    li.textContent = text;
    list.append(li);
  }
  return list;
}
function materialSheet(kind = "") {
  const box = document.createElement("div");
  box.className = ("case-materials " + kind).trim();
  const add = (tag, text) => {
    const item = document.createElement(tag);
    item.textContent = text;
    box.append(item);
  };
  return { box, add };
}
// Every day's planning task ends with these two conditions.
const PLAN_CONDITIONS = [
  "개요표에 추진과제 4개와 과제별 세부 사업 3개를 제시하고, 실행 방법과 평가 및 환류 방안을 포함하여 A4 4쪽 이내로 작성하시오.",
  "예산은 가상의 단가와 수량, 횟수를 정해 사업별 산출내역과 총액을 천원 단위로 제시하시오."
];
const MATERIALS_NOTE = "모의문항을 위해 만든 가상 수치와 사례입니다.";
const PROMPT_NOTE = "모의문항을 위해 만든 가상 사례입니다.";

// One problem sheet for the study page, both practice windows and the printed book.
function caseMaterials(lesson) {
  const data = lesson.caseStudy;
  const { box, add } = materialSheet();
  [data, data.second].forEach((source, i) => {
    add("strong", "자료 " + (i + 1) + " · " + source.caption);
    add("p", lesson.plan.materials[i]);
    const table = source.chart ? materialChart(source) : materialTable(source);
    if (i) table.classList.add("case-compare");
    box.append(table);
  });
  box.append(materialVoices(data.second.voices));
  add("small", MATERIALS_NOTE);
  // The conditions belong to the planning task. The essay and interview ask their own questions.
  if (lesson.format === "plan") {
    add("strong", "작성 조건");
    box.append(materialConditions(lesson.plan.conditions));
  }
  return box;
}

// A case topic brings either a sheet of its own or the two linked materials of its essay.
function problemSheet(lesson) {
  return lesson.essayMaterials ? essayMaterials(lesson) : caseMaterials(lesson);
}

// Share the width by the longest cell of each column, so that a column of figures does not squeeze a column of
// sentences. The square root keeps short columns readable, and a long word gets room on a narrow screen.
// Sentences are read from the left.
function fitColumns(table, { headers, rows }) {
  const longest = headers.map((_, i) => Math.max(...rows.map(row => row[i].length)));
  const shares = longest.map((length, i) => {
    const words = [headers, ...rows].flatMap(row => row[i].split(" "));
    return Math.max(Math.sqrt(Math.min(30, Math.max(5, length, headers[i].length / 2))),
      .65 * Math.min(7, Math.max(...words.map(word => word.length))));
  });
  const total = shares.reduce((sum, share) => sum + share, 0);
  const columns = document.createElement("colgroup");
  for (const share of shares) {
    const column = document.createElement("col");
    column.style.width = (100 * share / total).toFixed(1) + "%";
    columns.append(column);
  }
  table.prepend(columns);
  for (const row of table.rows) {
    longest.forEach((length, i) => { if (i && length > 16) row.cells[i].className = "case-text"; });
  }
}

// The materials a practice starts from. As in the exam, a day may give its plan (`planMaterials`: the conditions and
// a survey of one district) and its interview (`interviewMaterials`: one short scene) something of their own.
// A day without them works from the two materials of its essay in all three.
function taskMaterials(lesson) {
  return lesson[lesson.format + "Materials"] || lesson.essayMaterials;
}
function interviewSheet(lesson) {
  return lesson?.format === "interview" && !!taskMaterials(lesson);
}

// The materials of a practice and the conditions of its question. A material has a caption and any of
// a table (headers, rows) or its chart, sentences (text), written records (notes) and quotations (voices).
// Published figures name their `source`.
function essayMaterials(lesson) {
  const { box, add } = materialSheet("essay-materials");
  const materials = taskMaterials(lesson), prompt = materials.length === 1;
  materials.forEach((source, i) => {
    add("strong", (prompt ? "제시문" : "자료 " + (i + 1)) + " · " + source.caption);
    if (source.chart) box.append(materialChart(source));
    else if (source.rows) {
      const table = materialTable(source);
      fitColumns(table, source);
      box.append(table);
    }
    for (const text of source.text || []) add("p", text);
    if (source.notes) box.append(materialVoices(source.notes, false));
    if (source.voices) box.append(materialVoices(source.voices));
  });
  // A first material copied from the plan is real, so the note then names only the second.
  add("small", prompt ? PROMPT_NOTE : materials[0].source ? "자료 1 출처: " + materials[0].source :
    materials[0].fromPlan ? "자료 2는 모의문항용 가상 수치와 사례입니다." : MATERIALS_NOTE);
  // The interview question says all it asks.
  if (lesson.format === "interview") return box;
  const plan = lesson.format === "plan";
  add("strong", plan ? "작성 조건" : "조건");
  box.append(materialConditions(plan ? [...lesson.plan.conditions, ...PLAN_CONDITIONS] : lesson.essayConditions));
  return box;
}

function caseReviewNotes(lesson, open = false) {
  const details = document.createElement("details");
  details.className = "case-analysis";
  details.open = open;
  const summary = document.createElement("summary");
  summary.textContent = lesson.format === "plan" ? "자료 해석과 기획안 점검" : "자료 해석 예시";
  const notes = document.createElement("ul");
  for (const text of lesson.caseStudy.analysis) {
    const li = document.createElement("li");
    li.textContent = text;
    notes.append(li);
  }
  details.append(summary, notes);
  if (lesson.format === "plan") {
    const heading = document.createElement("strong");
    heading.textContent = "작성 후 스스로 점검하기";
    details.append(heading);
    for (const text of lesson.caseStudy.checks) {
      const line = document.createElement("label");
      const input = document.createElement("input");
      input.type = "checkbox";
      line.append(input, text);
      details.append(line);
    }
  }
  return details;
}
