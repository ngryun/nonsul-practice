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
        self.pick_topic("gw27-integrated")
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
        page.fill('[data-field="8"]', "강원교육 주요업무계획의 과제")
        page.fill('[data-field="23"]', "학교 간 공동 수업")
        page.click("#wrNav button:nth-child(2)")
        expect(page.locator('[data-field="23"]')).to_have_value("학교 간 공동 수업")
        page.fill('[data-field="21"]', "우리 지역 수업 협의")
        page.click("#wrNav button:nth-child(1)")
        expect(page.locator('[data-field="21"]')).to_have_value("우리 지역 수업 협의")
        page.click("#wrNav button:nth-child(4)")
        page.fill('[data-field="81:5:0"]', "수업 연수")
        page.fill('[data-field="81:8:0"]', "25,000")
        page.fill('[data-field="81:13:0"]', "50원")
        expect(page.locator("#wrTotal")).to_have_text("확인")
        page.fill('[data-field="81:13:0"]', "500")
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
        self.assertIn("2. 근거  가.   나.   다. 강원교육 주요업무계획의 과제3. 목적", text)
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
        self.assertGreater(page.locator(".wr-table-wrap:has(.wr-table-81)").bounding_box()["width"], 230)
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
        expect(page.locator('[data-field="88"]')).to_have_value("협조")
        expect(page.locator('[data-field="75"]')).to_have_value("평가")
        expect(page.locator("#wrTotal")).to_have_text("1,000")
        page.click("#wrNav button:nth-child(2)")
        expect(page.locator('[data-field="30"]')).to_have_value("안내도")
        expect(page.locator('[data-field="31"]')).to_have_value("셋째 사업")
        labels, template = page.evaluate(r"""() => [
            rhwpPlan.rows.slice(1).filter(row => typeof row === "string").map(row => row.replace(/(\S) {5,}\S.*$/, "$1").trimEnd()),
            planText().split("\n").map(row => row.trimEnd())
        ]""")
        self.assertEqual(len(labels), 80)
        # Searching an iterator consumes it, so this also checks the order.
        rest = iter(template)
        self.assertEqual([row for row in labels if row not in rest], [])
        page.fill('[data-field="31"]', "셋째 사업명")
        page.click("#wrClose")
        expect(page.locator("#writerAction")).to_have_text("이어 쓰기")
        draft = page.evaluate("getSelectedTopic().paperDraft")
        self.assertEqual(draft["fields"], {
            "30": "안내도", "31": "셋째 사업명", "45": "중점학교", "50:5:0": "2시간",
            "75": "평가", "81:8:0": "1,000", "88": "협조"
        })
        self.assertEqual(page.evaluate("normalizePaperDraft(getSelectedTopic().paperDraft)"), draft)
        # The second form had two lines of basis and two of background. Its fields after them move down.
        self.assertEqual(page.evaluate("""normalizePaperDraft({form: 2, sheet: 1, elapsed: 5, fields: {
            essay: "글", "0": "제목", "6": "상위 계획", "8": "목적", "16:6:0": "사업", "79:8:0": "1,000", "86": "협조"
        }})"""), {"form": 5, "sheet": 1, "elapsed": 5, "fields": {
            "essay": "글", "0": "제목", "7": "상위 계획", "10": "목적", "18:6:0": "사업", "81:8:0": "1,000", "88": "협조"
        }})
        # The third form checked and adjusted under task 1 and evaluated under the curriculum. Those three
        # lines now follow the visiting team and the indicators, and the lines between them close up.
        self.assertEqual(page.evaluate("""normalizePaperDraft({form: 3, sheet: 2, elapsed: 0, fields: {
            "32": "방법", "33": "확인", "34": "조정", "36": "연계", "37": "활동", "38": "평가", "39": "둘째 사업",
            "47": "중점학교", "52:5:0": "2시간", "66": "지원", "67": "셋째 사업", "77": "지표", "78": "반영"
        }})""")["fields"], {
            "33": "방법", "65": "확인", "66": "조정", "35": "연계", "36": "활동", "78": "평가", "37": "둘째 사업",
            "45": "중점학교", "50:5:0": "2시간", "64": "지원", "67": "셋째 사업", "77": "지표", "79": "반영"
        })
        # The fourth form gave the background two lines. The third line is paragraph 4, so the basis and
        # everything after it move down one paragraph, and the two lines written before stay where they are.
        self.assertEqual(page.evaluate("""normalizePaperDraft({form: 4, sheet: 0, elapsed: 0, fields: {
            "0": "제목", "2": "정책", "3": "현황", "5": "법령", "17:6:0": "사업", "80:8:0": "1,000", "87": "협조"
        }})""")["fields"], {
            "0": "제목", "2": "정책", "3": "현황", "6": "법령", "18:6:0": "사업", "81:8:0": "1,000", "88": "협조"
        })

    def test_every_example_plan_becomes_a_four_page_hangul_document_with_the_same_text(self):
        page = self.page
        result = page.evaluate("""async () => {
            const flat = text => text.replace(/\\s/g, "");
            const odd = [];
            let quotes = 0;
            for (const {id} of studyTopics) {
                const answer = lessonById.get(id + ":plan").answer;
                const pictures = await planDocumentPages(answer);
                let shown = "";
                for (const url of pictures) {
                    const picture = new DOMParser().parseFromString(await (await fetch(url)).text(), "image/svg+xml");
                    for (const node of picture.querySelectorAll("text")) {
                        shown += node.textContent;
                        // An opening quotation mark sits at the right of its cell, next to the word.
                        if (node.textContent === "‘") node.getAttribute("text-anchor") === "end" ? quotes++ : odd.push([id, "‘"]);
                    }
                    URL.revokeObjectURL(url);
                }
                if (pictures.length !== 4 || flat(shown) !== flat(answer)) odd.push([id, pictures.length]);
            }
            return {topics: studyTopics.length, odd, quotes: quotes > 0};
        }""")
        self.assertEqual(result, {"topics": 37, "odd": [], "quotes": True})

    def test_example_plan_previews_as_a_hangul_document_beside_the_typeset_sheets(self):
        page = self.page
        button = page.locator("#planDocumentButton")
        page.click('[data-format="essay"]')
        expect(button).to_be_hidden()
        page.click('[data-format="plan"]')
        button.click()
        title = page.locator("#planViewerTitle")
        expect(title).to_have_text("예시 기획안 · 한글 4쪽", timeout=15000)
        expect(page.locator("#planViewDocument")).to_have_attribute("aria-pressed", "true")
        expect(page.locator("#planViewerNote")).to_contain_text("한글 문서 기준")
        expect(page.locator("#planPrintSheets img")).to_have_count(4)
        self.assertTrue(page.eval_on_selector("#planStage img", "el => el.naturalWidth > 0"))
        self.assertTrue(page.evaluate('$("planViewport").scrollWidth <= $("planViewport").clientWidth + 1'))
        page.click("#planNext")
        page.click("#planViewSheet")
        expect(title).to_have_text("예시 기획안 · A4 4쪽")
        expect(page.locator("#planPageIndex")).to_have_text("2 / 4쪽")
        expect(page.locator("#planStage .plan-sheet")).to_contain_text("세부 추진 계획")
        expect(page.locator("#planViewerNote")).to_be_hidden()
        page.click("#planViewDocument")
        expect(title).to_have_text("예시 기획안 · 한글 4쪽")
        expect(page.locator("#planPageIndex")).to_have_text("2 / 4쪽")
        page.click("#planClose")
        expect(page.locator("#planPrintSheets img")).to_have_count(0)
        self.assertEqual(page.evaluate("planPaper.pictures.length"), 0)

        # An example that no longer follows the form stays on the typeset sheets.
        answer = page.input_value("#sourceText")
        page.fill("#sourceText", answer.replace("\n2. 근거", "\n  라. 줄을 하나 더한 답안\n2. 근거"))
        button.click()
        expect(page.locator("#planViewerNote.warn")).to_contain_text("6번째 줄")
        expect(title).to_have_text("예시 기획안 · A4 4쪽")
        expect(page.locator("#planViewSheet")).to_have_attribute("aria-pressed", "true")
        expect(page.locator("#planStage .plan-sheet")).to_be_visible()
        page.click("#planClose")

        # A copy from the edition with checking questions is shown without them.
        earlier = answer.replace("\n    4) (결과물) ", "\n    5) (점검 질문) 끝까지 참여했는가\n    4) (결과물) ")
        self.assertEqual(len(earlier.split("\n")), 122)
        page.fill("#sourceText", earlier)
        button.click()
        expect(title).to_have_text("예시 기획안 · 한글 4쪽")
        expect(page.locator("#planViewerNote")).to_contain_text("점검 질문")
        expect(page.locator("#planViewerNote")).not_to_have_class("warn")
        page.click("#planClose")

        # A copy from the edition with two lines of basis leaves the third line of the form empty.
        lines = answer.split("\n")
        self.assertEqual((lines[5], lines[8][:5], lines[9]), ("2. 근거", "  다. ", "3. 목적"))
        page.fill("#sourceText", "\n".join(lines[:8] + lines[9:]))
        button.click()
        expect(title).to_have_text("예시 기획안 · 한글 4쪽")
        expect(page.locator("#planViewerNote")).not_to_have_class("warn")
        page.click("#planClose")

        # So does a copy from the edition with two lines of background, which had no labels.
        self.assertEqual((lines[1], lines[2][:12], lines[4][:10]), ("1. 배경", "  가. (정책 환경)", "  다. (시사점)"))
        page.fill("#sourceText", "\n".join(lines[:2] + ["  가. 예전 판의 첫 줄", "  나. 예전 판의 둘째 줄"] + lines[5:]))
        button.click()
        expect(title).to_have_text("예시 기획안 · 한글 4쪽")
        expect(page.locator("#planViewerNote")).not_to_have_class("warn")
        page.click("#planClose")

        # The user's own text has no form to follow.
        page.click("#planWrite")
        expect(button).to_be_hidden()
        page.fill("#planDraft", "직접 쓴 짧은 기획안")
        page.click("#planPreviewButton")
        expect(title).to_have_text("내 기획안 · A4 1쪽")
        expect(page.locator("#planViewSwitch")).to_be_hidden()

