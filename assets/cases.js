// Keep the question and worked interpretation separate in all three practice modes.
function caseMaterials(lesson) {
  const data = lesson.caseStudy;
  const box = document.createElement("div");
  box.className = "case-materials";
  const title = document.createElement("strong");
  title.textContent = "자료 1 · " + data.caption;
  const source = document.createElement("p");
  source.textContent = lesson.plan.materials[0];
  const table = document.createElement("table");
  table.setAttribute("aria-label", data.caption);
  const row = table.createTHead().insertRow();
  for (const name of data.headers) {
    const th = document.createElement("th");
    th.scope = "col";
    th.textContent = name;
    row.append(th);
  }
  const tbody = table.createTBody();
  for (const [label, ...values] of data.rows) {
    const tr = tbody.insertRow();
    const th = document.createElement("th");
    th.scope = "row";
    th.textContent = label;
    tr.append(th);
    for (const value of values) tr.insertCell().textContent = value;
  }
  const second = document.createElement("strong");
  second.textContent = "자료 2 · 학교 현장의 목소리";
  const situation = document.createElement("p");
  situation.textContent = lesson.plan.materials[1];
  const note = document.createElement("small");
  note.textContent = "모의문항을 위해 만든 가상 수치와 사례입니다.";
  box.append(title, source, table, second, situation, note);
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
