from playwright.sync_api import expect

from browser_case import BrowserCase


class StudyHighlightsTests(BrowserCase):
    def test_every_answer_has_curated_ink_without_filling_personal_storage(self):
        results = self.page.evaluate("""() => Array.from(lessonById.values(), lesson => {
            const topic = createStudyTopic(lesson);
            const doc = collectTopicDocumentExportData(topic);
            const temp = document.createElement('div');
            const original = doc.sentences.every(s => {
                temp.innerHTML = s.html;
                return temp.textContent === normalizeForCompare(s.text);
            });
            return [lesson.id, doc.highlightedTokenCount, original, topic.sentenceHighlights];
        })""")
        self.assertEqual(len(results), 149)  # 35 daily topics + two case sets + one extra interview
        for identity, count, original, personal in results:
            with self.subTest(identity=identity):
                self.assertGreater(count, 0)
                self.assertTrue(original)
                self.assertEqual(personal, {})

    def test_preview_preserves_editor_text_scroll_and_user_changes(self):
        page = self.page
        page.set_viewport_size({"width": 390, "height": 840})
        page.select_option("#studyTopic", "gw27-credit")
        page.click('[data-format="essay"]')
        ink = page.locator("#sourceHighlights")
        answer = page.input_value("#sourceText")
        self.assertEqual(ink.text_content(), answer)
        self.assertIn("강원온라인학교", ink.locator("mark").all_text_contents())
        page.locator("#sourceText").evaluate("s => s.scrollTop = s.scrollHeight")
        page.wait_for_function("""() => $('sourceHighlights').scrollTop > 0 &&
            $('sourceHighlights').scrollTop === $('sourceText').scrollTop""")
        page.click("#sourceHighlightToggle")
        expect(ink).to_be_hidden()
        self.assertEqual(page.input_value("#sourceText"), answer)
        page.click("#sourceHighlightToggle")
        expect(ink).to_be_visible()
        page.fill("#sourceText", "내가 쓴 강원온라인학교 문장입니다. <mark>직접 편집</mark>")
        expect(ink.locator("mark")).to_have_count(0)
        expect(page.locator("#sourceHighlightToggle")).to_be_hidden()

    def test_personal_ink_and_removed_suggestions_survive_resume_and_export(self):
        page = self.page
        page.click("#startButton")
        words = page.locator("#targetSentence .sentence-token")
        expect(words.nth(4).locator("mark")).to_have_text("가능성")
        self.assertIn(4, page.evaluate("""() =>
            buildClozeData(state.sourceSentences[0].text, 'assist').blanks"""))
        words.nth(4).click()
        words.first.click()
        expect(words.nth(4).locator("mark")).to_have_count(0)
        page.click("#topicManageButton")
        page.reload()
        expect(page.locator("#sourceHighlights .manual-keyword")).to_have_text("학생이")
        exported = page.evaluate("""() =>
            collectTopicDocumentExportData(getSelectedTopic()).sentences[0].html""")
        self.assertIn('class="export-highlight">학생이', exported)
        self.assertNotIn('class="export-highlight">가능성', exported)
        page.click("#startButton")
        expect(words.nth(4).locator("mark")).to_have_count(0)
        expect(words.first).to_have_class("sentence-token user-highlight")
        words.nth(4).click()
        expect(words.nth(4).locator("mark")).to_have_text("가능성")
        self.assertEqual(page.evaluate("() => Object.values(getSelectedTopic().sentenceHighlights)"), [[0]])

    def test_extra_prompt_hides_all_six_competencies_until_reveal(self):
        page = self.page
        page.select_option("#studyTopic", "gw27-small")
        page.click('[data-format="interview"]')
        page.click("#extraInterview")
        expect(page.locator("#sourceHighlights")).to_be_hidden()
        expect(page.locator("#sourceHighlightToggle")).to_be_hidden()
        page.click("#interviewReveal")
        expect(page.locator("#studySource")).to_contain_text("고등학교 교육과정")
        expect(page.locator("#sourceHighlights")).to_be_visible()
        marks = page.locator("#sourceHighlights mark").all_text_contents()
        self.assertEqual(marks.count("역량"), 6)
        self.assertIn("지식정보활용", marks)
        self.assertNotIn("역량입니다.", marks)
        page.click("#interviewPlan")
        expect(page.locator("#sourceHighlights")).to_be_hidden()
