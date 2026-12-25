import json
from datetime import datetime, timedelta
from pathlib import Path

from playwright.sync_api import expect

from browser_case import BrowserCase


class ScheduleTests(BrowserCase):
    def test_topic_pdf_links_include_the_two_intro_pages(self):
        p = self.page
        book = Path(__file__).resolve().parents[1] / "study-2027.pdf"
        self.assertTrue(book.is_file())
        p.click("#openSchedule")
        links = p.locator("#scheduleRows a.course-pdf")
        targets = links.evaluate_all("links => links.map(a => [a.href, a.textContent, a.target])")
        self.assertEqual(targets, [
            [f"{book.as_uri()}#page={start + 2}", f"PDF {start}~{start + 5}쪽", "_blank"]
            for start in range(1, 211, 6)
        ])
        p.select_option("#scheduleWeek", "5")
        row = p.locator("#scheduleRows tr:visible").last
        for checkbox in row.locator("input").all():
            checkbox.check()
        expect(row.locator("button small")).to_have_text("완료 · 복습")
        expect(row.locator("a")).to_have_attribute("href", "study-2027.pdf#page=207")
        expect(row.locator("a")).to_have_accessible_name(
            "35일차 작은학교와 강원온마을유학 · 통합 PDF 205~210쪽 (파일 207쪽부터, 새 탭)")

    def test_calendar_pdf_order_week_navigation_and_date_change(self):
        p = self.page
        p.set_viewport_size({"width": 320, "height": 740})
        expect(p.locator("#courseWhen")).to_contain_text("오늘 · 1일차")
        expect(p.locator("#lessonMark")).to_be_hidden()
        p.click("#openSchedule")
        rows = p.locator("#scheduleRows tr")
        expect(rows).to_have_count(35)
        expect(p.locator("#scheduleRows input")).to_have_count(105)
        self.assertEqual(p.locator("#scheduleRows button span").all_text_contents(),
                         p.evaluate("lessons.map(l => l.title)"))
        expect(rows.first).to_have_attribute("aria-current", "date")
        expect(rows.first).to_contain_text("1~6쪽")
        expect(rows.last).to_contain_text("205~210쪽")
        p.check('input[value="gw27-basic:interview"]')
        p.fill("#scheduleStart", "2028-02-27")
        expect(rows.nth(2)).to_contain_text("2/29(화)")
        expect(p.locator("#scheduleEnd")).to_have_text("종료 2028. 4. 1.")
        expect(p.locator('input[value="gw27-basic:interview"]')).to_be_checked()
        p.select_option("#scheduleWeek", "5")
        expect(p.locator("#scheduleRows tr:visible")).to_have_count(7)
        self.assertTrue(p.evaluate("""() => ["scheduleDialog","scheduleList"].every(id =>
            $(id).scrollWidth <= $(id).clientWidth + 1)"""))
        p.click("#scheduleNext")
        expect(p.locator("#scheduleWeek")).to_have_value("0")
        expect(rows.first.locator("button")).to_be_focused()
        p.keyboard.press("Escape")
        p.reload()
        p.click("#openSchedule")
        expect(p.locator("#scheduleStart")).to_have_value("2028-02-27")
        expect(p.locator('input[value="gw27-basic:interview"]')).to_be_checked()
        self.assertEqual(p.evaluate("state.topics.length"), 1)

    def test_three_separate_checks_and_next_answer_across_views(self):
        p = self.page
        p.click("#courseToday")
        expect(p.locator("#wrEssay")).to_be_visible()
        expect(p.locator('[data-format="essay"]')).to_have_attribute("aria-pressed", "true")
        expect(p.locator("#lessonDone")).not_to_be_checked()
        p.check("#wrDone")
        p.click("#wrClose")
        expect(p.locator("#lessonDone")).to_be_checked()
        expect(p.locator("#coursePercent")).to_have_text("1%")
        expect(p.locator("#courseBreakdown dd")).to_have_text(["1 / 35", "0 / 35", "0 / 35"])
        expect(p.locator("#courseAction")).to_have_text("기획 · 한글 실전 연습")
        p.click("#courseToday")
        expect(p.locator("#wrNav button")).to_have_count(4)
        expect(p.locator("#wrDone")).not_to_be_checked()
        p.click("#wrClose")
        expect(p.locator("#planPanel")).to_be_visible()
        p.click("#planWrite")
        p.fill("#planDraft", "나의 기획 초안")
        p.check("#lessonDone")
        expect(p.locator("#courseAction")).to_have_text("면접 실전 연습")
        p.click("#courseToday")
        expect(p.locator("#paperLab")).to_be_hidden()
        expect(p.locator("#oralLab")).to_be_visible()
        expect(p.locator("#oralDone")).not_to_be_checked()
        p.click("#oralClose")
        expect(p.locator("#interviewTime")).to_be_visible()
        expect(p.locator("#courseTotal")).to_have_text("0 / 35일 완료 · 2 / 105개")
        p.click("#startButton")
        p.check("#practiceDone")
        p.select_option("#practiceTopicSelect", "gw27-basic:interview")
        expect(p.locator("#practiceDone")).not_to_be_checked()
        p.click("#topicManageButton")
        expect(p.locator("#courseTotal")).to_have_text("1 / 35일 완료 · 3 / 105개")
        p.reload()
        p.click("#openSchedule")
        expect(p.locator("#scheduleRows tr:first-child input:checked")).to_have_count(3)
        expect(p.locator("#scheduleCounts strong")).to_have_text(["1 / 35"] * 3)
        p.uncheck('input[value="gw27-overview:plan"]')
        expect(p.locator("#scheduleDays")).to_have_text("0 / 35일 완료")
        p.click("#scheduleRows tr:first-child button")
        expect(p.locator("#lessonDone")).not_to_be_checked()
        p.click("#planWrite")
        expect(p.locator("#planDraft")).to_have_value("나의 기획 초안")
        p.click("#personalMode")
        expect(p.locator("#openSchedule")).to_be_hidden()
        expect(p.locator("#practiceMark")).to_be_hidden()
        p.click("#studyMode")
        expect(p.locator("#courseTotal")).to_have_text("0 / 35일 완료 · 2 / 105개")

    def test_date_rollover_start_before_and_after_the_course(self):
        p = self.page
        p.clock.install()
        p.clock.pause_at(datetime.now() + timedelta(seconds=1))
        p.reload()
        p.click("#openSchedule")
        p.fill("#scheduleStart", "2090-12-30")
        expect(p.locator("#scheduleToday")).to_be_disabled()
        expect(p.locator("#scheduleEnd")).to_have_text("종료 2091. 2. 2.")
        expect(p.locator("#courseWhen")).to_contain_text("시작 전")
        p.fill("#scheduleStart", p.evaluate("localStudyDate()"))
        p.clock.fast_forward(24 * 60 * 60 * 1000)
        expect(p.locator("#courseWhen")).to_have_text("오늘 · 2일차")
        expect(p.locator('[aria-current="date"]')).to_contain_text("문해력")
        p.select_option("#scheduleWeek", "4")
        p.click("#scheduleToday")
        expect(p.locator('[aria-current="date"] button')).to_be_focused()
        p.fill("#scheduleStart", "2020-01-01")
        expect(p.locator("#scheduleToday")).to_be_disabled()
        p.click("#closeSchedule")
        expect(p.locator("#courseWhen")).to_have_text("미완료 · 1일차")
        p.select_option("#studyPolicy", "5")
        p.click("#courseToday")
        expect(p.locator("#studyPolicy")).to_have_value("")
        expect(p.locator("#studyTopic")).to_have_value("gw27-overview")

    def test_completion_and_storage_failure(self):
        p = self.page
        p.click("#openSchedule")
        p.evaluate("""() => {
            for(const box of document.querySelectorAll("#scheduleRows input")) box.click();
        }""")
        expect(p.locator("#scheduleDays")).to_have_text("35 / 35일 완료")
        expect(p.locator("#scheduleNext")).to_be_disabled()
        expect(p.locator("#scheduleCounts strong")).to_have_text(["35 / 35"] * 3)
        p.reload()
        expect(p.locator("#courseTotal")).to_have_text("35 / 35일 완료 · 105 / 105개")
        expect(p.locator("#coursePercent")).to_have_text("100%")
        expect(p.locator("#courseBreakdown dd")).to_have_text(["35 / 35"] * 3)
        p.click("#openSchedule")
        p.evaluate("""() => {
            const write = Storage.prototype.setItem;
            Storage.prototype.setItem = function(key, value) {
                if(key === SCHEDULE_KEY) throw new Error("storage full");
                write.call(this, key, value);
            };
        }""")
        p.click('input[value="gw27-overview:essay"]')
        expect(p.locator("#scheduleWarning")).to_be_visible()
        expect(p.locator('input[value="gw27-overview:essay"]')).to_be_checked()
        p.reload()
        expect(p.locator("#courseWhen")).to_contain_text("전체 완료")

    def test_schedule_backup_and_legacy_import(self):
        p = self.page
        p.click("#openSchedule")
        p.fill("#scheduleStart", "2027-05-12")
        p.check('input[value="gw27-basic:interview"]')
        p.click("#closeSchedule")
        with p.expect_download() as download:
            p.click("#exportBackupButton")
        backup = json.loads(download.value.path().read_bytes())
        self.assertEqual(backup["studySchedule"], {
            "start": "2027-05-12", "completed": ["gw27-basic:interview"]
        })
        p.click("#openSchedule")
        p.fill("#scheduleStart", "2027-06-04")
        p.uncheck('input[value="gw27-basic:interview"]')
        p.click("#closeSchedule")

        def restore(data):
            p.once("dialog", lambda dialog: dialog.accept())
            p.locator("#backupFileInput").set_input_files({
                "name": "schedule.json", "mimeType": "application/json",
                "buffer": json.dumps(data).encode(),
            })
            expect(p.locator("#importBackupButton")).to_be_enabled()
            expect(p.locator("#sourceFeedback")).to_contain_text("백업을 불러왔습니다")

        restore(backup)
        expect(p.locator("#courseTotal")).to_contain_text("1 / 105개")
        restore({"topics": backup["topics"]})
        p.reload()
        p.click("#openSchedule")
        expect(p.locator("#scheduleStart")).to_have_value("2027-05-12")
        expect(p.locator('input[value="gw27-basic:interview"]')).to_be_checked()
