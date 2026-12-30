import json

from playwright.sync_api import expect

from browser_case import BrowserCase


class TeacherCourseTests(BrowserCase):
    def test_two_complete_courses_and_question_review(self):
        p = self.page
        for grade, planned, immediate, exam in [("elementary", 1, 2, "1월 6일(수)"), ("secondary", 3, 1, "1월 21일(목)")]:
            p.click(f"#{grade}Mode")
            days = p.evaluate(f"{grade.upper()}_INTERVIEWS")
            self.assertEqual(len(days), 23)
            self.assertEqual(len({d["title"] for d in days}), 23)
            expect(p.locator("#teacherDays button")).to_have_count(23)
            expect(p.locator("#teacherDay option")).to_have_count(23)
            expect(p.locator("#teacherMeter")).to_have_js_property("max", 23)
            # Only the last two days are mock interviews with hidden questions.
            self.assertEqual(p.evaluate("""() => [...$('teacherDays').querySelectorAll('button')].filter(b => {
                b.click();
                return $('teacherItems').hidden && !$('teacherPreview').hidden;
            }).map(b => b.dataset.day)"""), ["22", "23"])
            self.assertTrue(all(("모의면접" in d["title"]) == (i >= 21) for i, d in enumerate(days)))
            p.click('#teacherDays [data-day="1"]')
            expect(p.locator("#teacherPrev")).to_be_disabled()
            expect(p.locator("#teacherDisclaimer")).to_contain_text("창작")
            expect(p.locator("#teacherPlan")).to_contain_text(f"2027년 {exam}입니다.")
            # The days named in the advice must match the topic groups in the list.
            groups = p.evaluate("""() => [...document.querySelectorAll('#teacherDay optgroup')].map(g =>
                `${g.label}(${g.children[0].value}~${g.lastElementChild.value}일차)`)""")
            for name in ("학교폭력·교권·안전", "실전 모의면접"):
                expect(p.locator("#teacherPlan")).to_contain_text(next(g for g in groups if g.startswith(name)))
            for day in days:
                self.assertTrue(day["tip"].strip())
                self.assertEqual(len(day["questions"]), planned + immediate)
                for q in day["questions"]:
                    self.assertTrue(all(q[k].strip() for k in ("scene", "question", "answer")))
                    self.assertEqual(len(q["checks"]), 2)
                    self.assertTrue(all(c.strip() for c in q["checks"]))
            # Visit all 161 items with the same buttons used by a learner.
            self.assertEqual(p.evaluate("""() => [...$('teacherDays').querySelectorAll('button')].map(b => {
                b.click();
                if (!$('teacherPreview').hidden) $('teacherPreview').click();
                return {
                    title: $('teacherTitle').textContent, tip: $('teacherTip').textContent,
                    questions: [...$('teacherQuestions').children].map(btn => {
                        btn.click();
                        if ($('teacherReview').open) throw Error('Example revealed on question change');
                        $('teacherReview').open = true;
                        return {scene:$('teacherScene').textContent, question:$('teacherQuestion').textContent,
                            answer:$('teacherAnswer').textContent,
                            checks:[...$('teacherChecks').children].map(c=>c.textContent)};
                    })
                };
            })"""), days)
            expect(p.locator("#teacherNext")).to_be_disabled()
            expect(p.locator("#teacherTotal")).to_have_text("0 / 23일 완료")
            expect(p.locator("#teacherQuestions button")).to_have_text(
                [f"구상형 {i+1}" for i in range(planned)] + [f"즉답형 {i+1}" for i in range(immediate)])
        self.assertEqual(p.evaluate("state.topics.length"), 1)

    def test_progress_resumes_independently_and_preserves_study(self):
        p = self.page
        p.click('[data-format="plan"]')
        p.click("#planWrite")
        p.fill("#planDraft", "쓰던 기획안")
        p.check("#lessonDone")
        p.click("#elementaryMode")
        expect(p.locator("#sourceSection")).to_be_hidden()
        expect(p.locator("#heatmapPanel")).to_be_hidden()
        p.check("#teacherDone")
        p.click("#teacherRemaining")
        expect(p.locator("#teacherDay")).to_have_value("2")
        p.click("#teacherReview summary")
        p.locator("#teacherChecks input").first.check()
        p.click("#secondaryMode")
        expect(p.locator("#teacherTotal")).to_have_text("0 / 23일 완료")
        expect(p.locator("#teacherDay")).to_have_value("1")
        p.click('#teacherDays [data-day="22"]')
        p.check("#teacherDone")
        p.reload()
        expect(p.locator("#secondaryMode")).to_have_attribute("aria-pressed", "true")
        expect(p.locator("#teacherDay")).to_have_value("22")
        expect(p.locator("#teacherDone")).to_be_checked()
        p.click("#elementaryMode")
        expect(p.locator("#teacherDay")).to_have_value("2")
        expect(p.locator("#teacherDone")).not_to_be_checked()
        p.click("#teacherReview summary")
        expect(p.locator("#teacherChecks input").first).to_be_checked()
        p.click("#studyMode")
        expect(p.locator("#teacherSection")).to_be_hidden()
        expect(p.locator("#studyMode")).to_have_attribute("aria-pressed", "true")
        expect(p.locator("#courseTotal")).to_contain_text("1 / 105개")
        p.click("#planWrite")
        expect(p.locator("#planDraft")).to_have_value("쓰던 기획안")
        p.click("#planWrite")
        expect(p.locator("#sourceSection #backupTools")).to_be_visible()

    def test_sentence_practice_reuses_a_personal_copy_and_keeps_edits(self):
        p = self.page
        for _ in range(2):
            p.click("#secondaryMode")
            p.locator("#teacherQuestions button").last.click()
            p.click("#teacherReview summary")
            answer = p.text_content("#teacherAnswer")
            p.click("#teacherPractice")
            expect(p.locator("#practiceSection")).to_be_visible()
            expect(p.locator("#studyModes")).to_be_hidden()
            p.click("#topicManageButton")
            expect(p.locator("#personalMode")).to_have_attribute("aria-pressed", "true")
            expect(p.locator("#sourceText")).to_have_value(answer)
            expect(p.locator("#topicSelect option")).to_have_count(1)
        p.fill("#sourceText", "직접 고친 답변")
        p.click("#secondaryMode")
        p.locator("#teacherQuestions button").last.click()
        p.click("#teacherReview summary")
        expect(p.locator("#teacherAnswer")).to_have_text(answer)
        p.click("#personalMode")
        expect(p.locator("#sourceText")).to_have_value("직접 고친 답변")

    def test_backup_restore_legacy_and_invalid_progress(self):
        p = self.page
        p.click("#elementaryMode")
        p.check("#teacherDone")
        p.click("#secondaryMode")
        p.click("#teacherNext")
        p.click("#teacherReview summary")
        p.locator("#teacherChecks input").last.check()
        with p.expect_download() as download:
            p.click("#exportBackupButton")
        backup = json.loads(download.value.path().read_bytes())
        self.assertEqual(backup["teacherProgress"]["elementary"]["completed"], [1])
        self.assertEqual(backup["teacherProgress"]["secondary"]["day"], 2)
        p.click("#teacherPrev")
        p.check("#teacherDone")

        def restore(data, valid=True):
            if valid:
                p.once("dialog", lambda dialog: dialog.accept())
            p.locator("#backupFileInput").set_input_files({
                "name": "interviews.json", "mimeType": "application/json",
                "buffer": json.dumps(data).encode(),
            })
            expect(p.locator("#importBackupButton")).to_be_enabled()
            expect(p.locator("#teacherBackup #sourceFeedback")).to_contain_text(
                "백업을 불러왔습니다" if valid else "불러오지 못했습니다")

        restore(backup)
        expect(p.locator("#teacherDay")).to_have_value("2")
        expect(p.locator("#teacherTotal")).to_have_text("0 / 23일 완료")
        restore({"topics": backup["topics"]})
        backup["teacherProgress"]["secondary"]["day"] = 24
        restore(backup, False)
        p.reload()
        expect(p.locator("#teacherDay")).to_have_value("2")
        p.click("#teacherReview summary")
        expect(p.locator("#teacherChecks input").last).to_be_checked()
        p.click("#elementaryMode")
        expect(p.locator("#teacherDone")).to_be_checked()

    def test_last_day_and_failed_save(self):
        p = self.page
        p.click("#elementaryMode")
        p.evaluate("""() => {
            for (const b of $('teacherDays').querySelectorAll('button')) {
                b.click();
                $('teacherDone').click();
            }
        }""")
        expect(p.locator("#teacherTotal")).to_have_text("23 / 23일 완료")
        expect(p.locator("#teacherRemaining")).to_be_disabled()
        p.evaluate("() => {Storage.prototype.setItem = () => {throw new Error('Full')};}")
        p.click("#teacherDone")
        expect(p.locator("#teacherWarning")).to_be_visible()
        expect(p.locator("#teacherDone")).to_be_checked()
        p.reload()
        expect(p.locator("#teacherTotal")).to_have_text("23 / 23일 완료")

    def test_unreadable_progress_is_not_overwritten_or_silently_omitted(self):
        p = self.page
        p.evaluate("localStorage.setItem(teacherCourses.key,'broken')")
        p.click("#secondaryMode")
        expect(p.locator("#teacherWarning")).to_be_visible()
        p.click("#teacherDone")
        expect(p.locator("#teacherDone")).not_to_be_checked()
        with p.expect_download() as download:
            p.click("#exportBackupButton")
        self.assertNotIn("teacherProgress", json.loads(download.value.path().read_bytes()))
        expect(p.locator("#sourceFeedback")).to_contain_text("임용 면접 진도가 빠진 백업")
        self.assertEqual(p.evaluate("localStorage.getItem(teacherCourses.key)"), "broken")

    def test_another_tabs_draft_survives_copy_to_personal_topics(self):
        p = self.page
        p.click("#elementaryMode")
        other = p.context.new_page()
        other.route("https://**/*", lambda route: route.abort())
        other.goto(p.url.split("#")[0])
        other.click('[data-format="plan"]')
        other.click("#planWrite")
        other.fill("#planDraft", "다른 탭의 기획안")
        p.click("#teacherReview summary")
        p.click("#teacherPractice")
        p.click("#topicManageButton")
        p.click("#studyMode")
        p.click("#planWrite")
        expect(p.locator("#planDraft")).to_have_value("다른 탭의 기획안")

    def test_mobile_picker_and_layout(self):
        p = self.page
        p.set_viewport_size({"width": 320, "height": 740})
        p.click("#secondaryMode")
        p.select_option("#teacherDay", "23")
        expect(p.locator("#teacherScene")).to_be_hidden()
        p.click("#teacherStart")
        expect(p.locator("#oralKind")).to_have_text("실전 모의면접")
        expect(p.locator("#oralPassage")).to_be_empty()
        p.click("#oralPrepare")
        expect(p.locator("#oralReading h3")).to_have_count(3)
        p.click("#oralClose")
        p.click("#teacherPreview")
        p.locator("#teacherQuestions button").last.click()
        p.click("#teacherReview summary")
        for width in (320, 360, 390, 731, 850, 851, 1024, 1400):
            p.set_viewport_size({"width": width, "height": 740})
            self.assertTrue(p.evaluate("""() => [...document.querySelectorAll(
                '.site-bar,#teacherSection,.teacher-sheet,#teacherQuestions,#teacherReview,#teacherDays'
            )].every(el => el.scrollWidth <= el.clientWidth + 1)"""), width)
        expect(p.locator("#teacherDays [aria-current]")).to_have_attribute("data-day", "23")
