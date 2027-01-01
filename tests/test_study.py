import json
import re
from datetime import datetime, timedelta
from pathlib import Path

from playwright.sync_api import expect

from browser_case import BrowserCase


class StudyTests(BrowserCase):
    def pause_clock(self):
        # While Playwright's clock follows real time, its sync loop can undo a
        # fast_forward that lands mid-tick. Paused, time moves only when a test advances it.
        self.page.clock.install()
        self.page.clock.pause_at(datetime.now() + timedelta(seconds=1))

    def test_empty_starter_opens_study_and_keeps_personal_topic(self):
        page = self.page
        data = {"topics": [{"id": "blank", "title": "주제 1", "sourceText": ""}], "selectedTopicId": "blank"}
        page.evaluate("data => localStorage.setItem(TOPIC_LIBRARY_KEY, data)", json.dumps(data))
        page.reload()
        expect(page.locator("#studyPanel")).to_be_visible()
        page.click("#personalMode")
        expect(page.locator("#studyRail")).to_be_hidden()
        expect(page.locator("#courseToday")).to_be_hidden()
        expect(page.locator("#topicSelect")).to_have_value("blank")
        expect(page.locator("#sourceText")).to_have_value("")

    def test_topic_buttons_keep_policy_and_answer_type(self):
        page = self.page
        page.select_option("#studyPolicy", "1")
        page.click('[data-format="essay"]')
        topics = page.locator("#studyTopic").evaluate("s => Array.from(s.options, o => o.value)")
        expect(page.locator("#topicPrev")).to_be_disabled()
        page.click("#topicNext")
        expect(page.locator("#studyTopic")).to_have_value(topics[1])
        expect(page.locator("#studyPolicy")).to_have_value("1")
        expect(page.locator('[data-format="essay"]')).to_have_attribute("aria-pressed", "true")
        page.click("#topicPrev")
        expect(page.locator("#studyTopic")).to_have_value(topics[0])
        self.pick_topic(topics[-1])
        expect(page.locator("#topicNext")).to_be_disabled()

    def test_study_header_and_controls_fit_long_topics(self):
        page = self.page
        # The site is a personal study aid, so its header names itself in text and never shows the office's emblem.
        expect(page.locator(".brand h1")).to_have_text("강원교육을 생각하다")
        expect(page.locator(".brand p")).to_have_text("강원교육 정책을 이해하기 위해 만들었습니다")
        self.assertEqual(page.locator(".site-header img").count(), 0)
        expect(page.locator(".book-link")).to_have_attribute("href", "study-2027.pdf")
        page.evaluate("""() => {
            const longest = lessons.reduce((a,b) => a.title.length > b.title.length ? a : b);
            const start = new Date(Date.parse(localStudyDate()) - lessons.indexOf(longest) * dayMillis);
            saveStudySchedule({start: start.toISOString().slice(0,10), completed: []});
        }""")
        page.click("#courseToday")
        page.click("#wrClose")
        for width in (320, 390, 768, 851, 1024, 1400):
            with self.subTest(width=width):
                page.set_viewport_size({"width": width, "height": 840})
                self.assertEqual(page.evaluate("""() => {
                    const controls = document.querySelectorAll('.brand h1, .brand p, .book-link, #studyModes button, ' +
                        '#courseToday, #courseTopic, #openSchedule, #studyFormats button, #openWriter, #startButton, ' +
                        (innerWidth > 850 ? '#topicList, #topicList [aria-current]' : '#studyTopic'));
                    return [...controls].filter(el => {
                        const r = el.getBoundingClientRect();
                        return !r.width || r.left < 0 || r.right > innerWidth + 1;
                    }).map(el => el.id || el.tagName);
                }"""), [])

    def test_shared_link_shows_the_sites_name_picture_and_icon(self):
        page = self.page
        root = Path(__file__).resolve().parents[1]
        home = "https://ngryun.github.io/nonsul-practice/"
        meta = page.evaluate("""() => Object.fromEntries([...document.head.querySelectorAll('meta[name], meta[property]')]
            .map(m => [m.getAttribute('name') || m.getAttribute('property'), m.content]))""")
        self.assertEqual(meta["og:title"], page.title())
        self.assertEqual(meta["og:description"], meta["description"])
        self.assertIn("교육전문직", meta["description"])
        # The public address does not offer the teacher-interview courses for now, so its words do not promise them.
        self.assertNotIn("임용", meta["description"])
        self.assertEqual(meta["og:url"], home)
        self.assertEqual(page.locator('link[rel="canonical"]').get_attribute("href"), home)
        # A messenger fetches the picture by its whole address. The file is drawn by tools/build_share.py.
        self.assertTrue(meta["og:image"].startswith(home + "assets/"))
        picture = root / meta["og:image"][len(home):]
        self.assertEqual(page.evaluate("""src => new Promise((done, fail) => {
            const image = new Image();
            image.onload = () => done([image.naturalWidth, image.naturalHeight]);
            image.onerror = () => fail(Error(src));
            image.src = src;
        })""", picture.as_uri()), [1200, 630])
        self.assertEqual([meta["og:image:width"], meta["og:image:height"]], ["1200", "630"])
        self.assertLess(picture.stat().st_size, 300_000)
        icons = page.locator('link[rel="icon"], link[rel="apple-touch-icon"]')
        self.assertEqual(icons.count(), 3)
        for icon in icons.all():
            self.assertTrue((root / icon.get_attribute("href")).is_file())

    def test_book_links_say_how_large_the_file_is(self):
        page = self.page
        megabytes = round((Path(__file__).resolve().parents[1] / "study-2027.pdf").stat().st_size / 1e6)
        expect(page.locator(".book-link small")).to_have_text(f"{megabytes}MB")
        expect(page.locator(".book-link")).to_have_attribute(
            "aria-label", f"35일 학습 계획표와 통합 PDF 열기 ({megabytes}MB, 새 탭)")
        page.click("#openSchedule")
        expect(page.locator("#scheduleHelp")).to_contain_text(f"통합 PDF({megabytes}MB)")

    def test_phone_text_is_at_least_12px_and_controls_24px(self):
        page = self.page
        page.set_viewport_size({"width": 390, "height": 844})
        # A checkbox is pressed through its label, and a link inside a sentence is as tall as its line.
        # Text set to no size at all is a long label that a narrow screen replaces with a shorter one.
        small = """() => {
            const shown = el => el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden';
            const name = el => el.id || el.className || el.tagName;
            const text = new Set(), walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
            for (let node; (node = walker.nextNode());) {
                const el = node.parentElement, size = parseFloat(getComputedStyle(el).fontSize);
                if (node.nodeValue.trim() && shown(el) && !el.closest('svg') && size && size < 12) text.add(name(el));
            }
            const controls = [...document.querySelectorAll('button, a[href], select, summary')].filter(el => {
                const box = el.getBoundingClientRect();
                return shown(el) && getComputedStyle(el).display !== 'inline' && (box.width < 24 || box.height < 24);
            }).map(name);
            return [[...text], controls];
        }"""
        self.assertEqual(page.evaluate(small), [[], []])
        page.click('#studyFormats [data-format="plan"]')
        self.assertEqual(page.evaluate(small), [[], []])
        page.click("#openWriter")
        self.assertEqual(page.evaluate(small), [[], []])
        page.click("#wrClose")
        page.click("#openSchedule")
        self.assertEqual(page.evaluate(small), [[], []])
        page.click("#closeSchedule")
        page.click("#elementaryMode")
        self.assertEqual(page.evaluate(small), [[], []])
        page.click("#studyMode")
        page.click("#startButton")
        self.assertEqual(page.evaluate(small), [[], []])
        self.assertEqual(page.evaluate("""() => ['sentenceEditButton', 'practiceTopicSelect'].map(id =>
            Math.round(document.getElementById(id).getBoundingClientRect().height))"""), [32, 32])

    def test_petals_stay_in_the_banner_and_stop_with_reduced_motion(self):
        page = self.page
        petals = page.locator("#courseToday .petals")
        moving = "() => document.getAnimations().filter(a => /^petal/.test(a.animationName)).length"
        expect(petals).to_be_hidden()
        self.assertEqual(page.evaluate(moving), 0)
        page.emulate_media(reduced_motion="no-preference")
        for width, count in ((1280, 9), (390, 6)):
            page.set_viewport_size({"width": width, "height": 800})
            expect(petals.locator("i:visible")).to_have_count(count)
            self.assertEqual(page.evaluate(moving), 2 * count)
            self.assertEqual(page.evaluate("""() => {
                const banner = $("courseToday").getBoundingClientRect();
                const box = document.querySelector(".petals").getBoundingClientRect();
                const title = $("courseTopic").getBoundingClientRect();
                const above = document.elementFromPoint(box.right - 30, box.top + box.height / 2);
                return [box.top === banner.top && box.bottom === banner.bottom && box.right === banner.right,
                    getComputedStyle(document.querySelector(".petals")).overflow, above.closest("button")?.id, above.closest(".petals"),
                    document.documentElement.scrollWidth <= innerWidth, title.width > 0];
            }"""), [True, "hidden", "courseToday", None, True, True])

    def test_topic_list_shows_whole_names_progress_and_the_open_topic(self):
        page = self.page
        rows = page.locator("#topicList button")
        current = page.locator('#topicList [aria-current="true"]')
        expect(page.locator("#studyTopic")).to_be_hidden()
        self.assertEqual(rows.evaluate_all("rows => rows.map(r => r.dataset.topic)"),
                         page.locator("#studyTopic").evaluate("s => Array.from(s.options, o => o.value)"))
        self.assertEqual(rows.locator(".topic-name").evaluate_all(
            "names => names.filter(n => n.scrollWidth > n.clientWidth).map(n => n.textContent)"), [])
        expect(current.locator("small")).to_have_text("오늘")
        expect(page.locator("#topicList .topic-marks:visible")).to_have_count(0)

        # The open topic stays in view inside the list, and the list never stretches the page.
        inside = """() => {
            const list = $("topicList").getBoundingClientRect();
            const row = document.querySelector("#topicList [aria-current]").getBoundingClientRect();
            return row.top >= list.top && row.bottom <= list.bottom + 1 &&
                $("studyRail").getBoundingClientRect().height <= document.querySelector(".workbook").getBoundingClientRect().height + 1;
        }"""
        self.pick_topic("gw27-small")
        expect(current).to_have_attribute("data-topic", "gw27-small")
        self.assertTrue(page.evaluate(inside))
        page.evaluate("openStudyTopic('gw27-literacy')")
        self.assertTrue(page.evaluate(inside))

        page.click('[data-format="essay"]')
        page.check("#lessonDone")
        expect(current.get_by_role("img", name="논술 완료")).to_be_visible()
        expect(current.locator("[data-done]")).to_have_count(1)

        # One Tab stop for the list, then arrow keys and Enter.
        expect(page.locator('#topicList [tabindex="0"]')).to_have_count(1)
        current.focus()
        page.keyboard.press("ArrowDown")
        expect(page.locator('[data-topic="gw27-books"]')).to_be_focused()
        page.keyboard.press("Enter")
        expect(current).to_have_attribute("data-topic", "gw27-books")

        page.select_option("#studyPolicy", "3")
        expect(page.locator("#topicList h3")).to_have_text(["모두를 품는 포용교육"])
        expect(current).to_have_attribute("data-topic", "gw27-care")

        page.set_viewport_size({"width": 390, "height": 800})
        expect(page.locator("#topicList")).to_be_hidden()
        expect(page.locator("#studyTopic")).to_have_value("gw27-care")
        self.pick_topic("gw27-relations")
        page.set_viewport_size({"width": 1280, "height": 720})
        expect(current).to_be_in_viewport()
        self.assertTrue(page.evaluate(inside))

    def test_lesson_catalogue_matches_plan_and_is_loaded_on_demand(self):
        page = self.page
        expect(page.locator("#studyMode")).to_have_attribute("aria-pressed", "true")
        expect(page.locator("#studyTopic option")).to_have_count(38)
        expect(page.locator("#studySource")).to_have_text("강원교육 주요업무계획")
        expect(page.locator("#studyFocus")).to_contain_text("모두가 빛나는 강원교육")
        self.assertEqual(page.evaluate("state.topics.length"), 1)
        self.assertTrue(page.evaluate("""() => {
            const tasks = new Set(lessons.map(l => l.task).filter(Boolean));
            return tasks.size === 26 &&
                [4, 6, 5, 4, 7].every((n, i) => Array.from({length: n}, (_, j) => (i + 1) + "-" + (j + 1)).every(t => tasks.has(t))) &&
                lessons.length === 35 && dataCases.length === 2 && lessonById.size === studyTopics.length * 4 + 1 &&
                lessons.every(l => l.question && l.focus && !("pages" in l) && l.outline.length >= 3 &&
                    l.interviewOutline.length === 3 && l.interviewOutline.every(point => point.trim()) &&
                    splitSourceTextIntoSentences(l.answer).length >= 5 &&
                    l.individualQuestion && l.individualQuestion !== l.interviewQuestion) &&
                new Set(lessons.map(l => l.individualQuestion)).size === 35;
        }"""))
        for policy in range(1, 6):
            page.select_option("#studyPolicy", str(policy))
            self.assertTrue(page.evaluate("""policy => Array.from($("studyTopic").options)
                .every(o => lessonById.get(o.value).task.startsWith(policy + "-"))""", str(policy)))
        page.select_option("#studyPolicy", "")
        self.pick_topic("gw27-ib")
        expect(page.locator("#studyFocus")).to_contain_text("10교")
        expect(page.locator("#studyFocus")).to_contain_text("5교")
        expect(page.locator("#studySource")).not_to_contain_text("쪽")
        page.click("#showOutline")
        expect(page.locator("#studyOutline")).to_contain_text("관심·후보·인증학교")
        self.pick_topic("gw27-teacher")
        expect(page.locator("#studyOutline")).to_contain_text("학교민원대응지원팀")
        expect(page.locator("#studyOutline")).not_to_contain_text("관심학교")

    def test_a_policy_summary_is_labelled_as_one_and_practised_line_by_line(self):
        page = self.page
        self.pick_topic("gw27-safety")
        expect(page.locator("#sourceLabel")).to_have_text("정책 요약")
        expect(page.locator("#summaryNote")).to_be_visible()
        # The whole summary shows without scrolling inside its box.
        self.assertTrue(page.eval_on_selector("#sourceText", "el => el.scrollHeight <= el.clientHeight + 1"))
        expect(page.locator("#answerNote")).to_be_hidden()
        # Every line names its subject before a colon and is one unit of practice.
        self.assertEqual(page.evaluate("""() => STUDY_LESSONS.filter(({answer}) => {
            const lines = answer.split("\\n").filter(Boolean);
            return lines.some(line => !/^[가-힣 ]{2,7}: .+다\\.$/.test(line)) ||
                JSON.stringify(splitSourceTextIntoSentences(answer)) !== JSON.stringify(lines);
        }).map(lesson => lesson.id)"""), [])
        page.click('[data-format="essay"]')
        expect(page.locator("#sourceLabel")).to_have_text("논술 예시답안")
        expect(page.locator("#answerNote")).to_be_visible()
        page.click('[data-format="core"]')
        self.pick_topic("gw27-concept")
        expect(page.locator("#sourceLabel")).to_have_text("예시답안")
        expect(page.locator("#summaryNote")).to_be_hidden()

    def test_policy_terms_are_explained_and_can_be_covered_for_recall(self):
        page = self.page
        self.assertEqual(page.evaluate("""() => STUDY_LESSONS.filter(({terms}) =>
            terms.length < 4 || new Set(terms.map(([term]) => term)).size !== terms.length ||
            terms.some(([term, meaning]) => !term || !meaning.endsWith("다."))).map(lesson => lesson.id)"""), [])
        self.pick_topic("gw27-basic")
        term = page.locator("#policyTermList details", has_text="강원기초학력지원센터")
        meaning = term.locator("p")
        expect(meaning).to_be_visible()
        page.click("#coverTerms")
        expect(page.locator("#policyTermList details[open]")).to_have_count(0)
        expect(meaning).to_be_hidden()
        term.locator("summary").click()
        expect(meaning).to_contain_text("기초학력 시행계획")
        expect(page.locator("#policyTermList details[open]")).to_have_count(1)
        page.click("#coverTerms")
        expect(page.locator("#policyTermList details:not([open])")).to_have_count(0)
        # Terms belong to the summary, not to the other answers or the case studies.
        page.click('[data-format="essay"]')
        expect(page.locator("#policyTerms")).to_be_hidden()
        page.click('[data-format="core"]')
        self.pick_topic("gw27-concept")
        expect(page.locator("#policyTerms")).to_be_hidden()

    def test_competency_interview_is_a_topic_of_gangwon_direction(self):
        page = self.page
        extra = "gw27-small:interview-extra"
        group = page.locator('#studyTopic optgroup[label="강원교육의 방향"] option')
        expect(group).to_have_text(["5대 정책과 학교 지원", "작은학교와 강원 학생의 핵심역량"])
        tabs = page.locator("#studyFormats button:visible")
        # Paging through the core answers stops here and then goes back to the core answers.
        page.click("#topicNext")
        expect(page.locator("#studyTopic")).to_have_value(extra)
        expect(tabs).to_have_text(["면접"])
        page.click("#topicNext")
        expect(tabs).to_have_count(4)
        self.assertEqual(page.evaluate("state.selectedTopicId"), "gw27-literacy")
        # There is no essay or plan to write for it, so paging through those passes over it.
        for tab in ("essay", "plan"):
            page.click(f'[data-format="{tab}"]')
            page.click("#topicPrev")
            self.assertEqual(page.evaluate("state.selectedTopicId"), "gw27-overview:" + tab)
            page.click("#topicNext")
            self.assertEqual(page.evaluate("state.selectedTopicId"), "gw27-literacy:" + tab)
        page.click('[data-format="essay"]')
        self.pick_topic(extra)
        page.select_option("#studyPolicy", "2")
        self.assertEqual(page.evaluate("state.selectedTopicId"), "gw27-region:essay")
        page.select_option("#studyPolicy", "")
        self.pick_topic("gw27-small")
        page.click('[data-format="interview"]')
        expect(page.locator("#interviewPassage")).to_be_hidden()
        self.pick_topic(extra)
        page.reload()
        expect(page.locator("#studyTopic")).to_have_value(extra)
        self.pick_topic("gw27-books")
        self.assertEqual(page.evaluate("state.selectedTopicId"), "gw27-books:interview")

    def test_competency_interview_preserves_other_answers_and_daily_checks(self):
        page = self.page
        page.set_viewport_size({"width": 390, "height": 840})
        self.pick_topic("gw27-overview")
        page.click('[data-format="interview"]')
        primary = page.input_value("#sourceText")
        self.pick_topic("gw27-small:interview-extra")
        expect(page.locator("#interviewPassage")).to_contain_text("편도 50분")
        expect(page.locator("#studyQuestion")).to_contain_text("세 가지")
        expect(page.locator("#extraInterviewPdf")).to_have_attribute("href", "study-2027.pdf#page=283")
        expect(page.locator("#lessonMark")).to_be_hidden()
        expect(page.locator("#sourceText")).to_be_hidden()
        expect(page.locator("#competencyReview")).to_be_hidden()
        page.click("#interviewReveal")
        page.click("#competencyReview > summary")
        names = ["자기 주도 역량", "지식정보활용 역량", "창의적 사고 역량",
                 "감성과 공감 역량", "소통과 협력 역량", "공동체 역량"]
        expect(page.locator("#competencyList strong")).to_have_text(names)
        answer = page.input_value("#sourceText")
        self.assertTrue(550 <= len(answer) <= 650)
        self.assertTrue(all(name in answer for name in names))
        expect(page.locator("#studySource")).to_contain_text("유치원 교육과정")
        expect(page.locator("#interviewReview")).to_be_hidden()
        page.click("#interviewPlan")
        expect(page.locator("#interviewPassage")).to_be_visible()
        expect(page.locator("#competencyReview")).to_be_hidden()
        page.click("#interviewPlan")
        page.click("#interviewToggle")
        page.click("#interviewNext")
        expect(page.locator("#individualQuestion")).to_contain_text("한 학생의 제안")
        page.click("#interviewReset")
        page.click("#interviewReveal")
        page.fill("#sourceText", "내가 고른 세 가지 역량입니다.")
        self.pick_topic("gw27-overview")
        expect(page.locator("#sourceText")).to_have_value(primary)
        expect(page.locator("#lessonDone")).not_to_be_checked()
        self.pick_topic("gw27-small:interview-extra")
        page.reload()
        page.click("#interviewReveal")
        expect(page.locator("#sourceText")).to_have_value("내가 고른 세 가지 역량입니다.")
        page.click("#startButton")
        expect(page.locator("#practiceTopicSelect")).to_have_value("gw27-small:interview-extra")
        expect(page.locator("#practiceMark")).to_be_hidden()
        page.click("#topicManageButton")
        self.pick_topic("gw27-overview")
        expect(page.locator("#interviewPassage")).to_be_hidden()
        expect(page.locator("#studySource")).to_have_text("강원교육 주요업무계획")
        expect(page.locator("#courseTotal")).to_have_text("0 / 35일 완료 · 0 / 105개")

    def test_every_topic_has_a_full_essay_and_a_spoken_answer(self):
        page = self.page
        entries = page.evaluate("""() => lessons.map(lesson => {
            const essay = lessonById.get(lesson.id + ':essay');
            const oral = lessonById.get(lesson.id + ':interview');
            return [lesson.id, essay.question, oral.question,
                    essay.answer, oral.answer, essay.essayCases, oral.interviewCases,
                    essay.essayMaterials, essay.essayConditions, essay.essayOutline, oral.interviewOutline,
                    oral.interviewMaterials || null];
        })""")
        self.assertEqual(len(entries), 35)
        for column in range(5):
            self.assertEqual(len({entry[column] for entry in entries}), 35)
        for (topic, prompt, question, essay, oral, cases, spoken_cases,
             materials, conditions, outline, spoken_outline, scene) in entries:
            with self.subTest(topic=topic):
                self.assertTrue(prompt.endswith("논하시오."))
                self.assertEqual(len(materials), 2)
                for material in materials:
                    self.assertTrue(material["caption"])
                    self.assertTrue(any(material.get(key) for key in ("rows", "text", "notes", "voices")))
                    for row in material.get("rows", []):
                        self.assertEqual(len(row), len(material["headers"]))
                self.assertEqual(len(conditions), 3)
                self.assertTrue(any("예상되는 어려움 두 가지와 대안" in c for c in conditions))
                self.assertIn("1,700자", conditions[2])
                self.assert_essay_frame(essay, outline)
                self.assertEqual(len(cases), 2)
                for case in cases:
                    self.assertIn(case["problem"] + " " + case["response"], essay)
                # A day with a scene of its own asks about it. The others ask about the essay's two materials.
                if scene:
                    self.assertEqual(len(scene), 1)
                    self.assertTrue(scene[0]["caption"])
                    self.assertTrue(200 <= len("".join(scene[0]["text"])) <= 330)
                self.assertIn("제시문에서" if scene else "자료 1과 자료 2", question)
                self.assertTrue(question.endswith("말씀해 주십시오."))
                # The question decides the frame of the answer: two expected problems, a stance and two measures,
                # or a reading of the materials and three measures.
                frame = next((f for f in ("문제점 두 가지", "입장") if f in question), "")
                self.assertEqual(len(spoken_cases), 2 if frame else 3)
                self.assertEqual([line.split(":")[0] for line in spoken_outline], {
                    "문제점 두 가지": ["핵심", "문제 1", "문제 2"], "입장": ["입장", "근거", "지원"],
                }.get(frame, ["핵심", "분석" if "분석한 뒤" in question else "진단", "지원"]))
                self.assertRegex(oral, r"\d")
                for case in spoken_cases:
                    self.assertIn(case["problem"] + "\n" + case["response"], oral.split("\n\n"))
                self.assertTrue(1650 <= len(essay) <= 1750)
                self.assertTrue(550 <= len(oral) <= 650)
                self.assertNotIn("@", essay + oral)
        self.assertEqual(page.evaluate("state.topics.length"), 1)
        for column in (5, 6):
            total = sum(len(entry[column]) for entry in entries)
            self.assertEqual(len({c["problem"] for entry in entries for c in entry[column]}), total)
            self.assertEqual(len({c["response"] for entry in entries for c in entry[column]}), total)

    def test_the_interview_shows_the_materials_without_essay_conditions(self):
        page = self.page
        sheet, review = page.locator("#caseSources"), page.locator("#interviewReview")
        self.pick_topic("gw27-safety")
        page.click('[data-format="interview"]')
        expect(sheet).to_be_visible()
        expect(sheet).to_have_attribute("aria-label", "면접 자료")
        expect(sheet).to_contain_text("예고한 3교시에 모두 교실에서")
        expect(sheet).not_to_contain_text("조건")
        expect(review.locator(":scope > summary")).to_have_text("지원 방안 말하기")
        expect(review.locator("li")).to_have_count(3)
        review.locator(":scope > summary").click()
        expect(review.locator("li").last).to_contain_text("방안 3")
        expect(review.locator("li").last).not_to_contain_text("셋째,")
        # The materials stay on the page while the answer is covered.
        page.click("#interviewPlan")
        expect(sheet).to_be_visible()
        expect(review).to_be_hidden()
        page.click("#interviewReset")
        for width in (320, 1280):
            page.set_viewport_size({"width": width, "height": 780})
            self.assertTrue(sheet.evaluate("el => el.scrollWidth <= el.clientWidth"))
        # A question about expected problems practises the two problems.
        self.pick_topic("gw27-relations")
        expect(sheet).to_be_visible()
        expect(review.locator(":scope > summary")).to_have_text("예상 문제점과 극복 방안 말하기")
        expect(review.locator("li")).to_have_count(2)

    def test_a_day_can_give_each_practice_its_own_materials(self):
        page = self.page
        sheet = page.locator("#caseSources")
        self.pick_topic("gw27-literacy")
        # The essay starts from published figures and the policy, and says where the figures come from.
        page.click('[data-format="essay"]')
        expect(sheet).to_contain_text("17.8%")
        expect(sheet).to_contain_text("헤아림 교실")
        expect(sheet.locator("small")).to_contain_text("자료 1 출처: 교육부")
        expect(sheet).not_to_contain_text("16교")
        # The plan starts from one district, with its own conditions.
        page.click('[data-format="plan"]')
        expect(sheet).to_have_attribute("aria-label", "기획 자료와 조건")
        expect(sheet).to_contain_text("작은학교 10교")
        expect(sheet).not_to_contain_text("17.8%")
        expect(sheet.locator("small")).to_contain_text("가상 수치")
        expect(sheet.locator(".case-conditions li")).to_have_count(5)
        # The interview starts from one short scene.
        page.click('[data-format="interview"]')
        expect(sheet).to_have_attribute("aria-label", "면접 자료")
        expect(sheet.locator("strong")).to_have_count(1)
        expect(sheet.locator("strong")).to_contain_text("제시문")
        expect(sheet).to_contain_text("김 교사")
        expect(sheet).not_to_contain_text("16교")
        for width in (320, 1280):
            page.set_viewport_size({"width": width, "height": 780})
            for tab in ("essay", "plan", "interview"):
                page.click(f'[data-format="{tab}"]')
                self.assertTrue(sheet.evaluate("el => el.scrollWidth <= el.clientWidth"))
        # Both practice windows show the materials of their own task.
        page.click("#openOral")
        expect(page.locator("#oralReference .essay-materials")).to_contain_text("김 교사")
        page.click("#oralOutline")
        expect(page.locator("#oralReference summary").first).to_have_text("제시문 다시 보기")

    def test_spoken_cases_are_hidden_during_planning_and_timed_answers(self):
        page = self.page
        page.set_viewport_size({"width": 320, "height": 780})
        review = page.locator("#interviewReview")
        expect(review).to_be_hidden()
        self.pick_topic("gw27-ai")
        page.click('[data-format="interview"]')
        expect(page.locator("#sourceText")).to_have_value(re.compile("강원아이로"))
        items = review.locator("li")
        expect(items).to_have_count(2)
        expect(items.first).not_to_contain_text("첫째,")
        expect(items.last).not_to_contain_text("둘째,")
        for button in ("#interviewPlan", "#interviewToggle"):
            review.locator(":scope > summary").click()
            expect(items.first.locator("p")).to_be_hidden()
            items.first.locator("summary").click()
            expect(items.first.locator("p")).to_contain_text("혼자 생각할 단계")
            expect(items.last.locator("p")).to_be_hidden()
            self.assertTrue(review.evaluate("el => el.scrollWidth <= el.clientWidth"))
            page.click(button)
            expect(review).to_be_hidden()
            page.click("#interviewReset")
            expect(review).to_be_visible()
            expect(items.first).to_be_hidden()
        self.pick_topic("gw27-coaching")
        review.locator(":scope > summary").click()
        expect(items.first).to_contain_text("만나는 때를 힘든 시기에")
        expect(items.first.locator("p")).to_be_hidden()
        page.click('[data-format="essay"]')
        expect(review).to_be_hidden()

    def test_charts_draw_the_figures_written_beside_them(self):
        page = self.page
        charts = page.evaluate("""() => [...lessons.flatMap(l => [...l.essayMaterials, ...(l.planMaterials || [])].map(m => [l.id, m])),
            ...dataCases.flatMap(c => (c.essayMaterials || [c.caseStudy]).map(m => [c.id, m]))].filter(([, m]) => m.chart).map(([id, m]) => {
            const chart = materialChart(m);
            return [id, m, [...chart.querySelectorAll('[role=rowheader], [role=cell]')]
                .map(part => part.getAttribute('aria-label') || part.textContent)];
        })""")
        self.assertEqual(len(charts), 50)
        for topic, material, texts in charts:
            with self.subTest(topic=topic):
                rows, chart = material["rows"], material["chart"]
                self.assertEqual(texts, [text for row in rows for text in row])
                if isinstance(chart, str):
                    self.assertIn(chart, ("stack", "months"))
                    continue
                self.assertEqual(len(chart), len(rows))
                for row, bars in zip(rows, chart):
                    if bars is None:
                        continue
                    bars = bars if isinstance(bars[0], list) else [bars]
                    for text, (amount, asked, *whole) in zip(row[-len(bars):], bars):
                        self.assertTrue(0 < amount <= asked <= (whole or [asked])[0])
                        numbers = [float(number) for number in re.findall(r"\d+(?:\.\d+)?", text)]
                        self.assertIn(amount, numbers)
                        for share in re.findall(r"(\d+(?:\.\d+)?)%", text):
                            digits = len(share.partition(".")[2])
                            self.assertAlmostEqual(float(share), 100 * amount / asked, delta=.5 * 10 ** -digits + 1e-9)
                        if " 중 " in text:
                            self.assertIn(asked, numbers)
        # Wide, on a phone and in the narrow panel of the writing desk, no chart runs over its sheet.
        for width in (1280, 390):
            page.set_viewport_size({"width": width, "height": 900})
            for topic, practice in (("gw27-benefits", "essay"), ("gw27-evaluation", "essay"),
                                    ("gw27-coaching", "plan"), ("gw27-democracy", "plan"), ("gw27-ai", "plan")):
                self.pick_topic(topic)
                page.click(f'[data-format="{practice}"]')
                expect(page.locator("#caseSources .case-chart")).to_be_visible()
                self.assertTrue(page.evaluate("""() => [...document.querySelectorAll('#caseSources .case-chart *')]
                    .every(part => part.scrollWidth <= part.clientWidth + 1 || !part.clientWidth)"""))
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))

    def test_essay_reveals_each_response_separately_and_resets_on_topic_change(self):
        page = self.page
        page.set_viewport_size({"width": 320, "height": 780})
        review = page.locator("#essayReview")
        expect(review).to_be_hidden()
        self.pick_topic("gw27-integrated")
        page.click('[data-format="essay"]')
        expect(page.locator("#studyQuestion")).to_contain_text("종전의 지원과 견주어")
        sources = page.locator("#caseSources")
        expect(sources.locator(".case-conditions li")).to_have_count(3)
        expect(sources).to_contain_text("또 하나의 사업과 공문")
        self.assertTrue(sources.evaluate("el => el.scrollWidth <= el.clientWidth"))
        expect(review.locator("li").first).to_be_hidden()
        review.locator(":scope > summary").click()
        items = review.locator("li")
        expect(items).to_have_count(2)
        expect(items.first).to_contain_text("보호자가 지원을 거절")
        expect(items.last).to_contain_text("공백")
        expect(items.first.locator("p")).to_be_hidden()
        items.last.locator("summary").click()
        expect(items.last.locator("p")).to_contain_text("첫 만남의 날짜")
        expect(items.first.locator("p")).to_be_hidden()
        self.assertTrue(review.evaluate("el => el.scrollWidth <= el.clientWidth"))
        self.pick_topic("gw27-ai")
        expect(items.first).to_be_hidden()
        review.locator(":scope > summary").click()
        expect(items.first).to_contain_text("교사의 부담이 커질 수 있다")
        expect(sources).to_contain_text("답이 사실인지 확인하는 능력")
        expect(items.first.locator("p")).to_be_hidden()
        # The day's plan starts from the voices of one district, with its own conditions.
        page.click('[data-format="plan"]')
        expect(review).to_be_hidden()
        expect(sources).to_contain_text("혼자 풀 때는 포기하던 문제를")
        expect(sources.locator(".case-conditions li")).to_have_count(5)
        page.click('[data-format="core"]')
        expect(sources).to_be_hidden()
        expect(review).to_be_hidden()

    def test_format_changes_preserve_edits_and_restore_only_one_answer(self):
        page = self.page
        source = page.locator("#sourceText")
        self.pick_topic("gw27-basic")
        prompt = page.locator("#studyQuestion").inner_text()
        source.fill("따로 정리한 핵심입니다.")
        page.click('[data-format="essay"]')
        expect(page.locator("#studyQuestion")).to_contain_text("다중지원이 학생의 성장으로")
        expect(page.locator("#studyGoal")).to_contain_text("1,700자")
        essay = source.input_value()
        expect(page.locator("#charCountWithSpaces")).to_have_text(str(len(essay)) + "자")
        source.fill("제 논술 답안입니다.")
        page.click('[data-format="interview"]')
        expect(page.locator("#studyQuestion")).not_to_have_text(prompt)
        page.click("#showOutline")
        expect(page.locator("#studyOutline")).to_contain_text("학년이 바뀌어도 잇는 지도")
        expect(page.locator("#studyOutline li")).to_have_count(3)
        expect(page.locator("#studyTopic")).to_have_value("gw27-basic")
        interview = source.input_value()
        source.fill("제 면접 답변입니다.")
        page.select_option("#studyPolicy", "5")
        self.pick_topic("gw27-evaluation")
        expect(page.locator("#studyQuestion")).to_contain_text("학교평가")
        page.select_option("#studyPolicy", "")
        self.pick_topic("gw27-basic")
        page.reload()
        expect(page.locator('[data-format="interview"]')).to_have_attribute("aria-pressed", "true")
        expect(source).to_have_value("제 면접 답변입니다.")
        page.once("dialog", lambda d: d.accept())
        page.click("#restoreStudyAnswer")
        expect(source).to_have_value(interview)
        page.click('[data-format="essay"]')
        expect(source).to_have_value("제 논술 답안입니다.")
        page.click('[data-format="core"]')
        expect(page.locator("#studyQuestion")).to_have_text(prompt)
        expect(source).to_have_value("따로 정리한 핵심입니다.")

    def test_spoken_countdown_mask_pause_expiry_and_switch(self):
        page = self.page
        page.set_viewport_size({"width": 320, "height": 780})
        self.pause_clock()
        page.click('[data-format="interview"]')
        timer = page.locator("#interviewTime")
        source = page.locator("#sourceText")
        answer = source.input_value()
        expect(timer).to_have_text("05:00")
        page.select_option("#interviewDuration", "150")
        expect(timer).to_have_text("02:30")
        page.click("#interviewToggle")
        expect(source).to_be_hidden()
        expect(page.locator("#studyFocus")).to_be_hidden()
        expect(page.locator("#studyQuestion")).to_be_visible()
        page.clock.fast_forward(5000)
        page.click("#interviewToggle")
        paused = timer.inner_text()
        self.assertIn(paused, ("02:24", "02:25"))
        page.clock.fast_forward(5000)
        expect(timer).to_have_text(paused)
        page.click("#interviewReveal")
        expect(source).to_be_visible()
        expect(source).to_have_value(answer)
        page.click("#interviewToggle")
        page.clock.fast_forward(150000)
        expect(timer).to_have_text("00:00")
        expect(page.locator("#interviewStatus")).to_contain_text("끝났습니다")
        page.click("#interviewReset")
        expect(timer).to_have_text("02:30")
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        page.click("#interviewToggle")
        page.click('[data-format="essay"]')
        expect(source).to_be_visible()
        expect(timer).to_be_hidden()
        page.click('[data-format="interview"]')
        page.clock.fast_forward(3000)
        expect(timer).to_have_text("02:30")
        expect(source).to_have_value(answer)

    def test_practice_resumes_separately_for_each_format(self):
        page = self.page
        self.pick_topic("gw27-basic")
        page.click('[data-format="essay"]')
        page.click("#startButton")
        page.click("#memorizeBtn")
        page.fill("#userInput", "논술 쓰는 중")
        page.select_option("#practiceTopicSelect", "gw27-small:essay")
        expect(page.locator("#targetSentence")).to_contain_text("저마다의 자리를 갖는")
        page.select_option("#practiceTopicSelect", "gw27-basic:essay")
        expect(page.locator("#userInput")).to_have_value("논술 쓰는 중")
        page.click("#topicManageButton")
        page.click('[data-format="interview"]')
        expect(page.locator("#startButton")).to_have_text("문장별 연습")
        page.click("#startButton")
        page.click("#memorizeBtn")
        page.fill("#userInput", "면접 말하는 중")
        page.click("#topicManageButton")
        page.reload()
        for fmt, text in (("essay", "논술 쓰는 중"), ("interview", "면접 말하는 중")):
            page.click(f'[data-format="{fmt}"]')
            expect(page.locator("#startButton")).to_have_text("문장별 이어하기")
            page.click("#startButton")
            expect(page.locator("#userInput")).to_have_value(text)
            page.click("#topicManageButton")

    def test_planning_prompt_and_example_for_every_topic(self):
        page = self.page
        entries = page.evaluate("""() => lessons.map(l => {
            const entry = lessonById.get(l.id + ':plan');
            return [l.id, entry.question, entry.answer, entry.plan];
        })""")
        self.assertEqual(len(entries), 35)
        for column in (1, 2):
            self.assertEqual(len({entry[column] for entry in entries}), 35)
        for topic, question, answer, plan in entries:
            with self.subTest(topic=topic):
                self.assertIn(plan["title"], question)
                # The materials belong to the lesson, not to the plan, which has conditions of its own.
                self.assertNotIn("materials", plan)
                self.assertEqual(len(set(plan["conditions"])), 3)
                # Two targets, each with its present value or one note on when that value is settled.
                targets = plan["indicator"].removesuffix("(기준값은 3월 조사로 확정)")
                present = r".* \d.*에서 " if targets == plan["indicator"] else ".* "
                targets = re.split(r"(?<=이[상하]), ", targets)
                self.assertEqual(len(targets), 2)
                for target in targets:
                    self.assertRegex(target, present + r"\d+(?:%|%포인트|시간|일) 이[상하]$")
                self.assertNotIn("undefined", answer)
                sections = ["배경", "근거", "목적", "방침", "개요", "세부 추진 계획",
                            "예산 운영 계획", "기대 효과", "행정 사항"]
                self.assertEqual(re.findall(r"^\d+\. .+$", answer, re.M),
                                 [f"{i}. {name}" for i, name in enumerate(sections, 1)])
                self.assertNotRegex(answer, r"[Ⅰ-ⅿa-zA-Z○●□■※①-⑳㉠-㉻|]|교당|사업비|[억만] *원")
                # The basis names a law, the plan above this one, and the task of the annual plan.
                self.assertEqual(answer.split("2. 근거\n")[1].split("\n3. 목적")[0].split("\n"),
                                 [f"  {mark}. {line}" for mark, line in zip("가나다", plan["basis"])])
                self.assertRegex(plan["basis"][0], r"^「.+」 제\d+조")
                self.assertRegex(plan["basis"][2], r"^2027 강원교육 주요업무계획\(안\) \S")
                overview, details = answer.split("5. 개요\n")[1].split("6. 세부 추진 계획\n")
                self.assertIn("목표  " + plan["framework"]["goal"], overview)
                def programs(text):
                    return re.findall(r"^(?:추진과제 \d+|  [가나다]\.) .+$", text, re.M)
                self.assertEqual(len(programs(overview)), 16)
                self.assertEqual(programs(overview), programs(details.split("7. 예산 운영 계획")[0]))
                self.assertEqual(details.count("구분  시기  주요 내용"), 2)
                for line in answer.splitlines()[1:]:
                    if not line.startswith(" ") and "  " in line:
                        continue  # Overview and timetable cells
                    self.assertRegex(line, r"^(\d+\.|  [가-하]\.|    \d+\)|      [가-하]\)|"
                                           r"        \(\d+\)|          \([가-하]\)) \S")
                for label in ("교육과정 연계", "중점학교 운영", "교사 연수", "전문적 학습공동체",
                              "학교 컨설팅", "지역사회 연계"):
                    self.assertIn(label, answer)
                # A plan about something other than lessons words the learning community's lines itself.
                own = plan.get("wording", {})
                self.assertIn("      나) " + own.get("practice", "수업 실천과 성찰") + "\n"
                              "        (1) " + own.get("observe", "동료 교사와 관찰 기록 작성") + "\n"
                              "          (가) " + own.get("records", ["계획한 활동에 학생이 참여한 장면 기록"])[0] + "\n",
                              answer)
                for line in own.values():
                    for text in [line] if isinstance(line, str) else line:
                        self.assertIn(text, answer)
                for example in plan["support"].values():
                    self.assertIn(example, answer)
                for key in ("need", "finding", "implication", "indicator", "share", "metric", "adjust", "effect", "followUp"):
                    self.assertIn(plan[key], answer)
                self.assertEqual(len(plan["tasks"]), 3)
                self.assertEqual(len(plan["admin"]), 2)
                for instruction in plan["admin"]:
                    self.assertTrue(instruction and instruction in answer)
                for task in plan["tasks"]:
                    self.assertEqual(len(task["actions"]), 3)
                    for detail in (task["name"], task["audience"], task["lead"], task["period"], task["product"],
                                   *task["actions"]):
                        self.assertTrue(detail and detail in answer)
        self.assertEqual(page.evaluate("state.topics.length"), 1)
        self.pick_topic("gw27-basic")
        page.click('[data-format="plan"]')
        sheet = page.locator("#caseSources")
        expect(sheet.locator(".case-chart")).to_be_visible()
        expect(sheet.locator(".case-conditions li")).to_have_count(5)
        expect(sheet.locator(".case-conditions")).to_contain_text("A4 4쪽 이내")
        form = Path(__file__).resolve().parents[1] / "study-2027-plan-form.pdf"
        self.assertTrue(form.is_file())
        expect(page.locator("#planPanel a[target]")).to_have_attribute("href", form.name)
        self.assertTrue(form.with_suffix(".hwpx").is_file())
        expect(page.locator("#planPanel a[download]")).to_have_attribute("href", form.with_suffix(".hwpx").name)
        expect(page.locator("#planNumbering")).to_contain_text("1. 가. 1) 가) (1) (가)")
        page.click("#showOutline")
        expect(page.locator("#studyOutline li")).to_have_count(9)
        expect(page.locator("#studyOutline")).to_contain_text("교실과 학교 안 다중지원")

    def test_plans_of_the_draft_with_page_references_are_replaced_unless_practice_is_under_way(self):
        self.assertTrue(self.page.evaluate(r"""() => lessons.every(l => {
            const lesson = lessonById.get(l.id + ":plan");
            const {id, answer} = lesson;
            const source = "2027 강원교육 주요업무계획(안)";
            if (/\d쪽/.test(answer)) return false;
            // That edition named the annual plan alone, and its draft added the pages.
            const earlier = answer.replace(/(\n2\. 근거\n)[^]*?(?=\n3\. 목적\n)/, "$1  가. " + source + "\n  나. 분석 결과");
            const old = earlier.replace(source, source + " 7~8, 10쪽");
            if (earlier === answer || old === earlier) return false;
            lesson.previous = {...lesson.previous, plan: hashText(earlier)};
            const saved = createTopicRecord({id, sourceText: old, planWriting: {draft: "작성 중", remaining: 12345}});
            const practised = createTopicRecord({id, sourceText: old,
                practiceSession: {sourceSignature: "old", currentQueueIds: [2, 4], totalAttempts: 3}});
            const library = {topics: [saved, practised], selectedTopicId: id};
            return refreshStoredLessons(library) && saved.sourceText === answer &&
                saved.planWriting.draft === "작성 중" && saved.planWriting.remaining === 12345 &&
                practised.sourceText === old && practised.practiceSession.totalAttempts === 3 &&
                !refreshStoredLessons(library);
        })"""))

    def test_saved_plans_lose_the_checking_questions_unless_practice_is_under_way(self):
        self.assertTrue(self.page.evaluate(r"""() => studyTopics.every(l => {
            const {id, answer} = lessonById.get(l.id + ":plan");
            const old = answer.replace(/^(    4\) \(결과물\) .*\n)/gm, "$1    5) (점검 질문) 확인했는가?\n");
            const saved = createTopicRecord({id, sourceText: old, sentenceHighlights: {abc: [1]},
                planWriting: {draft: "작성 중", remaining: 12345}});
            const practised = createTopicRecord({id, sourceText: old,
                practiceSession: {sourceSignature: "old", currentQueueIds: [2, 4], totalAttempts: 3}});
            const edited = createTopicRecord({id, sourceText: old.replace("1. 배경", "1. 추진 배경")});
            const library = {topics: [saved, practised, edited], selectedTopicId: id};
            return !answer.includes("점검 질문") && old.split("\n").length === answer.split("\n").length + 3 &&
                refreshStoredLessons(library) && saved.sourceText === answer &&
                Object.keys(saved.sentenceHighlights).length === 1 && saved.planWriting.draft === "작성 중" &&
                practised.sourceText === old && practised.practiceSession.totalAttempts === 3 &&
                edited.sourceText.includes("점검 질문") && !refreshStoredLessons(library);
        })"""))

    def test_every_example_fits_four_a4_pages_with_intact_numbered_sections(self):
        page = self.page
        results = page.evaluate(r"""() => lessons.map(l => {
            const answer = lessonById.get(l.id + ":plan").answer;
            const sheets = paginatePlan(answer).map((rows, i) => makePlanSheet(rows, i+1));
            const measurement = $("planMeasure");
            const shape = sheets.map(sheet => {
                const body = sheet.querySelector(".plan-typeset");
                measurement.replaceChildren(...body.children);
                const height = measurement.clientHeight;
                const lines = Array.from(measurement.children, line => line.textContent);
                const used = measurement.lastElementChild.getBoundingClientRect().bottom -
                  measurement.getBoundingClientRect().top;
                const result = [lines[0], used/height, measurement.scrollWidth - measurement.clientWidth,
                                measurement.querySelectorAll(".sheet-table").length];
                measurement.replaceChildren();
                return result;
            });
            const lines = answer.split("\n").map(normalizeSourceSentenceValue);
            return [l.id, shape, JSON.stringify(splitSourceTextIntoSentences(answer)) === JSON.stringify(lines)];
        })""")
        self.assertEqual(len(results), 35)
        for topic, layout, intact in results:
            with self.subTest(topic=topic):
                self.assertTrue(intact)
                self.assertEqual(len(layout), 4)
                self.assertEqual([s[3] for s in layout], [6, 4, 4, 7])
                for (title, ratio, overflow, _), start in zip(layout, ("2027", "6. 세부", "  다. 중점학교", "  나.")):
                    self.assertTrue(title.startswith(start), title)
                    self.assertLessEqual(overflow, 1)
                    self.assertTrue(.60 < ratio <= 1.001, ratio)

    def test_mobile_plan_viewer_print_navigation_and_overflow(self):
        page = self.page
        page.set_viewport_size({"width": 320, "height": 760})
        self.pick_topic("gw27-basic")
        page.click('[data-format="plan"]')
        expect(page.locator("#planPageCount")).to_contain_text("4 / 4쪽")
        page.click("#planPreviewButton")
        expect(page.locator("#planViewer")).to_be_visible()
        expect(page.locator("#planPrintSheets .plan-sheet")).to_have_count(4)
        expect(page.locator("#planStage")).to_contain_text("기초학력 다중지원")
        expect(page.locator("#planStage .sheet-map")).to_have_count(4)
        self.assertTrue(page.evaluate('$("planViewport").scrollWidth <= $("planViewport").clientWidth + 1'))
        page.click("#planNext")
        expect(page.locator("#planStage")).to_contain_text("학생별 지원 계획과 담당 교원 결정")
        page.keyboard.press("ArrowRight")
        expect(page.locator("#planStage")).to_contain_text("두드림학교")
        expect(page.locator("#planStage")).not_to_contain_text("점검 질문")
        page.click("#planNext")
        expect(page.locator("#planStage")).to_contain_text("행정 사항")
        expect(page.locator("#planStage .sheet-cost")).to_have_count(7)
        expect(page.locator("#planStage .sheet-total")).to_contain_text("총액")
        expect(page.locator("#planNext")).to_be_disabled()
        page.click("#planPrev")
        expect(page.locator("#planPageIndex")).to_have_text("3 / 4쪽")
        page.click("#planZoom")
        self.assertTrue(page.evaluate('$("planViewport").scrollWidth > $("planViewport").clientWidth'))
        page.keyboard.press("Escape")
        page.click("#planWrite")
        expect(page.locator("#planPreviewButton")).to_be_disabled()
        draft = "내 답안\n" + "가나다라" * 1600 + "맨 끝"
        page.fill("#planDraft", draft)
        expect(page.locator("#planPageCount")).to_contain_text("초과")
        page.click("#planPreviewButton")
        expect(page.locator("#planViewerTitle")).to_contain_text("초과")
        self.assertEqual(page.evaluate("""() => Array.from(document.querySelectorAll(
            '#planPrintSheets .plan-typeset'), e => e.textContent).join('')"""), draft.replace("\n", ""))
        page.click("#planClose")
        expect(page.locator("#planDraft")).to_have_value(draft)
        page.fill("#planDraft", "직접 쓴 짧은 기획안")
        expect(page.locator("#planPageCount")).to_contain_text("1 / 4쪽")
        page.click("#planPreviewButton")
        expect(page.locator("#planStage")).to_contain_text("직접 쓴 짧은 기획안")
        expect(page.locator("#planStage")).not_to_contain_text("두드림학교")

    def test_short_plan_upgrade_keeps_custom_plans_and_written_drafts(self):
        page = self.page
        page.evaluate("""() => {
            const id = "gw27-basic:plan";
            const sourceText = "기존 간략 기획안";
            lessonById.get(id).previous.plan = hashText(sourceText);
            const planWriting = {draft: "예전부터 쓴 내 기획안", remaining: 90000};
            localStorage.setItem(TOPIC_LIBRARY_KEY, JSON.stringify({selectedTopicId:id,topics:[
                {id, sourceText, title:"기초학력", planWriting},
                {id:"gw27-small:plan", title:"작은학교", sourceText:"수정한 예시 기획안"}
            ]}));
            restoreSourceDraft();
        }""")
        page.reload()
        expect(page.locator("#planPageCount")).to_contain_text("4 / 4쪽")
        page.click("#planWrite")
        expect(page.locator("#planDraft")).to_have_value("예전부터 쓴 내 기획안")
        expect(page.locator("#planTime")).to_have_text("01:30")
        self.pick_topic("gw27-small")
        expect(page.locator("#sourceText")).to_have_value("수정한 예시 기획안")

    def test_roman_plan_upgrade_and_numbering_feedback_preserve_draft(self):
        p = self.page
        old = "제목\nⅠ. 추진 근거\n  ○ 기존 예시"
        p.evaluate("""sourceText => {
            const id = "gw27-basic:plan";
            lessonById.get(id).previous.planRoman = hashText(sourceText);
            const planWriting = {draft:sourceText, remaining:123000};
            localStorage.setItem(TOPIC_LIBRARY_KEY, JSON.stringify({selectedTopicId:id,
              topics:[{id, title:"기획", sourceText, planWriting}]}));
            restoreSourceDraft();
        }""", old)
        p.reload()
        self.assertIn("1. 배경", p.input_value("#sourceText"))
        expect(p.locator("#planNumberWarning")).to_be_hidden()
        p.click("#planWrite")
        expect(p.locator("#planDraft")).to_have_value(old)
        expect(p.locator("#planTime")).to_have_text("02:03")
        expect(p.locator("#planNumberWarning")).to_contain_text("2번째 줄")
        p.fill("#planDraft", "1. 추진 근거\n가. 주요업무계획\n  □ 기호")
        expect(p.locator("#planNumberWarning")).to_contain_text("3번째 줄")
        p.fill("#planDraft", "")
        p.click("#planTemplate")
        draft = p.input_value("#planDraft")
        self.assertEqual(re.findall(r"^\d+\. .+$", draft, re.M),
                         re.findall(r"^\d+\. .+$", p.input_value("#sourceText"), re.M))
        self.assertNotRegex(draft, r"[Ⅰ-ⅿ○●□■※|]")
        self.assertIn("가) (공동 설계) \n      나) 수업 실천과 성찰\n        (1) 동료 교사와 관찰 기록 작성", draft)
        self.assertEqual(draft.count("추진과제 "), 8)
        expect(p.locator("#planPageCount")).to_contain_text("4 / 4쪽")
        expect(p.locator("#planNumberWarning")).to_be_hidden()

    def test_plan_draft_clock_comparison_and_backup_by_topic(self):
        page = self.page
        page.set_viewport_size({"width": 320, "height": 790})
        self.pause_clock()
        self.pick_topic("gw27-basic")
        page.click('[data-format="plan"]')
        sample = page.input_value("#sourceText")
        page.click("#planWrite")
        expect(page.locator("#sourceText")).to_be_hidden()
        expect(page.locator("#startButton")).to_be_hidden()
        timer = page.locator("#planTime")
        draft = page.locator("#planDraft")
        expect(timer).to_have_text("80:00")
        page.click("#planTemplate")
        self.assertIn("세부 추진 계획", draft.input_value())
        self.assertNotIn("두드림학교", draft.input_value())
        text = "직접 쓴 기초학력 지원 계획\n가) 학습 진단"
        draft.fill(text)
        expect(page.locator("#planTemplate")).to_be_disabled()
        page.click("#planCompare")
        self.assertEqual(page.text_content("#planSample"), sample)
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        page.click("#planTimerToggle")
        page.clock.fast_forward(5000)
        page.click("#planTimerToggle")
        paused = timer.inner_text()
        self.assertIn(paused, ("79:54", "79:55"))
        page.clock.fast_forward(2500)
        expect(timer).to_have_text(paused)
        page.click("#planTimerToggle")
        page.clock.fast_forward(4000)
        self.pick_topic("gw27-small")
        expect(page.locator("#planWorkspace")).to_be_hidden()
        page.click("#planWrite")
        expect(draft).to_have_value("")
        expect(timer).to_have_text("80:00")
        draft.fill("작은학교 기획안")
        self.pick_topic("gw27-basic")
        page.reload()
        expect(page.locator("#planWrite")).to_have_text("기획안 이어 쓰기")
        page.click("#planWrite")
        expect(draft).to_have_value(text)
        expect(page.locator("#planComparison")).to_be_hidden()
        self.assertIn(timer.inner_text(), ("79:49", "79:50", "79:51"))
        saved = page.evaluate("""() => normalizeImportedBackup(JSON.parse(localStorage.getItem(TOPIC_LIBRARY_KEY)))
            .topics.filter(t => t.planWriting).map(t => t.planWriting.draft)""")
        self.assertCountEqual(saved, [text, "작은학교 기획안"])
        page.click("#planTimerToggle")
        page.clock.fast_forward(4801000)
        expect(timer).to_have_text("00:00")
        expect(page.locator("#planTimeStatus")).to_contain_text("시간 종료")
        expect(page.locator("#planTimerToggle")).to_be_disabled()
        page.click("#planTimerReset")
        expect(timer).to_have_text("80:00")
        expect(draft).to_have_value(text)
        page.click("#planWrite")
        expect(page.locator("#sourceText")).to_have_value(sample)

    def test_plan_sentence_practice_keeps_draft_separate(self):
        page = self.page
        self.pick_topic("gw27-basic")
        page.click('[data-format="plan"]')
        page.click("#planWrite")
        page.fill("#planDraft", "내가 작성한 기획안")
        page.click("#planWrite")
        page.click("#startButton")
        page.click("#memorizeBtn")
        page.fill("#userInput", "예시 기획안 연습")
        page.select_option("#practiceTopicSelect", "gw27-small:plan")
        expect(page.locator("#targetSentence")).to_contain_text("작은학교")
        page.select_option("#practiceTopicSelect", "gw27-basic:plan")
        expect(page.locator("#userInput")).to_have_value("예시 기획안 연습")
        page.click("#topicManageButton")
        page.click('[data-format="essay"]')
        expect(page.locator("#planPanel")).to_be_hidden()
        page.click('[data-format="plan"]')
        page.click("#planWrite")
        expect(page.locator("#planDraft")).to_have_value("내가 작성한 기획안")

    def test_example_amounts_are_separate_from_the_study_materials(self):
        page = self.page
        expect(page.locator("#studyBudget, #budgetResults")).to_have_count(0)
        self.assertTrue(page.evaluate("typeof STUDY_BUDGETS === 'undefined'"))
        # Only the district of a plan may name the budget at hand, and the model plan keeps within it.
        # The first material of an essay is a published figure, which may be an amount.
        self.assertNotRegex(
            page.evaluate("JSON.stringify(lessons.map(({planMaterials, essayMaterials, ...rest}) => rest))"),
            r"교당|사업비|\d[억만천] ?원|projects")
        limits = page.evaluate("""() => lessons.filter(l => l.planMaterials).map(l => [
            JSON.stringify(l.planMaterials).match(/([\d,]+)천원 이내/)[1],
            lessonById.get(l.id + ':plan').answer.match(/^총액  ([\d,]+)$/m)[1]])""")
        self.assertTrue(limits)
        for limit, total in limits:
            self.assertLessEqual(int(total.replace(",", "")), int(limit.replace(",", "")))
        # An essay may discuss a budget as policy, such as 주민참여예산제; the other forms may not name one.
        rest = page.evaluate("""() => JSON.stringify(lessons.map(lesson => Object.fromEntries(
            Object.entries(lesson).filter(([key]) => !key.startsWith('essay') && key !== 'planMaterials'))))""")
        self.assertNotIn("예산", rest)

    def test_plan_cost_tables_use_fictional_figures_and_correct_arithmetic(self):
        entries = self.page.evaluate("""() => lessons.map(l =>
            [l.id, lessonById.get(l.id + ':plan').answer.split('7. 예산 운영 계획\\n')[1].split('\\n8. 기대 효과')[0]])""")
        self.assertEqual(len({table for _, table in entries}), 35)
        for topic, table in entries:
            with self.subTest(topic=topic):
                caption, header, *items, total = table.splitlines()
                self.assertEqual(caption, "연습용 가상 금액  (단위 천원)")
                self.assertEqual(header, "사업명  항목  산출내역  금액  비고")
                self.assertNotRegex(table, r"출처|주요업무계획|보고회|쪽")
                self.assertEqual(len(items), 5)
                amounts = []
                for row in items:
                    name, category, formula, value, note = row.split("  ")
                    self.assertTrue(name and category and note)
                    price, units, times = re.fullmatch(
                        r"(\d+)천원씩 (\d+)[가-힣]+ (\d+)회", formula.replace(",", "")
                    ).groups()
                    amount = int(price) * int(units) * int(times)
                    self.assertEqual(value, f"{amount:,}")
                    amounts.append(amount)
                self.assertEqual(total, f"총액  {sum(amounts):,}")

    def test_plan_cost_example_switch_and_blank_exercise(self):
        p = self.page
        p.set_viewport_size({"width": 320, "height": 810})
        p.click('[data-format="plan"]')
        p.click("#planCosts summary")
        expect(p.locator("#planCosts tbody tr")).to_have_count(5)
        expect(p.locator("#planCosts")).to_contain_text("정책 연계 운영교")
        self.assertTrue(p.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        self.pick_topic("gw27-basic")
        p.click("#planCosts summary")
        expect(p.locator("#planCosts")).to_contain_text("학습코칭 지원가 활동")
        expect(p.locator("#planCosts")).not_to_contain_text("정책 연계 운영교")
        p.click("#planWrite")
        expect(p.locator("#planCosts")).to_be_hidden()
        p.click("#planTemplate")
        draft = p.input_value("#planDraft")
        self.assertIn("사업명  항목  산출내역  금액  비고", draft)
        self.assertNotIn("천원씩", draft)
        p.click("#planPreviewButton")
        expect(p.locator("#planPrintSheets .sheet-cost")).to_have_count(7)
        expect(p.locator("#planPrintSheets .sheet-cost-title")).to_have_count(1)

    def test_plan_cost_update_preserves_custom_edits_marks_and_drafts(self):
        self.assertTrue(self.page.evaluate(r"""() => lessons.every(l => {
            const lesson = lessonById.get(l.id + ":plan");
            const old = lesson.answer.replace(/7\. 예산 운영 계획\n[\s\S]+?(?=\n8\. 기대 효과)/,
                "7. 예산 운용\n  가. 기존 지원과 중복되는 지출을 조정하고 운영 후 집행 내역과 증빙 자료 대조");
            const topic = createTopicRecord({id:lesson.id, sourceText:old, sentenceHighlights:{"1":[2]},
                planWriting:{draft:"연습 중", remaining:14000}});
            const library = { topics:[topic], selectedTopicId:topic.id };
            if (!refreshStoredLessons(library) || topic.sourceText !== lesson.answer ||
                topic.planWriting.draft !== "연습 중" || topic.sentenceHighlights["1"][0] !== 2) return false;
            topic.sourceText = old + "\n직접 수정한 부분";
            return !refreshStoredLessons(library) && topic.sourceText.endsWith("직접 수정한 부분");
        })"""))

    def test_answer_updates_preserve_practice_and_marked_sentences(self):
        self.assertTrue(self.page.evaluate("""() => ["essay", "interview"].every(format => {
            const old = "이전 답안 예시입니다.";
            const topics = ["basic", "ai", "integrated", "small"].map(key => {
                const id = "gw27-" + key + ":" + format;
                lessonById.get(id).previous[format + "Original"] = hashText(old);
                return createTopicRecord({id, sourceText: old});
            });
            topics[1].practiceSession = {totalAttempts: 3};
            topics[2].sentenceHighlights = {"0": [2]};
            topics[3].manualSourceSentences = [old];
            const library = {topics, selectedTopicId: topics[0].id};
            const saved = JSON.stringify(topics.slice(1));
            return refreshStoredLessons(library) &&
                topics[0].sourceText === lessonById.get(topics[0].id).answer &&
                JSON.stringify(topics.slice(1)) === saved && !refreshStoredLessons(library);
        })"""))

    def test_copies_of_every_earlier_edition_are_refreshed(self):
        self.assertTrue(self.page.evaluate(r"""() => {
            const essay = lessonById.get("gw27-basic:essay"), plan = lessonById.get("gw27-basic:plan");
            const first = "첫 판의 논술입니다.", second = "둘째 판의 논술입니다.";
            essay.previous.essay = [hashText(first), hashText(second)];
            // An earlier wording of the plan, saved while projects still ended with a checking question.
            const worded = plan.answer.replace("1. 배경\n  가. ", "1. 배경\n  가. 예전 문구 ");
            const stored = worded.replace(/^(    4\) \(결과물\) .*\n)/gm, "$1    5) (점검 질문) 확인했는가?\n");
            plan.previous.plan = ["none", hashText(worded)];
            const topics = [first, second, stored, stored + "\n직접 보탠 줄"].map((sourceText, i) =>
                createTopicRecord({id: i < 2 ? essay.id : plan.id, sourceText}));
            const library = {topics, selectedTopicId: topics[0].id};
            return stored.split("\n").length === plan.answer.split("\n").length + 3 &&
                refreshStoredLessons(library) && !refreshStoredLessons(library) &&
                topics[0].sourceText === essay.answer && topics[1].sourceText === essay.answer &&
                topics[2].sourceText === plan.answer && topics[3].sourceText.endsWith("직접 보탠 줄");
        }"""))

    def test_saved_plans_take_the_new_name_of_the_teachers_community(self):
        self.assertEqual(self.page.evaluate(r"""() => {
            const renamed = [...lessons, ...dataCases].every(({id}) =>
                lessonById.get(id + ":plan").answer.split("\n").filter(line => line === "  나. 전문적 학습공동체 운영").length === 2);
            const plan = lessonById.get("gw27-basic:plan");
            const stored = plan.answer.replaceAll("전문적 학습공동체 운영", "더배움공동체 운영");
            // Marked sentences stay, because every row keeps its place. A plan of the learner's own is left alone.
            const marks = {"  가. 정책 공유와 사전 협의": {0: true}};
            const topics = [createTopicRecord({id: plan.id, sourceText: stored, sentenceHighlights: marks}),
                createTopicRecord({id: plan.id, sourceText: stored + "\n직접 보탠 줄"})];
            const kept = JSON.stringify(topics[0].sentenceHighlights);
            const library = {topics, selectedTopicId: plan.id};
            return [renamed, refreshStoredLessons(library), refreshStoredLessons(library),
                topics[0].sourceText === plan.answer, JSON.stringify(topics[0].sentenceHighlights) === kept && kept !== "{}",
                topics[1].sourceText === stored + "\n직접 보탠 줄"];
        }"""), [True, True, False, True, True, True])

    def test_previous_default_is_upgraded_while_custom_work_stays_intact(self):
        page = self.page
        page.evaluate("""() => {
            const old = "이전 버전에서 제공한 예시입니다.";
            const next = lessonById.get("gw27-evaluation:essay");
            next.previous.essay = hashText(old);
            const id = "gw27-budget:essay";
            const library = {selectedTopicId: id, topics: [
                {id, title:"이전 주제", sourceText:old},
                {id:"gw27-basic:essay", title:"기초학력", sourceText:"내가 쓴 논술입니다."},
                {id:"personal", title:"개인", sourceText:old}
            ]};
            localStorage.setItem(TOPIC_LIBRARY_KEY, JSON.stringify(library));
            restoreSourceDraft();
        }""")
        expect(page.locator("#studyTopic")).to_have_value("gw27-evaluation")
        self.assertGreater(len(page.input_value("#sourceText")), 1650)
        page.reload()
        expect(page.locator("#studyTopic")).to_have_value("gw27-evaluation")
        self.pick_topic("gw27-basic")
        expect(page.locator("#sourceText")).to_have_value("내가 쓴 논술입니다.")
        page.click("#personalMode")
        expect(page.locator("#sourceText")).to_have_value("이전 버전에서 제공한 예시입니다.")

    def test_preparation_is_separate_and_two_answers_share_one_clock(self):
        page = self.page
        page.set_viewport_size({"width": 320, "height": 790})
        self.pause_clock()
        self.pick_topic("gw27-basic")
        page.click('[data-format="interview"]')
        timer = page.locator("#interviewTime")
        expect(timer).to_have_text("05:00")
        expect(page.locator("#individualPrompt")).to_be_hidden()
        page.click("#interviewPlan")
        expect(page.locator("#sourceText")).to_be_hidden()
        expect(page.locator("#interviewNext")).to_be_hidden()
        page.clock.fast_forward(301000)
        expect(page.locator("#interviewStatus")).to_contain_text("구상 완료")
        expect(timer).to_have_text("05:00")
        expect(page.locator("#sourceText")).to_be_hidden()
        page.click("#interviewToggle")
        page.clock.fast_forward(150000)
        page.click("#interviewNext")
        expect(page.locator("#individualPrompt")).to_contain_text("배움이 더딘 학생")
        self.assertIn(timer.inner_text(), ("02:29", "02:30"))
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        page.clock.fast_forward(151000)
        expect(timer).to_have_text("00:00")
        expect(page.locator("#interviewStatus")).to_contain_text("끝났습니다")
        page.click("#interviewReset")
        expect(page.locator("#individualPrompt")).to_be_hidden()
        expect(page.locator("#sourceText")).to_be_visible()
        page.click("#interviewPlan")
        page.click("#interviewPlan")
        expect(page.locator("#interviewStatus")).to_contain_text("구상 완료")
        page.click("#interviewToggle")
        page.click("#interviewNext")
        self.pick_topic("gw27-evaluation")
        expect(page.locator("#individualPrompt")).to_be_hidden()
        expect(page.locator("#interviewPlan")).to_be_visible()
        expect(timer).to_have_text("05:00")

    def test_personal_and_study_answers_remain_independent(self):
        page = self.page
        library = {"topics": [{"id": "personal", "title": "기초학력", "sourceText": "나의 기존 답안입니다."}],
                   "selectedTopicId": "personal"}
        page.evaluate("data => localStorage.setItem(TOPIC_LIBRARY_KEY, data)", json.dumps(library))
        page.reload()
        source = page.locator("#sourceText")
        expect(source).to_have_value("나의 기존 답안입니다.")
        page.click("#studyMode")
        self.pick_topic("gw27-basic")
        original = source.input_value()
        self.assertIn("강원 채움 ON", original)
        source.fill("수정한 기본 답안입니다.")
        page.click("#personalMode")
        expect(source).to_have_value("나의 기존 답안입니다.")
        expect(page.locator("#topicSelect option")).to_have_count(1)
        page.reload()
        page.click("#studyMode")
        expect(source).to_have_value("수정한 기본 답안입니다.")
        page.once("dialog", lambda d: d.dismiss())
        page.click("#restoreStudyAnswer")
        expect(source).to_have_value("수정한 기본 답안입니다.")
        page.once("dialog", lambda d: d.accept())
        page.click("#restoreStudyAnswer")
        page.reload()
        expect(source).to_have_value(original)
        expect(page.locator("#restoreStudyAnswer")).to_be_hidden()
        self.assertEqual(page.evaluate("state.topics.length"), 3)
        page.click("#personalMode")
        page.once("dialog", lambda d: d.accept())
        page.click("#topicDeleteButton")
        expect(source).to_have_value("")
        page.click("#studyMode")
        expect(source).to_have_value(original)

    def test_mobile_practice_switching_and_resuming(self):
        page = self.page
        page.set_viewport_size({"width": 320, "height": 780})
        self.pick_topic("gw27-integrated")
        page.click("#startButton")
        page.click("#memorizeBtn")
        page.fill("#userInput", "지각이 잦아진")
        page.select_option("#practiceTopicSelect", "gw27-small")
        expect(page.locator("#targetSentence")).to_contain_text("작은학교")
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        page.select_option("#practiceTopicSelect", "gw27-integrated")
        expect(page.locator("#userInput")).to_have_value("지각이 잦아진")
        page.click("#topicManageButton")
        page.reload()
        expect(page.locator("#studyTopic")).to_have_value("gw27-integrated")
        expect(page.locator("#startButton")).to_have_text("문장별 이어하기")
        page.click("#startButton")
        expect(page.locator("#userInput")).to_have_value("지각이 잦아진")
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
