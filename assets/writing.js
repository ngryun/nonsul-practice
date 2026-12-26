// Local HWP practice. The study page owns the topic library and backup format.
(() => {
  "use strict";
  const lab = $("paperLab");
  const sheetStarts = [0, 18, 39, 64, 88];
  const sheetNames = ["기본 방향과 개요", "추진 기반과 교육과정", "중점학교와 교원 연수", "지원 체계와 예산"];
  // The tables of the form that are written in, named by their paragraph.
  const OUTLINE = 17, BRIEFING = 21, TRAINING = 52, BUDGET = 80;
  // Outline titles and corresponding headings share one draft field.
  const linked = {
    "17:6:0": "20", "17:6:1": "22", "17:6:2": "30",
    "17:9:0": "36", "17:9:1": "39", "17:9:2": "47",
    "17:12:0": "51", "17:12:1": "53", "17:12:2": "62",
    "17:15:0": "65", "17:15:1": "67", "17:15:2": "75"
  };
  const subheads = new Set(Object.values(linked));
  const marker = text => text.match(/^\s*[가나다]\. /)[0];
  const scripts = new Map();
  let current, engine, running, tick, saveTimer, generation = 0;
  const images = [];
  const node = (tag, name, text) => {
    const n = document.createElement(tag);
    if (name) n.className = name;
    if (text != null) n.textContent = text;
    return n;
  };
  function load(script) {
    if (!scripts.has(script)) {
      scripts.set(script, new Promise((resolve, reject) => {
        const tag = document.createElement("script");
        tag.src = "assets/rhwp/" + script + ".js";
        tag.onload = resolve;
        tag.onerror = () => {
          scripts.delete(script);
          reject(new Error("연습장 파일을 불러오지 못했습니다."));
        };
        document.head.append(tag);
      }));
    }
    return scripts.get(script);
  }
  function bytes(base64) {
    const raw = atob(base64);
    const data = new Uint8Array(raw.length);
    for (let i = 0; i < data.length; i++) data[i] = raw.charCodeAt(i);
    return data;
  }
  async function inflate(encoded) {
    const stream = new Blob([bytes(encoded)]).stream().pipeThrough(new DecompressionStream("gzip"));
    return new Response(stream).arrayBuffer();
  }
  async function initCore() {
    await load("core.min");
    const [glue, wasm] = await Promise.all(window.rhwpPacked.map(inflate));
    const url = URL.createObjectURL(new Blob([glue], {type: "text/javascript"}));
    const ctx = document.createElement("canvas").getContext("2d");
    window.measureTextWidth = (font, text) => {
      ctx.font = font;
      return ctx.measureText(text).width;
    };
    try {
      const mod = await import(url);
      await mod.default({module_or_path: wasm});
      delete window.rhwpPacked;
      return mod.HwpDocument;
    } finally {
      URL.revokeObjectURL(url);
    }
  }
  function core() {
    if (!engine) engine = initCore().catch(error => { engine = null; throw error; });
    return engine;
  }
  // A page as a picture. Hangul gives an opening quotation mark a full-width cell and draws it
  // at the right; a font standing in for the form's draws it at the left, so it is moved across.
  function picture(doc, page) {
    const svg = doc.renderPageSvg(page).replace(
      /<text x="([\d.]+)"([^>]* font-size="([\d.]+)"[^>]*>[‘“]<\/text>)/g,
      (_, x, rest, size) => '<text text-anchor="end" x="' + (Number(x) + Number(size)) + '"' + rest);
    return URL.createObjectURL(new Blob([svg], {type: "image/svg+xml"}));
  }

  function notice(text = "") {
    $("wrNotice").hidden = !text;
    $("wrNotice").textContent = text;
  }
  function elapsed() {
    const ms = current.draft.elapsed + (running ? Date.now() - running : 0);
    return current.plan ? Math.min(PLAN_TIME, ms) : ms;
  }
  function clock() {
    const ms = elapsed();
    const end = current.plan && ms >= PLAN_TIME;
    $("wrTime").textContent = formatElapsed(current.plan ? Math.ceil((PLAN_TIME - ms) / 1000) * 1000 : ms);
    $("wrTime").classList.toggle("expired", end);
    $("wrRun").disabled = end;
    $("wrRun").textContent = end ? "시간 종료" : running ? "일시정지" : ms ? "계속" : "시간 재기";
    if (end && running) pause();
  }
  function save() {
    clearTimeout(saveTimer);
    if (!current) return;
    const {topic, draft} = current;
    topic.paperDraft = {...draft, form: PAPER_FORM, elapsed: elapsed()};
    topic.updatedAt = Date.now();
    const ok = persistTopicLibrary();
    $("wrSave").textContent = ok ? "자동 저장됨" : "저장 실패";
    $("wrSave").classList.toggle("warn", !ok);
    if (!ok) notice("브라우저 저장 공간을 확인하세요. 닫기 전에 한글 파일로 저장할 수 있습니다.");
  }
  function pause() {
    if (!current) return;
    current.draft.elapsed = elapsed();
    clearInterval(tick);
    running = 0;
    clock();
    save();
  }
  $("wrRun").onclick = () => {
    if (running) return pause();
    running = Date.now();
    tick = setInterval(clock, 250);
    clock();
  };
  $("wrReset").onclick = () => {
    pause();
    current.draft.elapsed = 0;
    clock();
    save();
  };
  window.addEventListener("pagehide", () => { if (current) pause(); });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && current) save();
  });

  const tabs = [$("wrPromptTab"), $("wrOutlineTab"), $("wrSampleTab")];
  function reference(tab = $("wrPromptTab")) {
    const {lesson, topic, plan} = current;
    const panel = $("wrReference");
    if (current.tab) current.positions.set(current.tab, panel.scrollTop);
    current.tab = tab;
    tabs.forEach(item => item.setAttribute("aria-pressed", String(item === tab)));
    panel.replaceChildren();
    const section = (label, body, kind) => panel.append(node("h3", "", label), node("p", kind, body));
    section(plan ? "기획 과제" : "논제", lesson.question, "wr-question");
    if (tab === $("wrSampleTab")) {
      const text = node("p", "wr-answer");
      showPracticeExample(text, topic.sourceText || lesson.answer);
      panel.append(node("h3", "", "예시답안"), text);
    } else if (tab === $("wrOutlineTab")) {
      section("핵심 생각", lesson.focus);
      if (lesson.caseStudy) panel.append(caseReviewNotes(lesson, true));
      const flow = node("ol", "wr-flow");
      for (const point of lesson.outline) flow.append(node("li", "", point));
      panel.append(node("h3", "", plan ? "기획안 구성" : "논술 전개 순서"), flow);
    } else {
      // A case sheet already carries its materials and, for a plan, its conditions.
      if (lesson.essayMaterials && !plan) panel.append(essayMaterials(lesson));
      else if (lesson.caseStudy) panel.append(caseMaterials(lesson));
      else if (plan) {
        lesson.plan.materials.forEach((s, i) => section("가상 자료 " + (i + 1), s));
        section("작성 조건", $("planCondition").textContent);
      }
      if (!plan) {
        section("분량", "공백과 줄바꿈을 포함해 1,700자 안팎으로 작성하세요.");
        section("퇴고할 때", "서론에서 관점과 논의 방향을 밝혔나요? 본론은 ‘첫째’부터 주장으로 시작하고 누가 무엇을 할지 이어지나요? 자료의 수치와 조건, 어려움마다의 대안도 확인해 보세요.");
      }
    }
    panel.scrollTop = current.positions.get(tab) || 0;
  }
  function expand(value) {
    lab.classList.toggle("reference-open", value);
    $("wrCollapse").setAttribute("aria-expanded", String(value));
    $("wrCollapse").textContent = value ? "접기" : "펼치기";
  }
  $("wrCollapse").onclick = () => expand(!lab.classList.contains("reference-open"));
  for (const tab of tabs) tab.onclick = () => { expand(true); reference(tab); };

  function totalCost(fields) {
    const amounts = [8, 13, 18, 23, 28].map(i => (fields[BUDGET + ":" + i + ":0"] || "").trim());
    if (!amounts.some(Boolean)) return "";
    if (amounts.some(s => s && !/^(?:\d+|\d{1,3}(?:,\d{3})+)$/.test(s))) return null;
    const total = amounts.reduce((sum, s) => sum + Number(s.replaceAll(",", "")), 0);
    return Number.isSafeInteger(total) ? total.toLocaleString("ko-KR") : null;
  }
  function updateCounter() {
    const {plan, draft} = current;
    const meter = $("wrMeasure");
    const count = Array.from(draft.fields.essay || "").length;
    meter.classList.toggle("over", !plan && count > 1700);
    if (plan) {
      meter.textContent = "서식 " + (draft.sheet + 1) + " / 4쪽";
      if ($("wrTotal")) {
        const amount = totalCost(draft.fields);
        $("wrTotal").textContent = amount === null ? "확인" : amount;
        $("wrTotal").title = amount === null ? "금액 칸에 숫자만 입력하세요." : "입력한 금액의 합계";
      }
    } else {
      meter.replaceChildren(node("strong", "", count.toLocaleString("ko-KR")), " / 1,700자");
    }
  }
  function fit(area) {
    if (!area.clientWidth) return;
    const stage = $("wrStage");
    const top = stage.scrollTop;
    area.style.height = "auto";
    area.style.height = (area.scrollHeight + area.offsetHeight - area.clientHeight) + "px";
    stage.scrollTop = top;
  }
  const fitFields = () => $("wrBody").querySelectorAll("textarea").forEach(fit);
  new ResizeObserver(fitFields).observe($("wrStage"));
  function field(key, label, placeholder = "") {
    const area = node("textarea");
    const id = linked[key] || String(key);
    area.rows = 1;
    area.spellcheck = false;
    area.setAttribute("aria-label", label);
    area.dataset.field = id;
    const row = subheads.has(id) ? window.rhwpPlan.rows[id] : "";
    area.value = current.draft.fields[id] ?? (row ? row.slice(marker(row).length) : "");
    area.placeholder = placeholder;
    area.addEventListener("input", () => {
      const value = current.plan ? area.value.replace(/\n/g, " ") : area.value;
      if (area.value !== value) area.value = value;
      current.draft.fields[id] = value;
      fit(area);
      updateCounter();
      $("wrSave").textContent = "저장 중";
      clearTimeout(saveTimer);
      saveTimer = setTimeout(save, 300);
    });
    return area;
  }
  function formTable(idx, rows) {
    const wrap = node("div", "wr-table-wrap");
    const table = node("table", "wr-table-" + idx);
    const widths = {[OUTLINE]:[16,33,51], [BRIEFING]:[28,16,56], [TRAINING]:[28,16,56], [BUDGET]:[28,20,27,14,11]};
    const captions = {[OUTLINE]:"개요표", [BRIEFING]:"사전 협의", [TRAINING]:"교사 연수", [BUDGET]:"예산 운영 계획"};
    table.setAttribute("aria-label", captions[idx] || rows[0][0][1][0]);
    const group = node("colgroup");
    for (const width of widths[idx] || [25,5,70]) {
      const col = node("col");
      col.style.width = width + "%";
      group.append(col);
    }
    table.append(group);
    let cell = 0;
    rows.forEach((row, r) => {
      const tr = table.insertRow();
      row.forEach(([span, lines], c) => {
        const header = (!r && [BRIEFING,TRAINING,BUDGET].includes(idx)) || (!c && idx !== BUDGET) || (idx === BUDGET && r === 6 && !c);
        const td = node(header ? "th" : "td");
        td.colSpan = span;
        tr.append(td);
        lines.forEach((prefix, p) => {
          const key = [idx, cell, p].join(":");
          if (idx === BUDGET && cell === 31) {
            const total = node("output");
            total.id = "wrTotal";
            td.append(total);
          } else if (linked[key] || (!prefix && widths[idx] && !(idx === BUDGET && r === 6))) {
            const line = node("div", "wr-field");
            const number = linked[key] ? marker(prefix) : "";
            const label = idx === OUTLINE ? row[0][1][0] + " " + number : captions[idx] + " " + r + "행 " + rows[0][c][1][0];
            if (number) line.append(node("span", "", number));
            const input = field(key, label);
            if (idx === BUDGET && c === 3) input.inputMode = "numeric";
            line.append(input);
            td.append(line);
          } else {
            td.append(node("div", "", prefix));
          }
        });
        cell++;
      });
    });
    wrap.append(table);
    return wrap;
  }
  function planSheet(page) {
    const body = $("wrBody");
    let heading = "";
    for (let n = sheetStarts[page]; n < sheetStarts[page + 1]; n++) {
      const row = window.rhwpPlan.rows[n];
      if (Array.isArray(row)) {
        body.append(formTable(n, row));
        continue;
      }
      if (!n) {
        const title = node("div", "wr-field wr-plan-name");
        title.append(node("span", "", "2027학년도"), field("0","기획안 제목","사업명 입력"), node("span","","계획"));
        body.append(title);
      } else if (/^\d+\./.test(row)) {
        const [name, caption] = row.split(/ {5,}/);
        heading = name;
        const title = node("h3", "", name);
        if (caption) title.append(node("small", "", caption));
        body.append(title);
      } else {
        const label = subheads.has(String(n)) ? marker(row).trim() : row.trim();
        const active = row.endsWith(" ") || subheads.has(String(n));
        const line = node("div", active ? "wr-field" : "wr-fixed");
        line.style.setProperty("--indent", (row.search(/\S/) * .45) + "em");
        line.append(node("span", "", label));
        if (active) line.append(field(n, (heading || sheetNames[page]) + " " + label));
        body.append(line);
      }
    }
    sheetNames.forEach((label, i) => {
      const button = node("button", "", (i+1) + "쪽");
      button.type = "button";
      button.title = label;
      if (page === i) button.setAttribute("aria-current","page");
      button.onclick = () => {
        current.draft.sheet = i;
        save();
        edit();
      };
      $("wrNav").append(button);
    });
  }
  function mode(preview) {
    $("wrWrite").setAttribute("aria-pressed", String(!preview));
    $("wrPreview").setAttribute("aria-pressed", String(preview));
    $("wrSheet").hidden = preview;
    $("wrNav").hidden = preview;
    $("wrPages").hidden = !preview;
    $("wrPrint").hidden = !preview;
    $("wrFresh").hidden = preview;
    $("wrStage").scrollTop = 0;
  }
  function clearPreview() {
    $("wrPages").replaceChildren();
    for (const url of images.splice(0)) URL.revokeObjectURL(url);
  }
  function edit(resume = false) {
    mode(false);
    notice();
    clearPreview();
    const {plan, draft} = current;
    $("wrHint").textContent = !plan ? "공백·줄바꿈 포함" : [
      "개요와 세부 계획의 사업명은 함께 바뀝니다.", "Tab 키로 다음 칸 이동",
      "Tab 키로 다음 칸 이동", "금액을 입력하면 총액이 계산됩니다."
    ][draft.sheet];
    if (resume) {
      updateCounter();
      fitFields();
      $("wrStage").scrollTop = current.scrollTop;
      return;
    }
    $("wrBody").replaceChildren();
    $("wrNav").replaceChildren();
    $("wrRunning").textContent = plan ? sheetNames[draft.sheet] : "논술 답안지";
    if (plan) planSheet(draft.sheet);
    else {
      const area = field("essay","논술 답안","여기에 논술 답안을 작성하세요.");
      area.id = "wrEssay";
      $("wrBody").append(area);
    }
    updateCounter();
    fitFields();
  }

  // Materialize only fields from this trusted template. User content is always
  // inserted as plain text and the preview uses non-executable image elements.
  function fillPlan(doc, fields) {
    const amount = totalCost(fields);
    if (amount === null) throw new RangeError("예산 표의 금액을 천원 단위의 정수로 입력해 주세요.");
    if (fields[0]) doc.replaceText(0, 0, 0, doc.getParagraphLength(0,0), "2027학년도 " + fields[0] + " 계획");
    window.rhwpPlan.rows.forEach((row, i) => {
      if (typeof row === "string") {
        if (subheads.has(String(i)) && fields[i] !== undefined) {
          doc.replaceText(0, i, 0, doc.getParagraphLength(0,i), marker(row) + fields[i]);
        } else if (i && row.endsWith(" ") && fields[i]) {
          doc.insertText(0, i, doc.getParagraphLength(0,i), fields[i]);
        }
        return;
      }
      // Leave room between each inline table and the following section.
      if (i !== OUTLINE) doc.applyParaFormat(0, i + 1, JSON.stringify({spacingBefore:1200}));
      if (![OUTLINE,BRIEFING,TRAINING,BUDGET].includes(i)) return;
      let cell = 0;
      for (const tr of row) for (const [, lines] of tr) {
        lines.forEach((prefix, p) => {
          const key = [i, cell, p].join(":");
          if (prefix && !linked[key]) return;
          const value = key === BUDGET + ":31:0" ? amount : fields[linked[key] || key];
          if (linked[key] && value !== undefined) {
            const offset = marker(prefix).length;
            if (prefix.length > offset) doc.deleteTextInCell(0, i, 0, cell, p, offset, prefix.length - offset);
          }
          if (value) doc.insertTextInCell(0, i, 0, cell, p, doc.getCellParagraphLength(0,i,0,cell,p), value);
        });
        cell++;
      }
    });
  }
  // An example answer follows the form line by line: one line for each paragraph and for
  // each row of a table. A line the form has no place for stops the work.
  const numbered = /^ *(?:\d+[.)]|[가-하][.)]|\(\d+\)|\([가-하]\)) /;
  function fillExample(doc, text) {
    const lines = text.trimEnd().split(/\r?\n/);
    let n = 0, gap = false;
    const next = (fits = () => true) => {
      const line = lines[n++];
      if (line === undefined || !fits(line)) {
        throw new RangeError("예시답안의 " + n + "번째 줄이 한글 서식의 줄 구성과 다릅니다. 줄을 나누거나 합치지 않은 답안만 한글 문서로 옮길 수 있습니다.");
      }
      return line;
    };
    const cells = (count, first) => next(line => {
      const values = line.trim().split(/ {2}|\t/);
      return values.length === count && (!first || values[0] === first);
    }).trim().split(/ {2}|\t/);
    const put = (i, cell, p, value) => {
      const length = doc.getCellParagraphLength(0, i, 0, cell, p);
      if (length) doc.deleteTextInCell(0, i, 0, cell, p, 0, length);
      if (value) doc.insertTextInCell(0, i, 0, cell, p, 0, value);
    };
    window.rhwpPlan.rows.forEach((row, i) => {
      if (typeof row === "string") {
        if (!i) return doc.replaceText(0, 0, 0, doc.getParagraphLength(0, 0), next(line => line.trim()).trim());
        // The budget heading shares its paragraph with the caption of the table.
        const caption = row.search(/\S {5,}\S/) + 1;
        const name = caption ? row.slice(0, caption) : row;
        const line = next(s => s.match(numbered)?.[0] === name.match(numbered)[0]);
        if (!line.startsWith(name)) doc.replaceText(0, i, 0, name.length, line);
        else if (line.length > name.length) doc.insertText(0, i, name.length, line.slice(name.length));
        if (caption) next();
        // Spaces set the depth of an item in the text; in the document its later lines hang under it.
        const depth = name.search(/\S/);
        const shape = gap ? {spacingBefore: 1200} : {};
        if (depth) {
          doc.deleteText(0, i, 0, depth);
          Object.assign(shape, {marginLeft: depth * 1300, indent: -2600});
        }
        if (gap || depth) doc.applyParaFormat(0, i, JSON.stringify(shape));
        gap = false;
        return;
      }
      gap = i !== OUTLINE;
      const banner = row.length === 1;
      let cell = 0;
      for (const tr of row) {
        if (banner || i === OUTLINE) {
          // A label and a title: a task above its projects, or a row of the outline,
          // where the three projects of a task follow on lines of their own.
          put(i, cell + (banner ? 2 : 1), 0, cells(2, tr[0][1][0])[1]);
          if (!banner && tr.length === 3) {
            tr[2][1].forEach((prefix, p) => put(i, cell + 2, p, next(s => s.trimStart().startsWith(marker(prefix))).trim()));
          }
          cell += tr.length;
        } else {
          // The total at the foot of the budget spans the first three columns.
          const values = cells(tr[0][0] > 1 ? 2 : tr.length);
          tr.forEach((_, k) => put(i, cell++, 0, values[k] || ""));
        }
      }
    });
    if (n < lines.length) next(() => false);
  }
  // The study page shows its example plan as this document, a picture for each page.
  window.planDocumentPages = async text => {
    await load("plan-form");
    const HwpDocument = await core();
    const doc = new HwpDocument(bytes(window.rhwpPlan.document));
    try {
      // Lay the pages out once, after every line is in place.
      doc.beginBatch();
      fillExample(doc, text);
      doc.endBatch();
      return Array.from({length: doc.pageCount()}, (_, i) => picture(doc, i));
    } finally {
      doc.free();
    }
  };
  function fillEssay(doc, text) {
    doc.createBlankDocument();
    doc.setPageDef(0, JSON.stringify({
      marginLeft:5100, marginRight:5100, marginTop:4300, marginBottom:4300, marginHeader:1700, marginFooter:1700
    }));
    doc.beginBatch();
    text.split("\n").forEach((line, i) => {
      if (i) doc.splitParagraph(0, i-1, doc.getParagraphLength(0,i-1));
      if (line) doc.insertText(0, i, 0, line);
    });
    doc.endBatch();
  }
  async function output(download) {
    const action = download ? $("wrDownload") : $("wrPreview");
    const extension = $("wrType").value.toLowerCase();
    if (action.disabled || !current) return;
    const token = ++generation;
    save();
    notice("한글 문서를 준비하고 있습니다.");
    $("wrFresh").disabled = $("wrDownload").disabled = $("wrPreview").disabled = true;
    let doc;
    try {
      const HwpDocument = await core();
      if (token !== generation || !current) return;
      const {plan, draft, topic} = current;
      doc = plan ? new HwpDocument(bytes(window.rhwpPlan.document)) : HwpDocument.createEmpty();
      if (plan) fillPlan(doc, draft.fields);
      else fillEssay(doc, draft.fields.essay || "");
      const pages = doc.pageCount();
      if (!pages) throw new Error("빈 문서");
      notice(plan && pages > 4 ? "작성한 내용이 4쪽을 넘었습니다. 긴 항목과 표의 내용을 확인하세요." : "");
      if (download) {
        const binary = extension === "hwp" ? doc.exportHwp() : doc.exportHwpx();
        const name = createTopicDocumentFileStem(topic).replace(/-highlights$/, "");
        downloadBlobFile(name + "." + extension, new Blob([binary], {type: "application/octet-stream"}));
      } else {
        clearPreview();
        for (let i = 0; i < pages; i++) {
          const url = picture(doc, i);
          images.push(url);
          const img = node("img");
          img.alt = (i+1) + "쪽 미리보기";
          img.src = url;
          $("wrPages").append(img);
        }
        await Promise.all(Array.from($("wrPages").children, img => img.decode()));
        if (token !== generation) return;
        if (!$("wrSheet").hidden) current.scrollTop = $("wrStage").scrollTop;
        mode(true);
        $("wrMeasure").textContent = "A4 " + pages + "쪽";
        $("wrHint").textContent = "한글 문서 기준 · 글꼴에 따라 줄바꿈이 달라질 수 있습니다.";
      }
    } catch (e) {
      if (token !== generation) return;
      notice(e instanceof RangeError ? e.message : "한글 문서를 만들지 못했습니다. 작성한 내용은 유지됩니다. 다시 시도해 주세요.");
      console.error("rhwp", e);
    } finally {
      doc?.free();
      if (token === generation) $("wrFresh").disabled = $("wrDownload").disabled = $("wrPreview").disabled = false;
    }
  }
  $("wrWrite").onclick = () => { if ($("wrSheet").hidden) edit(true); };
  $("wrPreview").onclick = () => output(false);
  $("wrDownload").onclick = () => output(true);
  $("wrPrint").onclick = () => window.print();
  $("wrFresh").onclick = () => {
    if (!confirm("이 주제의 한글 연습 답안과 시간을 지우고 다시 쓸까요?\n보관하려면 취소한 뒤 먼저 한글 파일로 저장하세요.")) return;
    clearInterval(tick);
    running = 0;
    current.draft = {fields:{}, sheet:0, elapsed:0};
    current.positions.clear();
    current.tab = null;
    reference();
    edit();
    clock();
    save();
  };
  lab.addEventListener("keydown", event => {
    if (event.isComposing) return;
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "s") {
      event.preventDefault();
      output(true);
    } else if (current?.plan && event.target.matches("textarea") && event.key === "Enter") {
      event.preventDefault();
      const inputs = Array.from($("wrBody").querySelectorAll("textarea"));
      inputs[inputs.indexOf(event.target)+1]?.focus();
    }
  });
  $("openWriter").onclick = async () => {
    const topic = getSelectedTopic();
    const lesson = lessonById.get(topic?.id);
    if (!lesson || !["essay","plan"].includes(lesson.format)) return;
    const plan = lesson.format === "plan";
    if (!$("planWorkspace").hidden) setPlanWorkspace(false);
    stopTopicRecordingPlayback();
    const token = ++generation;
    const draft = normalizePaperDraft(topic.paperDraft) || {fields:{}, sheet:0, elapsed:0};
    current = {topic, lesson, draft, plan, positions:new Map()};
    $("wrKind").textContent = plan ? "기획" : "논술";
    $("wrTitle").textContent = lessonById.get(lesson.baseId).title;
    $("wrClockLabel").textContent = plan ? "남은 시간" : "경과 시간";
    $("wrSave").textContent = topic.paperDraft ? "자동 저장됨" : "이 브라우저에 자동 저장";
    $("wrSave").classList.remove("warn");
    $("wrFresh").disabled = $("wrDownload").disabled = $("wrPreview").disabled = true;
    $("wrBody").replaceChildren();
    $("wrNav").replaceChildren();
    expand(true);
    mode(false);
    clock();
    lab.showModal();
    reference();
    try {
      if (plan) await load("plan-form");
      if (!current || token !== generation) return;
      edit();
      $("wrFresh").disabled = $("wrDownload").disabled = $("wrPreview").disabled = false;
      if (!matchMedia("(max-width: 820px)").matches) $("wrBody").querySelector("textarea")?.focus({preventScroll:true});
    } catch (e) {
      notice("연습 서식을 불러오지 못했습니다. 잠시 후 다시 열어 주세요.");
      console.error(e);
    }
  };
  $("wrClose").onclick = () => lab.close();
  lab.addEventListener("close", () => {
    ++generation;
    pause();
    current = null;
    clearPreview();
    notice();
    $("wrBody").replaceChildren();
    $("wrReference").replaceChildren();
    renderWriterEntry();
  });
})();
