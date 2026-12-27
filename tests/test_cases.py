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
        # One topic has the two linked materials and conditions of the daily lessons, the other a sheet of its own.
        for name, linked, rows, asked, total, text in [
            ("sel", True, 9, 5, "99,800", "도움 요청 경로 확인"),
            ("concept", False, 6, 6, "3,000", "전이 과제 설계"),
        ]:
            self.pick_topic(f"gw27-{name}")
            for tab in ("core", "plan"):
                page.click(f"#studyFormats [data-format={tab}]")
                expect(page.locator("#caseBook")).to_be_visible()
                expect(page.locator("#studyGoal")).to_contain_text("추가 모의문항")
                expect(page.locator("#caseSources")).to_be_visible(visible=tab == "plan" or not linked)
            expect(page.locator("#lessonMark")).to_be_hidden()
            expect(page.locator(f"#caseSources {lines}")).to_have_count(rows)
            expect(page.locator("#caseSources .case-analysis li").first).to_be_hidden()
            expect(page.locator("#caseSources .case-voices li")).to_have_count(3)
            expect(page.locator("#caseSources .case-conditions li")).to_have_count(asked)
            expect(page.locator("#planCosts tfoot td").first).to_have_text(total)
            expect(page.locator("#planPageCount")).to_contain_text("4 / 4쪽")
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            page.click("#openWriter")
            expect(page.locator("#wrMark")).to_be_hidden()
            expect(page.locator(f"#wrReference {lines}")).to_have_count(rows)
            expect(page.locator("#wrReference .case-analysis")).to_have_count(0)
            expect(page.locator("#wrReference .case-conditions li")).to_have_count(asked)
            expect(page.locator("#wrReference h3")).to_have_count(1)
            self.assertTrue(page.evaluate("$('wrReference').scrollWidth <= $('wrReference').clientWidth"))
            page.fill('#wrBody [data-field="2"]', text)
            page.click("#wrOutlineTab")
            expect(page.locator("#wrReference .case-analysis input")).to_have_count(4)
            page.click("#wrClose")
            page.click("[data-format=essay]")
            expect(page.locator("#caseSources .case-conditions li")).to_have_count(3 if linked else 0)
            page.click("#openWriter")
            expect(page.locator(f"#wrReference {lines}")).to_have_count(rows)
            expect(page.locator("#wrReference .case-conditions li")).to_have_count(3 if linked else 0)
            page.click("#wrClose")
            page.click("[data-format=interview]")
            page.click("#openOral")
            expect(page.locator("#oralMark")).to_be_hidden()
            sheet = page.locator("#oralReference" if linked else "#oralPassage")
            expect(sheet.locator(lines)).to_have_count(rows)
            expect(page.locator("#oralLab .case-materials")).to_have_count(1)
            page.click("#oralTimer")
            expect(sheet.locator(lines)).to_have_count(rows)
            page.click("#oralNext")
            expect(page.locator("#oralLab table")).to_have_count(0)
            page.click("#oralClose")
        page.reload()
        self.pick_topic("gw27-sel")
        page.click("#studyFormats [data-format=plan]")
        page.click("#openWriter")
        expect(page.locator('#wrBody [data-field="2"]')).to_have_value("도움 요청 경로 확인")
        page.click("#wrClose")
        self.pick_topic("gw27-mind")
        expect(page.locator("#caseSources .case-conditions li")).to_have_count(5)
        expect(page.locator("#caseSources .case-analysis")).to_have_count(0)
        expect(page.locator("#caseBook")).to_be_hidden()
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
        for c, budget in zip(cases, [99800, 3000]):
            answer = c["output"]
            self.assertNotRegex(answer, r"undefined|[Ⅰ-ⅿa-zA-Z○●□■※①-⑳㉠-㉻|]")
            self.assertEqual(len(re.findall(r"^\d+\. ", answer, re.M)), 9)
            self.assertEqual(sum(row[2]*row[3]*row[5] for row in c["plan"]["costs"]), budget)
            self.assertIn("총액  " + format(budget, ","), answer)
            self.assertTrue(1650 <= len(c["essay"]) <= 1750)
            self.assertTrue(550 <= len(c["interview"]) <= 650)
            self.assertEqual(len(c["essayCases"]), 2)
            self.assert_essay_frame(c["essay"], c["essayOutline"])
            for case in c["essayCases"]:
                self.assertIn(case["problem"] + " " + case["response"], c["essay"])
            # No case falls back on the general wording of the plan form.
            self.assertNotRegex(answer, "대상 선정 절차|관내 희망교|권역별 나눔의 날|퍼센트")
            for wording in c["plan"]["wording"].values():
                for line in [wording] if isinstance(wording, str) else wording:
                    self.assertIn(line, answer)
            # A listed earlier edition must differ from the current answer, or its saved copy would reset on every visit.
            self.assertTrue(c["editions"])
            for earlier, current in c["editions"]:
                self.assertNotEqual(earlier, current)
        # The topic rewritten to the form of the daily lessons keeps to their rules.
        sel, concept = cases
        lines = [line for line in sel["answer"].split("\n") if line]
        for line in lines:
            self.assertRegex(line, r"^[가-힣 ]{2,7}: .+다\.$")
        self.assertEqual(page.evaluate("splitSourceTextIntoSentences", sel["answer"]), lines)
        self.assertTrue(all(meaning.endswith("다.") for _, meaning in sel["terms"]))
        plan, survey = sel["essayMaterials"]
        self.assertTrue(plan["fromPlan"])
        self.assertEqual(sel["essayConditions"][1:], ["추진 과정에서 예상되는 어려움 두 가지와 대안을 포함할 것", "공백 포함 1,700자 안팎으로 쓸 것"])
        self.assertIn("자료 1과 자료 2", sel["interviewQuestion"])
        self.assertEqual(len(sel["interviewCases"]), 3)
        # Every rate is a whole number of the pupils asked in its group: 20 schools and 10 schools of 20 pupils.
        for _, *rates in survey["rows"]:
            for rate, asked in zip(rates, [400, 200]):
                self.assertEqual(int(rate[:-1]) * asked % 100, 0)
        # The plan sets its targets from the figures of the survey.
        figures = {row[0]: row[1] for row in survey["rows"]}
        indicator = sel["plan"]["indicator"]
        self.assertIn(figures["마음을 가라앉히는 방법을 실제로 써 보았다"] + "에서", indicator)
        self.assertIn(figures["힘들 때 도움을 청할 어른이 학교에 있다"] + "에서", indicator)
        self.assertEqual(len(concept["interviewCases"]), 2)
        self.assertIn("(미달 시 조치)", concept["output"])
        self.assertNotIn("차년도 반영", concept["output"])
        for term in ["63%포인트", "일반화 문장", "사실적 질문", "개념적 질문", "논쟁적 질문", "공동 채점"]:
            self.assertIn(term, concept["output"])
        for _, reached in concept["caseStudy"]["rows"]:
            students, rate = map(int, re.findall(r"\d+", reached))
            self.assertEqual(students / 2, rate)
        book = Path(__file__).resolve().parents[1] / page.get_attribute("#caseBook", "href")
        self.assertTrue(book.is_file())
