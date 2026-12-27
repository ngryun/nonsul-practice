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
const MATERIALS_NOTE = "모의문항을 위해 만든 가상 수치와 사례입니다.";

// One problem sheet for the study page, both practice windows and the printed book.
function caseMaterials(lesson) {
  const data = lesson.caseStudy;
  const { box, add } = materialSheet();
  [data, data.second].forEach((source, i) => {
    add("strong", "자료 " + (i + 1) + " · " + source.caption);
    add("p", lesson.plan.materials[i]);
    const table = materialTable(source);
    if (i) table.className = "case-compare";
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

// The two linked materials of an essay and the conditions of its question. A material has a caption and any of
// a table (headers, rows), sentences (text), written records (notes) and quotations (voices).
function essayMaterials(lesson) {
  const { box, add } = materialSheet("essay-materials");
  lesson.essayMaterials.forEach((source, i) => {
    add("strong", "자료 " + (i + 1) + " · " + source.caption);
    if (source.rows) {
      const table = materialTable(source);
      fitColumns(table, source);
      box.append(table);
    }
    for (const text of source.text || []) add("p", text);
    if (source.notes) box.append(materialVoices(source.notes, false));
    if (source.voices) box.append(materialVoices(source.voices));
  });
  // A first material copied from the plan is real, so the note then names only the second.
  add("small", lesson.essayMaterials[0].fromPlan ? "자료 2는 모의문항용 가상 수치와 사례입니다." : MATERIALS_NOTE);
  add("strong", "조건");
  box.append(materialConditions(lesson.essayConditions));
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
