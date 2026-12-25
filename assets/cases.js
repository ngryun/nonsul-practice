// One problem sheet for the study page, both practice windows and the printed book.
function caseMaterials(lesson) {
  const data = lesson.caseStudy;
  const box = document.createElement("div");
  box.className = "case-materials";
  const add = (tag, text, kind) => {
    const item = document.createElement(tag);
    if (kind) item.className = kind;
    item.textContent = text;
    box.append(item);
    return item;
  };
  [data, data.second].forEach((source, i) => {
    add("strong", "자료 " + (i + 1) + " · " + source.caption);
    add("p", lesson.plan.materials[i]);
    const table = document.createElement("table");
    table.setAttribute("aria-label", source.caption);
    if (i) table.className = "case-compare";
    const row = table.createTHead().insertRow();
    for (const name of source.headers) {
      const th = document.createElement("th");
      th.scope = "col";
      th.textContent = name;
      row.append(th);
    }
    const tbody = table.createTBody();
    for (const [label, ...values] of source.rows) {
      const tr = tbody.insertRow();
      const th = document.createElement("th");
      th.scope = "row";
      th.textContent = label;
      tr.append(th);
      for (const value of values) tr.insertCell().textContent = value;
    }
    box.append(table);
  });
  const voices = add("ul", "", "case-voices");
  for (const [speaker, words] of data.second.voices) {
    const line = document.createElement("li");
    const name = document.createElement("b");
    name.textContent = speaker;
    line.append(name, "“" + words + "”");
    voices.append(line);
  }
  add("small", "모의문항을 위해 만든 가상 수치와 사례입니다.");
  // The conditions belong to the planning task. The essay and interview ask their own questions.
  if (lesson.format === "plan") {
    add("strong", "작성 조건");
    const list = add("ol", "", "case-conditions");
    for (const text of lesson.plan.conditions) {
      const li = document.createElement("li");
      li.textContent = text;
      list.append(li);
    }
  }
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
