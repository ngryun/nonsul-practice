import io
import xml.etree.ElementTree as ET
import zipfile

from playwright.sync_api import expect

from browser_case import BrowserCase


class WritingTests(BrowserCase):
    def open_desk(self, mode):
        self.page.click(f'[data-format="{mode}"]')
        self.page.click("#openWriter")
        expect(self.page.locator("#wrBody textarea").first).to_be_visible()

    def download(self, filetype):
        page = self.page
        page.select_option("#wrType", filetype)
        with page.expect_download(timeout=15000) as pending:
            page.click("#wrDownload")
        self.assertTrue(pending.value.suggested_filename.endswith("." + filetype.lower()))
        return pending.value.path().read_bytes()

    def hwpx_section(self):
        with zipfile.ZipFile(io.BytesIO(self.download("HWPX"))) as archive:
            return ET.fromstring(archive.read("Contents/section0.xml"))

    def test_core_opens_full_answer_for_selected_topic_and_preserves_context(self):
        page = self.page
        page.select_option("#studyTopic", "gw27-integrated")
        expect(page.locator("#startButton")).to_have_text("문장별 연습")
        page.click('[data-write="essay"]')
        expect(page.locator("#wrKind")).to_have_text("논술")
        expect(page.locator("#wrTitle")).to_have_text(page.locator("#studyTopic option:checked").inner_text())
        page.fill("#wrEssay", "교실에서 시작하는 통합지원")
        page.click("#wrOutlineTab")
        expect(page.locator(".wr-flow li")).to_have_text(page.locator("#studyOutline li").all_text_contents())
        page.click("#wrSampleTab")
        expect(page.locator("#wrReference .wr-answer")).to_have_text(page.input_value("#sourceText"))
        self.assertGreater(page.locator("#wrReference mark").count(), 0)
        page.eval_on_selector("#wrReference", "el => el.scrollTop = 120")
        page.click("#wrPromptTab")
        expect(page.locator("#wrReference .wr-answer")).to_have_count(0)
        page.click("#wrSampleTab")
        self.assertEqual(page.eval_on_selector("#wrReference", "el => el.scrollTop"), 120)
        page.click("#wrClose")
        expect(page.locator("#writerAction")).to_have_text("이어 쓰기")
        page.click("[data-format=core]")
        page.click('[data-write="plan"]')
        expect(page.locator("#wrKind")).to_have_text("기획")
        page.click("#wrOutlineTab")
        expect(page.locator(".wr-flow li")).to_have_count(9)
        page.click("#wrClose")
        page.click("[data-format=essay]")
        page.click("#openWriter")
        expect(page.locator("#wrEssay")).to_have_value("교실에서 시작하는 통합지원")
        expect(page.locator("#wrPromptTab")).to_have_attribute("aria-pressed", "true")

    def test_draft_survives_reload_and_backup_without_changing_other_lessons(self):
        page = self.page
        expect(page.locator("#openWriter")).to_be_hidden()
        page.click("[data-format=interview]")
        expect(page.locator("#openWriter")).to_be_hidden()
        self.open_desk("essay")
        original = page.input_value("#sourceText")
        self.assertFalse(page.locator('script[src*="rhwp"]').count())
        expect(page.locator("#wrReference")).not_to_contain_text(original[:30])
        page.click("#wrSampleTab")
        expect(page.locator("#wrReference")).to_contain_text(original[:30])
        answer = "학생의 생각을 듣는다.\n<두 번째 문단> & 강원교육"
        page.fill("#wrEssay", answer)
        expect(page.locator("#wrMeasure strong")).to_have_text(str(len(answer)))
        page.click("#wrRun")
        expect(page.locator("#wrTime")).not_to_have_text("00:00")
        page.click("#wrRun")
        page.keyboard.press("Escape")
        expect(page.locator("#paperLab")).to_be_hidden()
        page.reload()
        page.click("#openWriter")
        expect(page.locator("#wrEssay")).to_have_value(answer)
        expect(page.locator("#wrRun")).to_have_text("계속")
        page.click("#wrReset")
        expect(page.locator("#wrTime")).to_have_text("00:00")
        page.click("#wrClose")
        self.assertEqual(page.input_value("#sourceText"), original)
        restored = page.evaluate("""() => {
            const backup = normalizeImportedBackup(JSON.parse(serializeTopicLibrary(state)));
            return backup.topics.find(t => t.id === backup.selectedTopicId).paperDraft;
        }""")
        self.assertEqual(restored["fields"]["essay"], answer)
        page.click("#topicNext")
        page.click("#openWriter")
        expect(page.locator("#wrEssay")).to_have_value("")

    def test_offline_essay_preview_and_export_preserve_paragraphs(self):
        page = self.page
        self.open_desk("essay")
        answer = "강원교육 <학교> & 학생\n\n지역과 함께하는 교실입니다."
        page.fill("#wrEssay", answer)
        page.click("#wrPreview")
        expect(page.locator("#wrPages img")).to_have_count(1, timeout=15000)
        expect(page.locator("#wrPrint")).to_be_visible()
        self.assertTrue(page.eval_on_selector("#wrPages img", "el => el.naturalWidth > 0"))
        page.click("#wrWrite")
        expect(page.locator("#wrEssay")).to_have_value(answer)
        self.assertEqual(["".join(p.itertext()) for p in self.hwpx_section()], answer.split("\n"))
        self.assertTrue(self.download("HWP").startswith(bytes.fromhex("d0 cf 11 e0 a1 b1 1a e1")))
        page.once("dialog", lambda dialog: dialog.dismiss())
        page.click("#wrFresh")
        expect(page.locator("#wrEssay")).to_have_value(answer)
        page.once("dialog", lambda dialog: dialog.accept())
        page.click("#wrFresh")
        expect(page.locator("#wrEssay")).to_have_value("")

    def test_plan_links_headings_and_exports_tables_and_budget(self):
        page = self.page
        self.open_desk("plan")
        expect(page.locator("#wrTime")).to_have_text("80:00")
        page.fill('[data-field="0"]', "학교 지원")
        page.fill('[data-field="21"]', "학교 간 공동 수업")
        page.click("#wrNav button:nth-child(2)")
        expect(page.locator('[data-field="21"]')).to_have_value("학교 간 공동 수업")
        page.fill('[data-field="19"]', "우리 지역 수업 협의")
        page.click("#wrNav button:nth-child(1)")
        expect(page.locator('[data-field="19"]')).to_have_value("우리 지역 수업 협의")
        page.click("#wrNav button:nth-child(4)")
        page.fill('[data-field="79:5:0"]', "수업 연수")
        page.fill('[data-field="79:8:0"]', "25,000")
        page.fill('[data-field="79:13:0"]', "50원")
        expect(page.locator("#wrTotal")).to_have_text("확인")
        page.fill('[data-field="79:13:0"]', "500")
        expect(page.locator("#wrTotal")).to_have_text("25,500")
        page.click("#wrClose")
        page.reload()
        page.click("#openWriter")
        expect(page.locator("#wrTotal")).to_have_text("25,500")
        page.click("#wrPreview")
        expect(page.locator("#wrMeasure")).to_have_text("A4 4쪽", timeout=15000)
        expect(page.locator("#wrPages img")).to_have_count(4)
        section = self.hwpx_section()
        text = "".join(section.itertext())
        self.assertIn("2027학년도 학교 지원 계획", text)
        self.assertEqual(text.count("학교 간 공동 수업"), 2)
        self.assertEqual(text.count("가. 우리 지역 수업 협의"), 2)
        self.assertNotIn("정책 공유와 사전 협의", text)
        self.assertNotIn("점검 질문", text)
        tables = section.findall(".//{*}tbl")
        self.assertEqual(len(tables), 8)
        self.assertIn("수업 연수", "".join(tables[-1].itertext()))
        self.assertIn("총액25,500", "".join(tables[-1].itertext()))
        page.click("#wrWrite")
        page.set_viewport_size({"width": 320, "height": 780})
        page.click("#wrCollapse")
        expect(page.locator("#wrReference")).to_be_hidden()
        self.assertGreater(page.locator(".wr-table-wrap:has(.wr-table-79)").bounding_box()["width"], 230)
        self.assertTrue(page.evaluate("['paperLab','wrStage','wrSheet'].every(id => $(id).scrollWidth <= $(id).clientWidth)"))

    def test_plan_form_follows_the_example_layout_and_moves_drafts_from_the_first_form(self):
        page = self.page
        page.click('[data-format="plan"]')
        page.evaluate("""() => {
            getSelectedTopic().paperDraft = {sheet: 3, elapsed: 0, fields: {
                "28": "안내도", "29": "지운 칸", "30": "셋째 사업", "48": "중점학교", "53:5:0": "2시간",
                "76": "지운 칸", "77": "평가", "82:8:0": "1,000", "89": "협조"
            }};
        }""")
        page.click("#openWriter")
        expect(page.locator('[data-field="86"]')).to_have_value("협조")
        expect(page.locator('[data-field="74"]')).to_have_value("평가")
        expect(page.locator("#wrTotal")).to_have_text("1,000")
        page.click("#wrNav button:nth-child(2)")
        expect(page.locator('[data-field="28"]')).to_have_value("안내도")
        expect(page.locator('[data-field="29"]')).to_have_value("셋째 사업")
        labels, template = page.evaluate(r"""() => [
            rhwpPlan.rows.slice(1).filter(row => typeof row === "string").map(row => row.replace(/(\S) {5,}\S.*$/, "$1").trimEnd()),
            planText().split("\n").map(row => row.trimEnd())
        ]""")
        self.assertEqual(len(labels), 78)
        # Searching an iterator consumes it, so this also checks the order.
        rest = iter(template)
        self.assertEqual([row for row in labels if row not in rest], [])
        page.fill('[data-field="29"]', "셋째 사업명")
        page.click("#wrClose")
        expect(page.locator("#writerAction")).to_have_text("이어 쓰기")
        draft = page.evaluate("getSelectedTopic().paperDraft")
        self.assertEqual(draft["fields"], {
            "28": "안내도", "29": "셋째 사업명", "46": "중점학교", "51:5:0": "2시간",
            "74": "평가", "79:8:0": "1,000", "86": "협조"
        })
        self.assertEqual(page.evaluate("normalizePaperDraft(getSelectedTopic().paperDraft)"), draft)
