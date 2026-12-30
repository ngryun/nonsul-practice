// Each attempt has a preparation clock and a single deadline for all answers.
(() => {
  "use strict";
  const lab = $("oralLab");
  const audio = $("oralAudio");
  const duration = $("oralDuration");
  const tabs = [$("oralPrompt"), $("oralOutline"), $("oralExample")];
  const prepMs = 300000;
  const pairedMs = 300000;
  const teacherMs = 600000;
  const roundTime = ms => Math.round(ms / 1000) * 1000;
  const temporary = new Map();
  let active = null;
  duration.replaceChildren(...Array.from($("interviewDuration").options, o => o.cloneNode(true)));

  function node(tag, text, style) {
    const el = document.createElement(tag);
    if (text) el.textContent = text;
    if (style) el.className = style;
    return el;
  }
  function notice(text = "") {
    $("oralNotice").hidden = !text;
    $("oralNotice").textContent = text;
  }
  function teacherReference(s, tab) {
    const {questions, prepCount, tip} = s.lesson;
    const review = s.phase === "review";
    const answering = s.phase === "answer" || s.phase === "saving";
    const first = answering ? s.index : 0;
    // Build only what the candidate may read at this stage, including during a retry.
    const end = answering ? first + 1 : review ? questions.length : prepCount;
    const body = $("oralReference");
    body.replaceChildren();
    $("oralPassage").replaceChildren();
    if (s.lesson.mock && (s.phase === "ready" || (s.phase === "request" && s.previous === "ready"))) {
      $("oralNotes").hidden = true;
      $("oralKind").textContent = "실전 모의면접";
      $("oralQuestion").textContent = "구상 시작을 누르면 구상형 문항이 공개됩니다. 구상을 건너뛰면 첫 답변부터 시작합니다.";
      return;
    }
    $("oralNotes").hidden = first >= prepCount || (review && (tab !== tabs[0] || !$("oralMemo").value));
    for (let i = first; i < end; i++) {
      const q = questions[i];
      const planned = i < prepCount;
      const label = (planned ? "구상형 " + (i + 1) : "즉답형 " + (i - prepCount + 1))
        + " · " + (i + 1) + " / " + questions.length;
      if (i === first) {
        if (q.scene) $("oralPassage").append(node("p", q.scene));
        $("oralKind").textContent = label;
        $("oralQuestion").textContent = q.question;
      } else {
        const section = node("section", "", "oral-item");
        if (i === prepCount) section.id = "oralSecondPrompt";
        section.append(node("p", label, "oral-label"));
        if (q.scene) section.append(node("p", q.scene, "oral-scene"));
        section.append(node("h3", q.question));
        body.append(section);
      }
      if (!review || tab === tabs[0]) continue;
      if (tab === $("oralExample")) {
        body.append(node("h4", "예시답안"), node("p", q.answer, "oral-example"));
      }
      body.append(node("h4", "내 답변 점검"));
      q.checks.forEach((text, j) => {
        const check = node("input");
        check.type = "checkbox";
        check.checked = s.lesson.isChecked(i, j);
        check.onchange = () => {
          if (!s.lesson.setChecked(i, j, check.checked)) {
            check.checked = !check.checked;
            notice("점검 항목을 저장하지 못했습니다. 브라우저 저장 공간과 설정을 확인하세요.");
          } else notice();
        };
        const row = node("label", "", "oral-check");
        row.append(check, node("span", text));
        body.append(row);
      });
    }
    if (review && tab !== tabs[0] && tip) body.append(node("h4", "다음 연습에서"), node("p", tip));
  }
  function reference(tab = tabs[0]) {
    const s = active;
    const {lesson} = s;
    const reading = $("oralReading");
    if (s.tab) s.positions.set(s.tab, reading.scrollTop);
    s.tab = tab;
    tabs.forEach(t => t.setAttribute("aria-pressed", String(tab === t)));
    if (s.teacher) {
      teacherReference(s, tab);
      reading.scrollTop = s.positions.get(tab) || 0;
      return;
    }
    const second = s.phase === "answer" && s.split !== null;
    const paired = s.limit === pairedMs;
    $("oralKind").textContent = second ? "개별형 · 2 / 2" : paired ? "구상형 · 1 / 2" : "구상형";
    $("oralQuestion").textContent = second ? lesson.individualQuestion : lesson.question;
    const passage = $("oralPassage");
    passage.replaceChildren();
    if (!second && lesson.caseStudy && !lesson.essayMaterials) passage.append(caseMaterials(lesson));
    if (!second && lesson.passage) {
      passage.append(node("h4", "제시문"), ...lesson.passage.map(line => node("p", line)));
    }
    const body = $("oralReference");
    body.replaceChildren();
    // The materials follow the question, and fold away beside the outline and the example.
    if (!second && interviewSheet(lesson)) {
      const sheet = essayMaterials(lesson), more = node("details");
      more.append(node("summary", lesson.interviewMaterials ? "제시문 다시 보기" : "자료 1·2 다시 보기"), sheet);
      body.append(tab === tabs[0] ? sheet : more);
    }
    $("oralNotes").hidden = tab !== tabs[0] || second;
    if (tab === $("oralOutline")) {
      const points = node("ol");
      points.append(...lesson.outline.map(line => node("li", line)));
      body.append(node("h4", "답변의 핵심"), node("p", lesson.focus), node("h4", "말할 순서"), points);
      if (lesson.caseStudy) body.append(caseReviewNotes(lesson));
      for (const pair of lesson.interviewCases || []) {
        const more = node("details");
        more.append(node("summary", pair.problem), node("p", pair.response));
        body.append(more);
      }
      if (lesson.competencies) {
        const more = node("details");
        more.append(node("summary", "강원 학생의 핵심역량 점검"));
        for (const [name, meaning] of lesson.competencies) more.append(node("p", name + " · " + meaning));
        more.append(node("p", lesson.alternative));
        body.append(more);
      }
    } else if (tab === $("oralExample")) {
      const text = node("p", "", "oral-example");
      showPracticeExample(text, s.topic.sourceText || lesson.answer);
      body.append(node("h4", "구상형 예시답안"), text);
    }
    if ((paired && s.phase === "review") || s.reviewSecond) {
      const label = node("h4", "개별형 · 2 / 2");
      label.id = "oralSecondPrompt";
      body.append(label, node("p", lesson.individualQuestion));
    }
    if (s.phase === "review") {
      body.append(node("h4", "다시 들으며 점검하기"), node("p", paired
        ? "구상형에서는 문제와 해결 방안을 연결했나요? 개별형에서는 내가 한 일과 그 뒤 학생에게 생긴 변화를 구체적으로 말했나요?"
        : "첫 문장에 답이 담겼나요? 지원 방안을 실행했을 때 학교와 학생에게 어떤 변화가 생길지 설명했나요?"));
    }
    reading.scrollTop = s.positions.get(tab) || 0;
  }
  for (const tab of tabs) tab.onclick = () => reference(tab);

  function paintTime(s) {
    const remaining = s.phase === "review" ? s.limit - roundTime(s.limit - s.remaining) : Math.ceil(s.remaining / 1000) * 1000;
    const label = formatElapsed(remaining);
    if ($("oralTime").textContent !== label) $("oralTime").textContent = label;
    $("oralTime").classList.toggle("ending", s.remaining <= 30000);
    $("oralProgress").max = s.phase === "plan" ? s.prep : s.limit;
    $("oralProgress").value = s.remaining;
  }
  function render(s) {
    if (active !== s) return;
    const plan = s.phase === "plan", answer = s.phase === "answer";
    const request = s.phase === "request", saving = s.phase === "saving";
    const paired = s.limit === pairedMs;
    const locked = plan || request || answer || saving || s.phase === "prepared";
    const recording = answer && !!s.recorder;
    const phase = {
      ready:"연습 준비", plan:"구상 중", prepared:"구상 완료", request:"연결 중",
      answer:recording ? "녹음 중" : "답변 중", saving:"저장 중", review:"답변 완료"
    };
    const guides = {
      ready:paired ? "구상 5분 후 두 문항에 합계 5분 동안 답합니다. 바로 녹음을 시작해도 됩니다."
        : "구상형 한 문항에 답합니다. 먼저 구상하거나 바로 녹음을 시작하세요.",
      plan:"핵심어를 메모해 보세요. 구상 시간에는 녹음하지 않습니다.",
      prepared:"준비가 되면 녹음을 시작하세요. 답변 시간은 시작과 함께 흐릅니다.",
      request:"마이크 사용을 허용해 주세요. 연결되면 녹음과 시간이 함께 시작됩니다.",
      answer:paired ? (s.split === null ? "첫 답변을 마치면 개별형으로 이동하세요. 남은 시간을 두 문항이 함께 씁니다."
        : "개별형입니다. 남은 시간 안에 본인의 경험을 담아 답하세요.") : "답변을 마치거나 시간이 다 되면 연습이 끝납니다.",
      saving:"마이크를 끄고 녹음 파일을 준비하고 있습니다.",
      review:(s.remaining ? "답변을 마쳤습니다." : "제한 시간이 끝났습니다.") + " 사용 시간 " +
        formatElapsed(roundTime(s.limit - s.remaining)) + (paired && s.split === null ? " · 개별형 미진행" : "")
    };
    if (s.teacher) {
      const {questions, prepCount} = s.lesson;
      const total = questions.length;
      guides.ready = "구상 10분 · 답변 총 10분. 구상형 " + prepCount + "문항을 먼저 읽고, 즉답형 "
        + (total - prepCount) + "문항은 답변 차례에 확인하세요.";
      guides.plan = "구상형 " + prepCount + "문항의 답변을 준비하세요. 마지막 문항 아래에 메모할 수 있습니다.";
      guides.prepared = "녹음 또는 시간 재기를 시작하면 " + total + "문항에 답할 10분이 시작됩니다.";
      guides.answer = s.index === total - 1 ? "마지막 문항입니다. 남은 시간 안에 답변을 마치세요."
        : "답변을 마치면 다음 문항을 여세요. 문항을 넘겨도 시간은 계속 흐릅니다.";
      if (s.index + 1 < total) guides.review += " · 미진행 " + (total - s.index - 1) + "문항";
    }
    $("oralPhase").textContent = phase[s.phase];
    lab.toggleAttribute("data-recording", recording);
    $("oralGuide").textContent = guides[s.phase];
    duration.disabled = s.teacher || plan || answer || request || saving;
    for (const tab of tabs.slice(1)) tab.disabled = s.teacher ? s.phase !== "review" : locked;
    $("oralPrepare").hidden = request || answer || saving;
    $("oralPrepare").textContent = plan ? "구상 마침" : s.phase === "prepared" ? "다시 구상" : "구상 시작";
    $("oralRecord").hidden = request || answer || saving;
    $("oralRecord").textContent = s.phase === "review" ? "다시 녹음" : "녹음 시작";
    $("oralRecord").disabled = !recordingState.supported;
    $("oralTimer").hidden = plan || answer || request || saving;
    $("oralNext").hidden = !answer || (s.teacher ? s.index + 1 >= s.lesson.questions.length : !paired || s.split !== null);
    if (s.teacher) $("oralNext").textContent = s.index + 1 === s.lesson.prepCount ? "즉답형으로 이동" : "다음 문항";
    $("oralStop").hidden = !answer && !request;
    $("oralStop").textContent = request ? "연결 취소" : recording ? "녹음 마치기" : "답변 종료";
    $("oralHistory").hidden = locked;
    $("oralLive").hidden = !recording || !s.analyser;
    if (locked) audio.pause();
    paintTime(s);
  }
  function setPhase(s, phase) {
    s.phase = phase;
    if (active !== s) return;
    s.positions.clear();
    s.tab = null;
    render(s);
    reference(s.teacher && phase === "review" ? $("oralExample") : tabs[0]);
  }
  function prepare(s) {
    clearInterval(s.interval);
    s.remaining = s.limit;
    setPhase(s, "prepared");
  }
  function tick(s) {
    const remaining = Math.max(0, s.deadline - Date.now());
    s.remaining = remaining;
    if (remaining === 0) {
      if (s.phase === "plan") prepare(s);
      else finish(s);
    } else if (s === active) paintTime(s);
  }
  function start(s, phase) {
    s.remaining = phase === "plan" ? s.prep : s.limit;
    s.deadline = Date.now() + s.remaining;
    s.interval = setInterval(() => tick(s), 150);
    setPhase(s, phase);
  }
  function beginAttempt(s) {
    clearInterval(s.interval);
    notice();
    s.index = 0;
    s.split = null;
    s.reviewSecond = false;
    s.remaining = s.limit;
    audio.pause();
    lab.scrollTop = 0;
  }
  duration.onchange = () => {
    const s = active;
    if (duration.disabled) return;
    s.limit = Number(duration.value) * 1000;
    beginAttempt(s);
    setPhase(s, "ready");
  };
  $("oralPrepare").onclick = () => {
    const s = active;
    if (s.phase === "plan") return prepare(s);
    beginAttempt(s);
    start(s, "plan");
  };
  $("oralNext").onclick = () => {
    const s = active;
    if (s.phase !== "answer" || $("oralNext").hidden) return;
    tick(s);
    if (s.phase !== "answer") return;
    if (s.teacher) s.index++;
    if (!s.teacher || s.index === s.lesson.prepCount) s.split = s.limit - s.remaining;
    setPhase(s, "answer");
    lab.scrollTop = 0;
    $("oralQuestion").focus({preventScroll:true});
  };
  $("oralTimer").onclick = () => {
    if (!["ready", "prepared", "review"].includes(active.phase)) return;
    beginAttempt(active);
    start(active, "answer");
  };

  // Read just this topic's keys. Only the selected recording is loaded into the player.
  async function savedKeys(prefix) {
    const db = await openSentenceRecordingDb();
    return new Promise((resolve, reject) => {
      const store = db.transaction(SENTENCE_RECORDING_STORE, "readonly").objectStore(SENTENCE_RECORDING_STORE);
      const request = store.getAllKeys(IDBKeyRange.bound(prefix, prefix + "\uffff"));
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
  }
  function releasePlayer(s) {
    audio.pause();
    audio.onseeked = null;
    audio.removeAttribute("src");
    audio.load();
    if (s.url) URL.revokeObjectURL(s.url);
    s.record = s.url = null;
  }
  async function selectTake(s) {
    const key = $("oralTakes").value;
    releasePlayer(s);
    $("oralDownload").disabled = $("oralDelete").disabled = true;
    $("oralSegments").hidden = true;
    $("oralDetail").textContent = "";
    if (!key) return;
    try {
      const record = temporary.get(key) || await readSentenceRecording(key);
      if (s !== active || $("oralTakes").value !== key) return;
      if (!record?.blob?.size) throw new Error("Missing recording");
      s.record = record;
      s.url = URL.createObjectURL(record.blob);
      audio.src = s.url;
      $("oralDelete").disabled = $("oralDownload").disabled = false;
      const split = record.oral?.split;
      const total = roundTime(record.durationMs);
      const second = s.teacher ? "즉답형" : "개별형";
      $("oralSegments").hidden = split == null;
      $("oralDetail").textContent = "총 " + formatElapsed(total) +
        (split != null ? " · 구상형 " + formatElapsed(roundTime(split)) + " · " + second + " " + formatElapsed(total - roundTime(split))
          : s.teacher || record.oral?.seconds === 300 ? " · " + second + " 미진행" : " · 구상형");
      $("oralStorage").textContent = temporary.has(key)
        ? "저장 공간이 부족하거나 사용할 수 없습니다. 새로고침 전에 녹음 파일을 저장하세요." : "";
    } catch {
      if (active === s && $("oralTakes").value === key) $("oralStorage").textContent = "이 녹음을 불러오지 못했습니다.";
    }
  }
  async function history(s) {
    const token = ++s.lookup;
    let keys = [];
    try { keys = await savedKeys(s.prefix); }
    catch {
      if (s === active) $("oralStorage").textContent = "브라우저 저장소를 열 수 없습니다. 녹음 후 파일로 저장하세요.";
    }
    if (s !== active || token !== s.lookup) return;
    const all = [...new Set([...keys, ...Array.from(temporary.keys()).filter(k => k.startsWith(s.prefix))])].sort().reverse();
    $("oralCount").textContent = all.length + "개";
    $("oralEmpty").hidden = !!all.length;
    $("oralPlayer").hidden = !all.length;
    $("oralTakes").replaceChildren(...all.map((key, i) => {
      const date = new Date(Number(key.split("|")[2]));
      const label = date.toLocaleString("ko-KR", {month:"numeric", day:"numeric", hour:"2-digit", minute:"2-digit", second:"2-digit"});
      return new Option((all.length - i) + "회 · " + label, key);
    }));
    await selectTake(s);
  }
  $("oralTakes").onchange = () => selectTake(active);
  // Some MediaRecorder WebMs omit duration. Seeking past the longest possible
  // attempt lets Chromium find the end, then restores the start for playback.
  audio.onloadedmetadata = () => {
    if (audio.duration !== Infinity || !audio.paused || audio.currentTime) return;
    audio.onseeked = () => {
      audio.onseeked = null;
      if (audio.paused) audio.currentTime = 0;
    };
    audio.currentTime = (active?.teacher ? teacherMs : pairedMs) / 1000 + 1;
  };
  function playFrom(second) {
    const s = active;
    const ms = second ? s?.record?.oral?.split : 0;
    if (!s?.record || !Number.isFinite(ms)) return;
    s.reviewSecond = second;
    reference(s.tab);
    if (second) $("oralSecondPrompt")?.scrollIntoView({block:"nearest"});
    else $("oralReading").scrollTop = 0;
    audio.onseeked = null;
    audio.currentTime = ms / 1000;
    audio.play().catch(() => {
      if (active === s && s.record && audio.paused) $("oralStorage").textContent = "재생 버튼을 눌러 다시 들어 보세요.";
    });
  }
  $("oralFirst").onclick = () => playFrom(false);
  $("oralSecond").onclick = () => playFrom(true);
  audio.onerror = () => {
    if (active?.record && audio.getAttribute("src")) $("oralStorage").textContent = "이 브라우저에서 재생할 수 없습니다. 파일을 저장해 확인해 주세요.";
  };
  $("oralDownload").onclick = () => {
    const {record, lesson} = active;
    if (!record) return;
    const type = record.blob.type;
    const ext = type.includes("mp4") ? "m4a" : type.includes("ogg") ? "ogg" : "webm";
    downloadBlobFile(lesson.title.replace(/[\\/:*?"<>|]/g, "-") + "-" + record.updatedAt + "." + ext, record.blob);
  };
  $("oralDelete").onclick = async () => {
    const s = active;
    const key = s.record?.storageKey;
    if (!key || !confirm("선택한 면접 녹음을 삭제할까요?")) return;
    try {
      if (!temporary.delete(key)) await removeSentenceRecording(key);
      if (s !== active) return;
      $("oralStorage").textContent = "";
      await history(s);
    } catch {
      if (s === active) $("oralStorage").textContent = "녹음을 삭제하지 못했습니다.";
    }
  };

  function monitor(s, stream) {
    // The analyser only reads the input level. Never route microphone sound to speakers.
    try {
      s.context = new AudioContext();
      const analyser = s.context.createAnalyser();
      analyser.fftSize = 512;
      s.context.createMediaStreamSource(stream).connect(analyser);
      s.analyser = analyser;
      const samples = new Uint8Array(analyser.fftSize);
      function measure() {
        analyser.getByteTimeDomainData(samples);
        let energy = 0;
        for (const sample of samples) energy += (sample - 128) ** 2;
        $("oralVolume").value = Math.min(1, Math.sqrt(energy / samples.length) / 30);
        s.frame = requestAnimationFrame(measure);
      }
      measure();
    } catch { /* Recording can proceed without a volume indicator. */ }
  }
  function releaseMic(s) {
    cancelAnimationFrame(s.frame);
    s.context?.close().catch(() => {});
    s.context = s.analyser = null;
    s.stream?.getTracks().forEach(track => track.stop());
    s.stream = null;
  }
  function finish(s) {
    if (s.phase !== "answer") return;
    clearInterval(s.interval);
    s.remaining = Math.max(0, s.deadline - Date.now());
    const rec = s.recorder;
    if (!rec) return setPhase(s, "review");
    setPhase(s, "saving");
    if (rec.state !== "inactive") rec.stop();
    releaseMic(s);
  }
  async function saveTake(s, recorder, chunks) {
    if (s.phase === "answer") finish(s); // Device was disconnected.
    const type = chunks[0]?.type || recorder.mimeType || "audio/webm";
    const blob = new Blob(chunks, {type});
    const stamp = Date.now();
    const key = s.prefix + stamp + "|" + Math.random().toString(36).slice(2);
    const record = {
      storageKey:key, sentenceText:s.teacher ? s.lesson.title : s.lesson.question, updatedAt:stamp, mimeType:type, blob,
      durationMs:s.limit - s.remaining, oral:{seconds:s.limit / 1000, split:s.split}
    };
    if (blob.size) {
      try { await writeSentenceRecording(record); }
      catch { temporary.set(key, record); }
    }
    s.recorder = null;
    if (s === active) {
      setPhase(s, "review");
      if (!blob.size) notice("저장할 소리가 없습니다. 마이크를 확인하고 다시 녹음해 주세요.");
      else if (s.failed) notice("녹음이 중단되어 그때까지 받은 소리만 저장했습니다.");
    }
    if (blob.size && active?.prefix === s.prefix) await history(active);
  }
  function cancelRequest(s) {
    ++s.request;
    setPhase(s, s.previous);
  }
  $("oralRecord").onclick = async () => {
    const s = active;
    if (!s || !["ready","plan","prepared","review"].includes(s.phase)) return;
    s.previous = ["plan", "prepared"].includes(s.phase) ? "prepared" : "ready";
    beginAttempt(s);
    const request = ++s.request;
    setPhase(s, "request");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({audio:true});
      if (s !== active || !lab.open || request !== s.request) {
        stream.getTracks().forEach(track => track.stop());
        return;
      }
      s.stream = stream;
      const rec = createSentenceRecorder(stream);
      const chunks = [];
      s.failed = false;
      rec.ondataavailable = event => { if (event.data.size) chunks.push(event.data); };
      rec.onerror = () => { s.failed = true; finish(s); };
      rec.onstop = () => saveTake(s, rec, chunks);
      rec.start();
      s.recorder = rec;
      monitor(s, stream);
      start(s, "answer");
    } catch (error) {
      if (s !== active || request !== s.request) return;
      releaseMic(s);
      cancelRequest(s);
      notice(error.name === "NotAllowedError"
        ? "마이크 권한을 허용한 뒤 다시 시도하거나 녹음 없이 시간을 재세요."
        : "마이크를 사용할 수 없습니다. 입력 장치를 확인하거나 녹음 없이 연습하세요.");
    }
  };
  $("oralStop").onclick = () => {
    if (active.phase === "request") cancelRequest(active);
    else finish(active);
  };

  function openLab(lesson, topic) {
    if (lab.open) return;
    const teacher = !topic;
    if (interview.interval !== null) toggleInterviewClock();
    stopTopicRecordingPlayback();
    stopSentencePlayback();
    stopSpeaking();
    duration.value = $("interviewDuration").value;
    duration.hidden = teacher;
    lab.toggleAttribute("data-teacher", teacher);
    // Keep the question number visible above a long scenario on small screens.
    if (teacher) $("oralPassage").before($("oralKind"));
    else $("oralPassage").after($("oralKind"));
    $("oralOutline").textContent = teacher ? "자기 점검" : "전체 흐름";
    $("oralNext").textContent = teacher ? "다음 문항" : "개별형으로 이동";
    $("oralSecond").textContent = teacher ? "즉답형부터 듣기" : "개별형부터 듣기";
    const limit = teacher ? teacherMs : Number(duration.value) * 1000;
    active = {
      topic, lesson, prefix:"oral|" + lesson.id + "|", phase:"ready", positions:new Map(),
      teacher, prep:teacher ? teacherMs : prepMs, index:0,
      limit, remaining:limit, split:null, lookup:0, request:0
    };
    $("oralTitle").textContent = teacher ? lesson.title : lessonById.get(lesson.baseId).title;
    $("oralMemo").value = "";
    $("oralStorage").textContent = "";
    $("oralCount").textContent = "";
    $("oralPlayer").hidden = true;
    $("oralEmpty").hidden = false;
    notice(recordingState.supported ? "" : "마이크 녹음이 지원되지 않습니다. 녹음 없이 시간을 잴 수 있습니다.");
    setPhase(active, "ready");
    lab.showModal();
    lab.scrollTop = 0;
    history(active);
  }
  window.openTeacherInterview = lesson => openLab(lesson, null);
  $("openOral").onclick = () => {
    const topic = getSelectedTopic();
    const lesson = lessonById.get(topic?.id);
    if (lesson?.format === "interview") openLab(lesson, topic);
  };
  function leave() {
    if (!active) return;
    const s = active;
    active = null;
    ++s.request;
    clearInterval(s.interval);
    if (s.phase === "answer") finish(s);
    releaseMic(s);
    releasePlayer(s);
    $("oralMemo").value = "";
    lab.removeAttribute("data-teacher");
    duration.hidden = false;
  }
  $("oralClose").onclick = () => lab.close();
  lab.addEventListener("close", leave);
  window.addEventListener("pagehide", () => { leave(); lab.close(); });
  document.addEventListener("visibilitychange", () => {
    if (active && ["plan","answer"].includes(active.phase)) tick(active);
  });
})();
