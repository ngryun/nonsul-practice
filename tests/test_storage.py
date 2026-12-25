import json

from playwright.sync_api import expect

from browser_case import BrowserCase


class StorageTests(BrowserCase):
    def setUp(self):
        super().setUp()
        self.source = self.page.locator("#sourceText")
        self.feedback = self.page.locator("#sourceFeedback")
        self.source.fill("기존 답안입니다.")
        self.page.evaluate("""() => writeSentenceRecording({
            storageKey: 'old', blob: new Blob(['voice'], {type: 'audio/webm;codecs=opus'})
        })""")
        self.dialogs = []
        self.page.on("dialog", self.confirm)
        self.topic = {"id": "new", "sourceText": "백업 자료입니다."}

    def confirm(self, dialog):
        self.dialogs.append(dialog.message)
        dialog.accept()

    def load_backup(self, data):
        self.page.locator("#backupFileInput").set_input_files({
            "name": "backup.json", "mimeType": "application/json",
            "buffer": json.dumps(data).encode(),
        })
        expect(self.page.locator("#importBackupButton")).to_be_enabled()
        expect(self.feedback).to_be_visible()

    def recordings(self):
        return self.page.evaluate("""async () => Promise.all((await listAllSentenceRecordings())
            .map(async r => [r.storageKey, await r.blob.text()]))""")

    def check_original(self):
        expect(self.feedback).to_contain_text("불러오지 못했습니다")
        expect(self.source).to_have_value("기존 답안입니다.")
        self.page.reload()
        expect(self.source).to_have_value("기존 답안입니다.")
        self.assertEqual(self.recordings(), [["old", "voice"]])

    def test_invalid_files_do_not_prompt_or_erase_data(self):
        audio = {"storageKey": "bad", "dataUrl": "data:audio/webm;base64,%%%"}
        for payload in ({}, {"topics": []}, {"topics": [{}]}, {"topics": [self.topic, self.topic]},
                        {"topics": [self.topic], "version": 99},
                        {"topics": [self.topic], "recordings": [audio]}):
            with self.subTest(payload=payload):
                self.load_backup(payload)
                self.check_original()
        self.assertEqual(self.dialogs, [])

    def test_export_and_restore_recordings_and_session(self):
        page = self.page
        page.click("#startButton")
        page.click("#memorizeBtn")
        page.fill("#userInput", "작성 중")
        page.click("#topicManageButton")
        with page.expect_download() as download:
            page.click("#exportBackupButton")
        payload = json.loads(download.value.path().read_bytes())
        self.assertEqual(len(payload["recordings"]), 1)
        self.load_backup({"topics": [self.topic], "recordings": []})
        self.assertEqual(self.recordings(), [])
        self.load_backup(payload)
        expect(self.feedback).to_contain_text("녹음 1개")
        page.reload()
        self.assertEqual(self.recordings(), [["old", "voice"]])
        expect(page.locator("#startButton")).to_have_text("문장별 이어하기")
        page.click("#startButton")
        expect(page.locator("#userInput")).to_have_value("작성 중")

    def test_legacy_backup_keeps_recordings(self):
        self.load_backup({"topicLibrary": {"topics": [self.topic]}})
        expect(self.source).to_have_value(self.topic["sourceText"])
        self.assertIn("유지", self.dialogs[0])
        self.assertEqual(self.recordings(), [["old", "voice"]])

    def test_unreadable_recordings_export_a_labelled_partial_backup(self):
        self.page.evaluate("""() => {
            window.listAllSentenceRecordings = () => Promise.reject(new Error('Unavailable'));
        }""")
        with self.page.expect_download() as download:
            self.page.click("#exportBackupButton")
        self.assertIn("without-audio", download.value.suggested_filename)
        payload = json.loads(download.value.path().read_bytes())
        self.assertNotIn("recordings", payload)
        self.assertEqual(payload["topics"][0]["sourceText"], "기존 답안입니다.")
        expect(self.feedback).to_contain_text("녹음이 빠진 백업")

    def test_unreadable_library_is_not_overwritten_on_load_or_input(self):
        self.page.evaluate("localStorage.setItem(TOPIC_LIBRARY_KEY, 'broken')")
        self.page.reload()
        expect(self.page.locator("#storageWarning")).to_be_visible()
        self.source.fill("새 자료")
        self.assertEqual(self.page.evaluate("localStorage.getItem(TOPIC_LIBRARY_KEY)"), "broken")

    def test_quota_failure_rolls_back_topics_and_audio(self):
        self.page.evaluate("""() => {
            const save = Storage.prototype.setItem;
            Storage.prototype.setItem = function(key, value) {
                if (key === HEATMAP_KEY) throw new DOMException("Full", "QuotaExceededError");
                save.call(this, key, value);
            };
        }""")
        self.load_backup({"topics": [self.topic], "recordings": [], "heatmap": {}})
        self.check_original()

    def test_recording_write_failure_rolls_back_clear(self):
        self.page.evaluate("""() => {
            IDBObjectStore.prototype.put = () => { throw new Error("Write failed"); };
        }""")
        audio = {"storageKey": "new", "dataUrl": "data:audio/webm;base64,YWJj"}
        self.load_backup({"topics": [self.topic], "recordings": [audio]})
        self.check_original()

    def test_save_warning_and_recovery(self):
        self.page.evaluate("""() => {
            window.save = Storage.prototype.setItem;
            Storage.prototype.setItem = () => { throw new DOMException("Full", "QuotaExceededError"); };
        }""")
        self.source.fill("바뀐 답안입니다.")
        warning = self.page.locator("#storageWarning")
        expect(warning).to_be_visible()
        self.page.click("#saveTopicButton")
        expect(self.feedback).to_contain_text("저장하지 못했습니다")
        self.page.evaluate("() => { Storage.prototype.setItem = window.save; }")
        self.page.click("#saveTopicButton")
        expect(warning).to_be_hidden()
        expect(self.feedback).to_contain_text("저장 완료")
        self.page.reload()
        expect(self.source).to_have_value("바뀐 답안입니다.")
