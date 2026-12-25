from pathlib import Path
import re

from playwright.sync_api import expect

from browser_case import BrowserCase


class CaseTests(BrowserCase):
    def test_practice_cases_stay_outside_daily_progress_and_keep_separate_drafts(self):
        page = self.page
        page.set_viewport_size({"width": 320, "height": 800})
        expect(page.locator("#caseLinks button")).to_have_count(2)
        page.click("#courseToday")
        page.check("#wrDone")
        page.click("#wrClose")
        for name, rows, amount, text in [
            ("sel", 5, "4,000", "도움 요청 경로 확인"),
            ("concept", 4, "3,000", "전이 과제 설계"),
        ]:
            page.click(f'#caseLinks [data-topic="gw27-{name}"]')
            expect(page.locator("#studyFormats [data-format=plan]")).to_have_attribute("aria-pressed", "true")
            expect(page.locator("#lessonMark")).to_be_hidden()
            expect(page.locator("#caseSources tbody tr")).to_have_count(rows)
            expect(page.locator("#caseSources .case-analysis li").first).to_be_hidden()
            expect(page.locator("#planCondition")).to_contain_text(amount)
            expect(page.locator("#planCosts tfoot td").first).to_have_text(amount)
            expect(page.locator("#planPageCount")).to_contain_text("4 / 4쪽")
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            page.click("#openWriter")
            expect(page.locator("#wrMark")).to_be_hidden()
            expect(page.locator("#wrReference tbody tr")).to_have_count(rows)
            expect(page.locator("#wrReference .case-analysis")).to_have_count(0)
            self.assertTrue(page.evaluate("$('wrReference').scrollWidth <= $('wrReference').clientWidth"))
            page.fill('#wrBody [data-field="2"]', text)
            page.click("#wrOutlineTab")
            expect(page.locator("#wrReference .case-analysis input")).to_have_count(4)
            page.click("#wrClose")
            page.click("[data-format=essay]")
            page.click("#openWriter")
            expect(page.locator("#wrReference tbody tr")).to_have_count(rows)
            page.click("#wrClose")
            page.click("[data-format=interview]")
            page.click("#openOral")
            expect(page.locator("#oralMark")).to_be_hidden()
            expect(page.locator("#oralPassage tbody tr")).to_have_count(rows)
            page.click("#oralTimer")
            expect(page.locator("#oralPassage tbody tr")).to_have_count(rows)
            page.click("#oralNext")
            expect(page.locator("#oralPassage table")).to_have_count(0)
            page.click("#oralClose")
        page.reload()
        page.click('#caseLinks [data-topic="gw27-sel"]')
        page.click("#openWriter")
        expect(page.locator('#wrBody [data-field="2"]')).to_have_value("도움 요청 경로 확인")
        page.click("#wrClose")
        page.select_option("#studyTopic", "gw27-mind")
        expect(page.locator("#caseSources")).to_be_hidden()
        expect(page.locator("#planCaseA")).to_be_visible()
        expect(page.locator("#lessonMark")).to_be_visible()
        expect(page.locator("#courseTotal")).to_have_text("0 / 35일 완료 · 1 / 105개")
        page.click("#openSchedule")
        expect(page.locator("#scheduleRows tr")).to_have_count(35)

    def test_data_and_answers(self):
        page = self.page
        cases = page.evaluate("""() => dataCases.map(c => ({
            ...c, output:lessonById.get(c.id+':plan').answer, costs:practiceCosts(c.id)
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
        self.assertIn("19퍼센트포인트", cases[0]["output"])
        self.assertIn("비공개", cases[0]["output"])
        for term in ["63퍼센트포인트", "일반화 문장", "사실적 질문", "개념적 질문", "논쟁적 질문", "공동 채점"]:
            self.assertIn(term, cases[1]["output"])
        for _, students, rate in cases[1]["caseStudy"]["rows"]:
            self.assertEqual(int(students[:-1]) / 2, int(rate[:-1]))
        book = Path(__file__).resolve().parents[1] / page.get_attribute("#caseBook", "href")
        self.assertTrue(book.is_file())
