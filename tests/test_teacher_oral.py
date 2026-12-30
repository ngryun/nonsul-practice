from datetime import datetime, timedelta

from playwright.sync_api import expect

from browser_case import BrowserCase
from test_interview import TEST_INPUT


class TeacherOralTests(BrowserCase):
    def setUp(self):
        super().setUp()
        self.page.add_init_script(TEST_INPUT)
        self.page.reload()

    def open_desk(self, grade):
        p = self.page
        p.click(f"#{grade}Mode")
        p.click("#teacherStart")
        expect(p.locator("#oralLab")).to_be_visible()
        expect(p.locator("#oralDuration")).to_be_hidden()
        expect(p.locator("#oralMark")).to_be_hidden()
        expect(p.locator("#oralTime")).to_have_text("10:00")
        return p.evaluate(f"{grade.upper()}_INTERVIEWS[0].questions")

    def assert_prompts(self, questions, shown):
        p = self.page
        expect(p.locator("#oralReading h3")).to_have_text([questions[i]["question"] for i in shown])
        expect(p.locator("#oralExample")).to_be_disabled()
        expect(p.locator("#oralOutline")).to_be_disabled()
        # Even a hidden node containing the next question could give the prompt away.
        text = p.text_content("#oralReading")
        for i, q in enumerate(questions):
            self.assertEqual(q["scene"] in text, i in shown)
            self.assertEqual(q["question"] in text, i in shown)
            self.assertNotIn(q["answer"], text)
            for check in q["checks"]:
                self.assertNotIn(check, text)

    def test_preparation_shared_deadline_review_and_retry(self):
        p = self.page
        p.clock.install()
        p.clock.pause_at(datetime.now() + timedelta(seconds=1))
        for grade, prepared, total in [("elementary", 1, 3), ("secondary", 3, 4)]:
            with self.subTest(grade=grade):
                questions = self.open_desk(grade)
                self.assertEqual(len(questions), total)
                self.assert_prompts(questions, range(prepared))
                p.click("#oralPrepare")
                p.fill("#oralMemo", "첫 문장 연습")
                p.clock.fast_forward(599000)
                expect(p.locator("#oralPhase")).to_have_text("구상 중")
                expect(p.locator("#oralTime")).to_have_text("00:01")
                self.assert_prompts(questions, range(prepared))
                p.clock.fast_forward(2000)
                expect(p.locator("#oralPhase")).to_have_text("구상 완료")
                expect(p.locator("#oralTime")).to_have_text("10:00")
                self.assert_prompts(questions, range(prepared))
                p.click("#oralTimer")
                for i in range(total):
                    if i:
                        p.clock.fast_forward(60000)
                        p.click("#oralNext")
                    self.assert_prompts(questions, [i])
                    expect(p.locator("#oralKind")).to_contain_text("구상형" if i < prepared else "즉답형")
                    expect(p.locator("#oralTime")).to_have_text(f"{10-i:02}:00")
                    expect(p.locator("#oralMemo")).to_be_visible(visible=i < prepared)
                expect(p.locator("#oralNext")).to_be_hidden()
                p.clock.fast_forward((11 - total) * 60000 + 1000)
                expect(p.locator("#oralTime")).to_have_text("00:00")
                expect(p.locator("#oralPhase")).to_have_text("답변 완료")
                expect(p.locator("#oralReading h3")).to_have_text([q["question"] for q in questions])
                expect(p.locator("#oralReference .oral-example")).to_have_text([q["answer"] for q in questions])
                checks = p.locator("#oralReference input[type=checkbox]")
                expect(checks).to_have_count(sum(len(q["checks"]) for q in questions))
                checks.first.check()
                p.click("#oralOutline")
                expect(checks.first).to_be_checked()
                p.click("#oralPrepare")
                self.assert_prompts(questions, range(prepared))
                p.click("#oralPrepare")
                p.click("#oralTimer")
                self.assert_prompts(questions, [0])
                p.click("#oralStop")
                expect(checks.first).to_be_checked()
                p.click("#oralClose")
        self.assertEqual(p.evaluate("testInputs.length"), 0)
        p.click("#studyMode")
        p.click("[data-format=interview]")
        p.click("#openOral")
        expect(p.locator("#oralDuration")).to_be_enabled()
        expect(p.locator("#oralDuration")).to_be_visible()
        expect(p.locator("#oralMark")).to_be_visible()
        expect(p.locator("#oralOutline")).to_have_text("전체 흐름")
        expect(p.locator("#oralTime")).to_have_text("05:00")
        p.click("#oralTimer")
        p.click("#oralNext")
        expect(p.locator("#oralQuestion")).to_have_text(p.text_content("#individualQuestion"))
        expect(p.locator("#oralNext")).to_be_hidden()

    def test_continuous_recording_first_immediate_split_and_restore(self):
        p = self.page
        questions = self.open_desk("elementary")
        started = p.evaluate("Date.now()")
        p.click("#oralRecord")
        expect(p.locator("#oralPhase")).to_have_text("녹음 중")
        expect(p.locator("#oralTime")).not_to_have_text("10:00")
        p.click("#oralNext")
        first_immediate = p.evaluate("Date.now()")
        self.assert_prompts(questions, [1])
        expect(p.locator("#oralTime")).not_to_have_text("09:59")
        p.click("#oralNext")
        self.assert_prompts(questions, [2])
        p.click("#oralStop")
        expect(p.locator("#oralSegments")).to_be_visible()
        expect(p.locator("#oralDetail")).to_contain_text("즉답형")
        self.assertEqual(p.evaluate("testInputs.map(input => input.stream.active)"), [False])
        with p.expect_download() as download:
            p.click("#oralDownload")
        self.assertGreater(download.value.path().stat().st_size, 500)
        p.click("#oralClose")
        saved = p.evaluate("""async () => {
            const recordings = await exportSentenceRecordingsForBackup();
            const file = new File([JSON.stringify({topics:state.topics, recordings})], 'backup.json');
            const imported = await prepareImportedBackup(file);
            await removeSentenceRecording(recordings[0].storageKey);
            await storeImportedBackup(imported);
            return (await listAllSentenceRecordings()).map(({storageKey, oral}) => ({storageKey, oral}));
        }""")
        self.assertEqual(len(saved), 1)
        self.assertTrue(saved[0]["storageKey"].startswith("oral|teacher-elementary-01|"))
        self.assertEqual(saved[0]["oral"]["seconds"], 600)
        self.assertGreater(saved[0]["oral"]["split"], 500)
        self.assertLessEqual(saved[0]["oral"]["split"], first_immediate - started)
        p.reload()
        self.open_desk("elementary")
        expect(p.locator("#oralCount")).to_have_text("1개")
        p.eval_on_selector("#oralAudio", "audio => audio.muted = true")
        p.click("#oralSecond")
        p.wait_for_function("$('oralAudio').currentTime > .8 && !$('oralAudio').paused")
        self.assert_prompts(questions, [0])
        p.click("#oralClose")
        self.open_desk("secondary")
        expect(p.locator("#oralCount")).to_have_text("0개")

    def test_secondary_prepared_questions_do_not_start_immediate_segment(self):
        p = self.page
        p.clock.install()
        self.open_desk("secondary")
        p.click("#oralRecord")
        expect(p.locator("#oralPhase")).to_have_text("녹음 중")
        expect(p.locator("#oralTime")).not_to_have_text("10:00")
        p.click("#oralNext")
        p.click("#oralNext")
        expect(p.locator("#oralKind")).to_contain_text("구상형")
        p.clock.fast_forward(600000)
        expect(p.locator("#oralTime")).to_have_text("00:00")
        expect(p.locator("#oralDetail")).to_contain_text("즉답형 미진행")
        expect(p.locator("#oralSegments")).to_be_hidden()
        self.assertEqual(p.evaluate("testInputs.map(input => input.stream.active)"), [False])
        self.assertEqual(p.evaluate("async () => (await listAllSentenceRecordings())[0].oral"),
                         {"seconds": 600, "split": None})
