from pathlib import Path
import re

from playwright.sync_api import expect

from browser_case import BrowserCase


class CaseTests(BrowserCase):
    def test_practice_cases_stay_outside_daily_progress_and_keep_separate_drafts(self):
        page = self.page
        page.set_viewport_size({"width": 320, "height": 800})
        for policy, before, case in [("삶의 뿌리, 강한 학력", "gw27-ib", "gw27-concept"), ("모두를 품는 포용교육", "gw27-mind", "gw27-sel")]:
            topics = page.locator(f'#studyTopic optgroup[label="{policy}"]').evaluate("g => Array.from(g.children, o => o.value)")
            self.assertEqual(topics.index(case), topics.index(before) + 1)
        expect(page.locator("#studyTopic optgroup")).to_have_count(6)
        expect(page.locator("#caseBook")).to_be_hidden()
        page.click("#courseToday")
        page.check("#wrDone")
        page.click("#wrClose")
        # rows counts the chart and the table of the problem sheet
        lines = ":is(tbody tr, .case-chart [role=row]:has([role=cell]))"
        for name, rows, amount, text in [
            ("sel", 8, "4,000", "도움 요청 경로 확인"),
            ("concept", 6, "3,000", "전이 과제 설계"),
        ]:
            self.pick_topic(f"gw27-{name}")
            for tab in ("core", "plan"):
                page.click(f"#studyFormats [data-format={tab}]")
                expect(page.locator("#caseBook")).to_be_visible()
                expect(page.locator("#studyGoal")).to_contain_text("추가 모의문항")
            expect(page.locator("#lessonMark")).to_be_hidden()
            expect(page.locator(f"#caseSources {lines}")).to_have_count(rows)
            expect(page.locator("#caseSources .case-analysis li").first).to_be_hidden()
            expect(page.locator("#caseSources .case-voices li")).to_have_count(3)
            expect(page.locator("#caseSources .case-conditions li")).to_have_count(6)
            expect(page.locator("#caseSources .case-conditions")).to_contain_text(amount)
            expect(page.locator("#planCondition")).to_be_hidden()
            expect(page.locator("#planCosts tfoot td").first).to_have_text(amount)
            expect(page.locator("#planPageCount")).to_contain_text("4 / 4쪽")
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            page.click("#openWriter")
            expect(page.locator("#wrMark")).to_be_hidden()
            expect(page.locator(f"#wrReference {lines}")).to_have_count(rows)
            expect(page.locator("#wrReference .case-analysis")).to_have_count(0)
            expect(page.locator("#wrReference .case-conditions li")).to_have_count(6)
            expect(page.locator("#wrReference h3")).to_have_count(1)
            self.assertTrue(page.evaluate("$('wrReference').scrollWidth <= $('wrReference').clientWidth"))
            page.fill('#wrBody [data-field="2"]', text)
            page.click("#wrOutlineTab")
            expect(page.locator("#wrReference .case-analysis input")).to_have_count(4)
            page.click("#wrClose")
            page.click("[data-format=essay]")
            expect(page.locator("#caseSources .case-conditions")).to_have_count(0)
            page.click("#openWriter")
            expect(page.locator(f"#wrReference {lines}")).to_have_count(rows)
            expect(page.locator("#wrReference .case-conditions")).to_have_count(0)
            page.click("#wrClose")
            page.click("[data-format=interview]")
            page.click("#openOral")
            expect(page.locator("#oralMark")).to_be_hidden()
            expect(page.locator(f"#oralPassage {lines}")).to_have_count(rows)
            page.click("#oralTimer")
            expect(page.locator(f"#oralPassage {lines}")).to_have_count(rows)
            page.click("#oralNext")
            expect(page.locator("#oralPassage table")).to_have_count(0)
            page.click("#oralClose")
        page.reload()
        self.pick_topic("gw27-sel")
        page.click("#studyFormats [data-format=plan]")
        page.click("#openWriter")
        expect(page.locator('#wrBody [data-field="2"]')).to_have_value("도움 요청 경로 확인")
        page.click("#wrClose")
        self.pick_topic("gw27-mind")
        expect(page.locator("#caseSources")).to_be_hidden()
        expect(page.locator("#caseBook")).to_be_hidden()
        expect(page.locator("#planCaseA")).to_be_visible()
        expect(page.locator("#lessonMark")).to_be_visible()
        expect(page.locator("#courseTotal")).to_have_text("0 / 35일 완료 · 1 / 105개")
        page.click("#openSchedule")
        expect(page.locator("#scheduleRows tr")).to_have_count(35)

    def test_data_and_answers(self):
        page = self.page
        cases = page.evaluate("""() => dataCases.map(c => ({
            ...c, output:lessonById.get(c.id+':plan').answer, costs:practiceCosts(c.id),
            editions:Object.keys(c.previous).map(format =>
                [c.previous[format], hashText(lessonById.get(studyId(c.id, format)).answer)])
        }))""")
        self.assertEqual([c["id"] for c in cases], ["gw27-sel", "gw27-concept"])
        for c, budget in zip(cases, [4000, 3000]):
            answer = c["output"]
            self.assertNotRegex(answer, r"undefined|[Ⅰ-ⅿa-zA-Z○●□■※①-⑳㉠-㉻|]")
            self.assertEqual(len(re.findall(r"^\d+\. ", answer, re.M)), 9)
            self.assertEqual(sum(row[2]*row[3]*row[5] for row in c["plan"]["costs"]), budget)
            self.assertIn("총액  " + format(budget, ","), answer)
            self.assertTrue(1650 <= len(c["essay"]) <= 1750)
            self.assertTrue(550 <= len(c["interview"]) <= 650)
            self.assertEqual(len(c["interviewCases"]), 2)
            self.assertEqual(len(c["essayCases"]), 2)
            self.assert_essay_frame(c["essay"], c["essayOutline"])
            for case in c["essayCases"]:
                self.assertIn(case["problem"] + " " + case["response"], c["essay"])
            # Each case writes its own lines where the daily topics share wording.
            self.assertNotRegex(answer, "대상 선정 절차|관내 희망교|권역별 나눔의 날|차년도 반영|퍼센트")
            self.assertIn("(미달 시 조치)", answer)
            for wording in c["plan"]["wording"].values():
                for line in [wording] if isinstance(wording, str) else wording:
                    self.assertIn(line, answer)
            # A listed earlier edition must differ from the current answer, or its saved copy would reset on every visit.
            self.assertTrue(c["editions"])
            for earlier, current in c["editions"]:
                self.assertNotEqual(earlier, current)
        for term in ["19%포인트", "비공개", "순회상담 2교", "48%", "첫 면담"]:
            self.assertIn(term, cases[0]["output"])
        awareness = dict((row[0], row[1:]) for row in cases[0]["caseStudy"]["rows"])["도움을 청할 어른과 방법을 알고 있다"]
        by_school = cases[0]["caseStudy"]["second"]["rows"][1]
        self.assertEqual(by_school[0], "도움을 청할 어른과 방법을 알고 있다")
        self.assertEqual(sum(int(rate[:-1]) for rate in by_school[1:]) / 2, int(awareness[1][:-1]))
        for term in ["63%포인트", "일반화 문장", "사실적 질문", "개념적 질문", "논쟁적 질문", "공동 채점"]:
            self.assertIn(term, cases[1]["output"])
        for _, reached in cases[1]["caseStudy"]["rows"]:
            students, rate = map(int, re.findall(r"\d+", reached))
            self.assertEqual(students / 2, rate)
        book = Path(__file__).resolve().parents[1] / page.get_attribute("#caseBook", "href")
        self.assertTrue(book.is_file())
