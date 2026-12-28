from datetime import datetime, timedelta

from playwright.sync_api import expect

from browser_case import BrowserCase


# Feed the browser's real MediaRecorder an isolated Web Audio stream. No microphone
# is requested, and none of the generated signal is sent to the speakers.
TEST_INPUT = """
{
  window.testInputs = [];
  window.getTestStream = async () => {
    const ctx = new AudioContext();
    const dest = ctx.createMediaStreamDestination();
    const source = ctx.createOscillator();
    source.connect(dest);
    source.start();
    await ctx.resume();
    testInputs.push({ctx,stream:dest.stream});
    return dest.stream;
  };
  Object.defineProperty(navigator, "mediaDevices", {
    value: {getUserMedia: () => getTestStream()}, configurable:true
  });
}
"""


class InterviewTests(BrowserCase):
    def setUp(self):
        super().setUp()
        self.page.add_init_script(TEST_INPUT)
        self.page.reload()

    def test_full_context_prep_shared_deadline_and_check(self):
        p = self.page
        p.clock.install()
        p.clock.pause_at(datetime.now() + timedelta(seconds=1))
        p.click('[data-write=interview]')
        expect(p.locator("#oralQuestion")).to_have_text(p.inner_text("#studyQuestion"))
        p.click("#oralOutline")
        expect(p.locator("#oralReference ol li")).to_have_text(p.locator("#studyOutline li").all_text_contents())
        expect(p.locator("#oralReference details")).to_have_count(4)  # the materials and three measures
        p.click("#oralExample")
        expect(p.locator(".oral-example")).to_have_text(p.input_value("#sourceText"))
        p.click("#oralPrepare")
        expect(p.locator(".oral-example")).to_have_count(0)
        expect(p.locator("#oralExample")).to_be_disabled()
        expect(p.locator("#oralTimer")).to_be_hidden()
        expect(p.locator("#oralNext")).to_be_hidden()
        p.fill("#oralMemo", "학교의 지원과 학생의 변화")
        p.clock.fast_forward(301000)
        expect(p.locator("#oralPhase")).to_have_text("구상 완료")
        expect(p.locator("#oralTime")).to_have_text("05:00")
        p.click("#oralTimer")
        expect(p.locator("#oralMemo")).to_have_value("학교의 지원과 학생의 변화")
        p.clock.fast_forward(150000)
        p.click("#oralNext")
        expect(p.locator("#oralQuestion")).to_have_text(p.text_content("#individualQuestion"))
        expect(p.locator("#oralTime")).to_have_text("02:30")
        expect(p.locator("#oralNext")).to_be_hidden()
        p.clock.fast_forward(151000)
        expect(p.locator("#oralTime")).to_have_text("00:00")
        expect(p.locator("#oralExample")).to_be_enabled()
        self.assertEqual(p.evaluate("testInputs.length"), 0)
        p.check("#oralDone")
        p.click("#oralClose")
        expect(p.locator("#lessonDone")).to_be_checked()
        expect(p.locator("#courseBreakdown dd").last).to_have_text("1 / 35")

    def test_record_review_seek_backup_and_delete(self):
        p = self.page
        p.click('[data-format=interview]')
        p.click("#openOral")
        p.click("#oralRecord")
        expect(p.locator("#oralPhase")).to_have_text("녹음 중")
        expect(p.locator("#oralTimer")).to_be_hidden()
        expect(p.locator("#oralOutline")).to_be_disabled()
        expect(p.locator("#oralDuration")).to_be_disabled()
        expect(p.locator("#oralTime")).not_to_have_text("05:00")
        p.click("#oralNext")
        expect(p.locator("#oralTime")).not_to_have_text("04:59")
        p.click("#oralStop")
        expect(p.locator("#oralSegments")).to_be_visible()
        self.assertFalse(p.evaluate("testInputs[0].stream.active"))
        self.assertEqual(p.evaluate("testInputs.length"), 1)
        expect(p.locator("#oralDetail")).to_contain_text("개별형")
        p.eval_on_selector("#oralAudio", "a=>a.muted=true")
        p.click("#oralSecond")
        p.wait_for_function("$('oralAudio').currentTime > .8 && !$('oralAudio').paused")
        p.click("#oralFirst")
        p.wait_for_function("$('oralAudio').currentTime < .8 && !$('oralAudio').paused")
        with p.expect_download() as dl:
            p.click("#oralDownload")
        self.assertGreater(dl.value.path().stat().st_size, 500)
        backup = p.evaluate("""async () => normalizeImportedBackup({
            topics:state.topics, recordings:await exportSentenceRecordingsForBackup()
        }).recordings""")
        self.assertEqual(len(backup), 1)
        self.assertEqual(backup[0]["oral"]["seconds"], 300)
        self.assertGreater(backup[0]["oral"]["split"], 500)
        p.click("#oralClose")
        p.click("#topicNext")
        p.click("#openOral")
        expect(p.locator("#oralCount")).to_have_text("0개")
        p.click("#oralClose")
        p.click("#topicPrev")
        p.reload()
        p.click("#openOral")
        expect(p.locator("#oralSegments")).to_be_visible()
        p.select_option("#oralDuration", "120")
        p.click("#oralRecord")
        expect(p.locator("#oralPhase")).to_have_text("녹음 중")
        expect(p.locator("#oralNext")).to_be_hidden()
        expect(p.locator("#oralTime")).not_to_have_text("02:00")
        p.click("#oralClose")
        p.wait_for_function("!testInputs[0].stream.active")
        p.click("#openOral")
        expect(p.locator("#oralTakes option")).to_have_count(2)
        expect(p.locator("#oralSegments")).to_be_hidden()
        p.once("dialog", lambda dialog: dialog.accept())
        p.click("#oralDelete")
        expect(p.locator("#oralTakes option")).to_have_count(1)
        expect(p.locator("#oralSegments")).to_be_visible()

    def test_expiry_stops_recording_and_saves(self):
        p = self.page
        p.clock.install()
        p.click('[data-write=interview]')
        p.select_option("#oralDuration", "150")
        p.click("#oralRecord")
        expect(p.locator("#oralPhase")).to_have_text("녹음 중")
        expect(p.locator("#oralTime")).not_to_have_text("02:30")
        p.clock.fast_forward(151000)
        expect(p.locator("#oralTime")).to_have_text("00:00")
        expect(p.locator("#oralDownload")).to_be_enabled()
        expect(p.locator("#oralPlayer")).to_be_visible()
        self.assertFalse(p.evaluate("testInputs[0].stream.active"))
        expect(p.locator("#oralDetail")).to_contain_text("02:30")

    def test_permission_denial_and_cancelled_request_release_input(self):
        p = self.page
        p.click('[data-write=interview]')
        p.evaluate("""() => navigator.mediaDevices.getUserMedia =
            () => Promise.reject(new DOMException("blocked","NotAllowedError"))""")
        p.click("#oralRecord")
        expect(p.locator("#oralNotice")).to_contain_text("마이크 권한")
        expect(p.locator("#oralTime")).to_have_text("05:00")
        p.evaluate("""() => navigator.mediaDevices.getUserMedia =
            () => new Promise(resolve => {window.allow = resolve})""")
        p.click("#oralRecord")
        expect(p.locator("#oralTimer")).to_be_hidden()
        p.click("#oralStop")
        p.evaluate("async () => window.allow(await getTestStream())")
        p.wait_for_function("!testInputs[0].stream.active")
        p.click("#oralTimer")
        expect(p.locator("#oralPhase")).to_have_text("답변 중")
        p.click("#oralStop")
        expect(p.locator("#oralPlayer")).to_be_hidden()

    def test_the_materials_stay_at_hand_until_the_second_question(self):
        p = self.page
        p.set_viewport_size({"width": 320, "height": 760})
        self.pick_topic("gw27-safety")
        p.click('[data-format=interview]')
        p.click("#openOral")
        sheet = p.locator("#oralReference .essay-materials")
        expect(sheet).to_contain_text("예고한 3교시에 모두 교실에서")
        expect(sheet).not_to_contain_text("조건")
        p.click("#oralOutline")
        expect(sheet).to_be_hidden()
        expect(p.locator("#oralReference")).to_contain_text("말할 순서")
        p.locator("#oralReference summary").first.click()
        expect(sheet).to_be_visible()
        p.click("#oralPrepare")
        expect(sheet).to_be_visible()
        self.assertTrue(p.evaluate("""[...document.querySelectorAll(
            '#oralLab,.oral-reading,#oralReference'
        )].every(el=>el.scrollWidth<=el.clientWidth)"""))
        p.click("#oralPrepare")
        p.click("#oralTimer")
        p.click("#oralNext")
        expect(sheet).to_have_count(0)

    def test_extra_question_and_mobile(self):
        p = self.page
        p.set_viewport_size({"width": 320, "height": 760})
        self.pick_topic("gw27-small:interview-extra")
        p.click("#openOral")
        expect(p.locator("#oralTitle")).to_have_text("작은학교와 강원 학생의 핵심역량")
        expect(p.locator("#oralPassage")).to_contain_text("편도 50분")
        expect(p.locator("#oralMark")).to_be_hidden()
        p.click("#oralOutline")
        expect(p.locator("#oralReference details")).to_contain_text("핵심역량")
        p.click("#oralPrepare")
        p.click("#oralPrepare")
        p.click("#oralTimer")
        p.click("#oralNext")
        expect(p.locator("#oralPassage")).to_be_empty()
        expect(p.locator("#oralQuestion")).to_contain_text("학생 수")
        self.assertTrue(p.evaluate("""[...document.querySelectorAll(
            '#oralLab,.oral-head,.oral-tabs,.oral-reading,.oral-controls'
        )].every(el=>el.scrollWidth<=el.clientWidth)"""))
