from playwright.sync_api import expect

from browser_case import BrowserCase


class PracticeTests(BrowserCase):
    def start_practice(self, *sentences):
        self.page.locator("#sourceText").fill("\n".join(sentences))
        self.page.locator("#startButton").click()
        expect(self.page.locator("#progressPosition")).to_have_text(f"1 / {len(sentences)}")

    def resume_practice(self):
        self.page.locator("#topicManageButton").click()
        self.page.reload()
        start = self.page.locator("#startButton")
        expect(start).to_have_text("문장별 이어하기")
        start.click()
        expect(self.page.locator("#sentenceActionRow")).not_to_have_attribute("hidden", "")

    def test_correcting_repeated_mistakes_clears_the_retry_queue(self):
        page = self.page
        sentence = "생각을 글로 표현해 봅시다."
        self.start_practice(sentence)
        for _ in range(2):
            page.locator("#memorizeBtn").click()
            page.locator("#userInput").fill("X")
            page.locator("#checkButton").click()
            expect(page.locator("#progressDone")).to_have_text("0 / 1")
            page.locator("#retryButton").click()
        page.locator("#sourceTrigger").click()
        expect(page.locator("#sourceModalRetry")).to_have_text("1")
        page.locator("#sourceModalClose").click()

        page.locator("#memorizeBtn").click()
        page.locator("#userInput").fill(sentence)
        page.locator("#userInput").press("Enter")
        expect(page.locator("#progressDone")).to_have_text("1 / 1")
        page.locator("#nextButton").click()
        expect(page.locator("#celebrationOverlay")).to_be_visible()
        expect(page.locator("#celebrationStats")).to_contain_text("33%")
        expect(page.locator("#celebrationStats")).not_to_contain_text("빈칸 정답률")

    def test_skipping_does_not_award_a_pass(self):
        page = self.page
        self.start_practice("어떤 질문이 있을까요?", "근거를 찾아봅시다.")
        page.click("#skipSentenceButton")
        expect(page.locator("#progressDone")).to_have_text("0 / 2")
        page.click("#memorizeBtn")
        page.fill("#userInput", "근거를 찾아봅시다")
        page.click("#checkButton")
        page.click("#nextButton")
        expect(page.locator("#celebrationSummary")).to_have_text("총 2문장 중 1문장을 통과했습니다.")

    def test_cloze_restores_draft_and_review_without_recounting(self):
        page = self.page
        self.start_practice("자유는 책임과 함께 자랍니다.")
        tokens = page.locator("#targetSentence .sentence-token")
        tokens.nth(0).click()
        tokens.nth(1).click()
        page.locator("#stageToggleButton").click()
        page.locator("#memorizeBtn").click()
        blanks = page.locator(".cloze-input")
        expect(blanks).to_have_count(2)
        blanks.first.fill("자유")
        self.resume_practice()
        expect(blanks.first).to_have_value("자유")
        blanks.last.fill("오답")
        page.locator("#checkButton").click()
        expect(page.locator("#feedbackTitle")).to_contain_text("1/2")

        self.resume_practice()
        expect(blanks.last).to_be_disabled()
        expect(page.locator("#nextButton")).to_be_enabled()
        expect(page.locator("#progressDone")).to_have_text("0 / 1")
        page.locator("#retryButton").click()
        blanks.last.fill("책임")
        page.locator("#checkButton").click()
        expect(page.locator("#progressDone")).to_have_text("1 / 1")
        page.locator("#nextButton").click()
        stats = page.locator("#celebrationStats")
        expect(stats).to_contain_text("빈칸 정답률")
        expect(stats).to_contain_text("75%")
        expect(stats).not_to_contain_text("평균 유사도")

    def test_deleting_first_duplicate_keeps_second_mark_and_current_draft(self):
        page = self.page
        repeated = "새로운 질문을 만들어 볼까요?"
        last = "근거를 정리해 봅시다."
        self.start_practice(repeated, repeated, last)
        page.locator("#memorizeBtn").click()
        for index in range(2):
            page.locator("#userInput").fill(repeated)
            page.locator("#checkButton").click()
            if index == 1:
                page.locator("#difficultyToggleButton").click()
            page.locator("#nextButton").click()
        page.locator("#userInput").fill("근거를")
        page.locator("#sourceTrigger").click()
        page.locator('[data-modal-action="delete"][data-modal-index="0"]').click()
        page.locator("#sourceModalSave").click()

        expect(page.locator("#progressPosition")).to_have_text("2 / 2")
        expect(page.locator("#progressDone")).to_have_text("1 / 2")
        expect(page.locator("#userInput")).to_have_value("근거를")
        page.locator("#historyToggleButton").click()
        expect(page.locator('[data-history-hard="1"]')).to_have_attribute("aria-pressed", "true")
        page.locator("#userInput").fill(last)
        page.locator("#checkButton").click()
        expect(page.locator("#difficultyToggleButton")).to_have_attribute("aria-pressed", "false")
        expect(page.locator("#progressDone")).to_have_text("2 / 2")
