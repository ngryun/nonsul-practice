// A day is one continuous interview. The original 35-day calendar and its
// editable topics are independent of these two courses.
window.teacherCourses = (() => {
  "use strict";
  const key = "nonsul-practice/teacher-interviews-2027";
  // Where index.html does not load the two question files, the courses are not offered and their menus stay
  // hidden. Progress saved earlier stays in the browser. A backup carries it as it is, and a backup's progress
  // is left out on import, because there are no questions here to check it against.
  if (typeof ELEMENTARY_INTERVIEWS === "undefined" || typeof SECONDARY_INTERVIEWS === "undefined") {
    const shaped = entry => Number.isInteger(entry?.day) && [entry.completed, entry.checks].every(Array.isArray)
      && entry.completed.every(Number.isInteger) && entry.checks.every(check => typeof check === "string");
    const snapshot = () => {
      try {
        const saved = JSON.parse(localStorage.getItem(key));
        return shaped(saved?.elementary) && shaped(saved?.secondary) ? saved : undefined;
      } catch {
        return undefined;
      }
    };
    return {key, offered:false, normalize:() => null, snapshot, restore() {}, leave() {}};
  }
  const courses = {
    elementary: { name:"초등", days:ELEMENTARY_INTERVIEWS, prepCount:1, notice:58607, exam:"1월 6일(수)", examDay:"2027-01-06" },
    secondary: { name:"중등", days:SECONDARY_INTERVIEWS, prepCount:3, notice:59019, exam:"1월 21일(목)", examDay:"2027-01-21" }
  };
  const stages = [
    [1, "교직관과 교사의 역할"], [5, "수업과 평가"], [9, "생활지도와 상담"],
    [13, "학교폭력·교권·안전"], [16, "보호자와 동료 협력"], [20, "강원 지역과 작은학교"],
    [22, "학생 맞춤 지원과 진로"], [25, "실전 모의면접"]
  ];
  // From this day on, the questions stay hidden until the mock interview starts.
  const mockDay = stages.at(-1)[0];
  // A day is saved under the number it first had, so earlier progress and
  // recordings stay with their day. Days 24 to 26 were written after the two
  // mock interviews (22 and 23) and are studied before them.
  const savedNumbers = Array.from({length:21}, (_, i) => i + 1).concat(24, 25, 26, 22, 23);
  const savedDay = shown => savedNumbers[shown - 1];
  const shownDay = number => savedNumbers.indexOf(number) + 1;
  const section = $("teacherSection");
  const tools = $("backupTools").parentElement;
  const book = document.querySelector(".book-link");
  let level, day, question, progress, libraryChanged = false;
  const empty = () => ({ day:1, completed:[], checks:[] });

  function normalize(data) {
    const result = {};
    for (const [id, course] of Object.entries(courses)) {
      const entry = data?.[id];
      const validDay = n => Number.isInteger(n) && n >= 1 && n <= course.days.length;
      const validCheck = value => {
        if (typeof value !== "string" || !/^[1-9]\d?-\d-\d$/.test(value)) return false;
        const [d, i, j] = value.split("-").map(Number);
        return !!course.days[shownDay(d) - 1]?.questions[i]?.checks[j];
      };
      if (!validDay(entry?.day) || !Array.isArray(entry.completed) || !entry.completed.every(validDay)
          || !Array.isArray(entry.checks) || !entry.checks.every(validCheck)) {
        throw new Error("invalid-teacher-progress");
      }
      result[id] = {day:entry.day, completed:[...new Set(entry.completed)], checks:[...new Set(entry.checks)]};
    }
    return result;
  }

  function warn(message = "") {
    $("teacherWarning").textContent = message;
    $("teacherWarning").hidden = !message;
  }
  function read() {
    const raw = localStorage.getItem(key);
    return raw === null ? {elementary:empty(), secondary:empty()} : normalize(JSON.parse(raw));
  }
  function load() {
    try {
      progress = read();
      warn();
    } catch {
      progress ??= {elementary:empty(), secondary:empty()};
      warn("저장된 임용 면접 진도를 읽을 수 없습니다. 브라우저 저장 설정을 확인하거나 전체 백업을 불러오세요.");
    }
  }
  function snapshot() {
    try { return read(); }
    catch { return undefined; }
  }
  function save(edit) {
    try {
      // Only change the requested day or check in the latest saved copy.
      const latest = read();
      edit(latest[level]);
      localStorage.setItem(key, JSON.stringify(latest));
      progress = latest;
      warn();
      return true;
    } catch {
      warn("진도를 저장하지 못했습니다. 브라우저 저장 공간과 설정을 확인하세요.");
      return false;
    }
  }
  function mark(field, value, checked) {
    const saved = save(entry => {
      const set = new Set(entry[field]);
      if (checked) set.add(value);
      else set.delete(value);
      entry[field] = [...set];
    });
    renderProgress();
    return saved;
  }
  const current = () => courses[level].days[day - 1];
  const checked = (i, j) => progress[level].checks.includes(savedDay(day) + "-" + i + "-" + j);
  const setChecked = (i, j, value) => mark("checks", savedDay(day) + "-" + i + "-" + j, value);
  function label(i) {
    const n = courses[level].prepCount;
    return i < n ? "구상형 " + (i + 1) : "즉답형 " + (i - n + 1);
  }
  function topicTitle() {
    return courses[level].name + " 임용 " + day + "일차 · " + label(question) + " · " + current().title;
  }
  function practiceCopy() {
    return state.topics.find(t => t.title === topicTitle() && t.sourceText === current().questions[question].answer);
  }
  function showQuestion(i) {
    question = i;
    const q = current().questions[i];
    Array.from($("teacherQuestions").children).forEach((btn, index) => {
      btn.setAttribute("aria-pressed", String(index === i));
    });
    $("teacherReview").open = false;
    $("teacherScene").textContent = q.scene;
    $("teacherQuestion").textContent = q.question;
    $("teacherAnswer").textContent = q.answer;
    $("teacherTip").textContent = current().tip;
    $("teacherPolicyArea").textContent = current().policy.area;
    $("teacherPolicy").textContent = current().policy.line;
    $("teacherPractice").textContent = practiceCopy() ? "내 주제에서 문장별 연습" : "내 주제에 담아 문장별 연습";
    $("teacherChecks").replaceChildren(...q.checks.map((text, j) => {
      const row = document.createElement("label");
      const check = document.createElement("input");
      check.type = "checkbox";
      check.checked = checked(i, j);
      check.onchange = () => setChecked(i, j, check.checked);
      row.append(check, text);
      return row;
    }));
  }

  function buildList() {
    const list = $("teacherDays"), select = $("teacherDay");
    list.replaceChildren();
    select.replaceChildren();
    let group;
    courses[level].days.forEach((lesson, i) => {
      const d = i + 1;
      const stage = stages.find(([start]) => d === start);
      if (stage) {
        const heading = document.createElement("h3");
        heading.textContent = stage[1];
        list.append(heading);
        group = document.createElement("optgroup");
        group.label = stage[1];
        select.append(group);
      }
      group.append(new Option(d + "일차 · " + lesson.title, d));
      const btn = document.createElement("button");
      btn.type = "button";
      btn.dataset.day = d;
      const number = document.createElement("span");
      number.textContent = String(d).padStart(2, "0");
      btn.append(number, lesson.title);
      btn.onclick = () => choose(d);
      list.append(btn);
    });
  }
  function renderProgress() {
    const {completed} = progress[level];
    const {days} = courses[level];
    const count = completed.length;
    $("teacherTotal").textContent = count + " / " + days.length + "일 완료";
    $("teacherMeter").value = count;
    $("teacherDone").checked = completed.includes(savedDay(day));
    $("teacherRemaining").disabled = count === days.length;
    $("teacherRemaining").textContent = count === days.length ? "전체 완료" : "남은 학습 찾기";
    for (const btn of $("teacherDays").querySelectorAll("button")) {
      const n = Number(btn.dataset.day);
      const done = completed.includes(savedDay(n));
      btn.toggleAttribute("data-complete", done);
      const name = n + "일차 · " + days[n-1].title + (done ? " · 완료" : "");
      btn.setAttribute("aria-label", name);
      $("teacherDay").options[n-1].textContent = name;
    }
    $("teacherChecks").querySelectorAll("input").forEach((box,j) => box.checked = checked(question,j));
  }
  function revealDay() {
    const list = $("teacherDays");
    const selected = list.querySelector("[aria-current]");
    if (!list.clientHeight || !selected) return;
    const offset = selected.getBoundingClientRect().top - list.getBoundingClientRect().top;
    if (offset < 0 || offset + selected.offsetHeight > list.clientHeight) {
      list.scrollTop += offset - (list.clientHeight - selected.offsetHeight) / 2;
    }
  }
  function choose(d, remember = true) {
    const course = courses[level];
    day = d;
    if (remember) save(entry => entry.day = savedDay(day));
    $("teacherDay").value = String(day);
    for (const btn of $("teacherDays").querySelectorAll("button")) {
      if (Number(btn.dataset.day) === day) btn.setAttribute("aria-current", "true");
      else btn.removeAttribute("aria-current");
    }
    const stage = day >= mockDay ? course.name + " 임용 면접" : stages.filter(([start]) => start <= day).pop()[1];
    $("teacherStage").textContent = day + "일차 · " + stage;
    $("teacherTitle").textContent = current().title;
    $("teacherDoneLabel").textContent = day + "일차 완료";
    $("teacherPrev").disabled = day === 1;
    $("teacherNext").disabled = day === course.days.length;
    $("teacherPreview").hidden = day < mockDay;
    $("teacherItems").hidden = day >= mockDay;
    $("teacherQuestions").replaceChildren(...current().questions.map((q,i) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = label(i);
      btn.onclick = () => showQuestion(i);
      return btn;
    }));
    showQuestion(0);
    renderProgress();
    revealDay();
    if (remember && section.getBoundingClientRect().top < 0) section.scrollIntoView({block:"start"});
  }

  function switchPanel(show) {
    section.hidden = !show;
    elements.sourceSection.hidden = elements.heatmapPanel.hidden = show;
    book.hidden = show;
    $("teacherNotice").hidden = !show;
    const original = lessonById.has(state.selectedTopicId);
    $("studyMode").setAttribute("aria-pressed", String(!show && original));
    $("personalMode").setAttribute("aria-pressed", String(!show && !original));
    for (const id of Object.keys(courses)) {
      $(id + "Mode").setAttribute("aria-pressed", String(show && id === level));
    }
    elements.sourceFeedback.hidden = true;
    if (show) $("teacherBackup").append($("backupTools"), elements.sourceFeedback);
    else {
      tools.append($("backupTools"));
      tools.before(elements.sourceFeedback);
    }
  }
  // The interview desk can stay open for a long time. Before copying an
  // answer, pick up work done in another tab without replacing unsaved edits.
  function syncLibrary() {
    if (!libraryChanged || !elements.storageWarning.hidden) return;
    restoreSourceDraft();
    libraryChanged = false;
    if (!section.hidden) switchPanel(true);
  }
  function open(id) {
    if (state.active || elements.sourceSection.inert || $("oralLab").open) return;
    if (interview.interval !== null) toggleInterviewClock();
    pausePlanClock();
    stopTopicRecordingPlayback();
    stopSpeaking();
    syncLibrary();
    level = id;
    const course = courses[id];
    switchPanel(true);
    $("teacherName").textContent = course.name + " 임용 면접";
    $("teacherNotice").href = "https://www.gwe.go.kr/main/bbs/view.do?bbsSn=" + course.notice + "&key=m2307210582250";
    $("teacherNotice").setAttribute("aria-label", "2027학년도 강원 " + course.name + " 2차 시험 공고 (새 탭)");
    $("teacherFormat").textContent = "구상형 " + course.prepCount + "문항 · 즉답형 " + (course.days[0].questions.length - course.prepCount) + "문항";
    $("teacherDisclaimer").textContent = "2027학년도 강원 공립 교사 임용시험 대비 창작 문항입니다." +
      (id === "secondary" ? " 중등 문항 수는 공고에 명시되지 않아 연습용으로 정했습니다." : "");
    // The date counts down to nothing once the interview is over; the days to start from stay useful to the next candidate.
    const first = "학교폭력·교권·안전(13~15일차)과 실전 모의면접(25~26일차)";
    $("teacherPlan").textContent = localStudyDate() > course.examDay
      ? "2027학년도 심층면접은 " + course.exam + "에 끝났습니다. 다음 시험을 준비한다면 " + first + "부터 해 보세요."
      : "심층면접은 2027년 " + course.exam + "입니다. 시간이 부족하면 " + first + "을 먼저 해 보세요.";
    buildList();
    load();
    choose(shownDay(progress[id].day), false);
    history.replaceState(null, "", "#" + id);
  }
  function leave() {
    syncLibrary();
    switchPanel(false);
    history.replaceState(null, "", location.href.split("#")[0]);
    if (!$("planPanel").hidden) schedulePlanSize();
  }
  function restore() {
    libraryChanged = false;
    if (section.hidden) return;
    load();
    switchPanel(true);
    choose(shownDay(progress[level].day), false);
  }
  $("teacherDay").onchange = e => choose(Number(e.target.value));
  $("teacherPrev").onclick = () => choose(day - 1);
  $("teacherNext").onclick = () => choose(day + 1);
  $("teacherRemaining").onclick = () => choose(courses[level].days.findIndex((_,i) => !progress[level].completed.includes(savedDay(i+1))) + 1);
  $("teacherDone").onchange = e => mark("completed", savedDay(day), e.target.checked);
  $("teacherPreview").onclick = () => {
    $("teacherPreview").hidden = true;
    $("teacherItems").hidden = false;
    $("teacherQuestions").firstElementChild.focus();
  };
  $("teacherStart").onclick = () => {
    const course = courses[level];
    window.openTeacherInterview({
      ...current(), id:"teacher-" + level + "-" + String(savedDay(day)).padStart(2, "0"),
      title:course.name + " 임용 · " + day + "일차 · " + current().title,
      prepCount:course.prepCount, mock:day >= mockDay, isChecked:checked, setChecked
    });
  };
  $("teacherPractice").onclick = () => {
    // Only an explicit request makes an editable personal copy. A learner's
    // revised answer must never be replaced with the original.
    syncLibrary();
    let topic = practiceCopy();
    if (!topic) {
      topic = createTopicRecord({title:topicTitle(), sourceText:current().questions[question].answer});
      state.topics.push(topic);
    }
    leave();
    selectTopic(topic.id, false);
    startSelectedTopicPractice();
    elements.practiceSection.scrollIntoView({block:"start"});
  };
  window.addEventListener("storage", event => {
    if (event.key === TOPIC_LIBRARY_KEY || event.key === null) {
      libraryChanged = true;
      if (!section.hidden) syncLibrary();
    }
    if (section.hidden || (event.key !== key && event.key !== null)) return;
    load();
    renderProgress();
  });
  new ResizeObserver(revealDay).observe($("teacherDays"));
  for (const id of Object.keys(courses)) {
    $(id + "Mode").hidden = false;
    $(id + "Mode").onclick = () => open(id);
    if (location.hash === "#" + id) open(id);
  }
  return {key, offered:true, normalize, snapshot, restore, leave};
})();
