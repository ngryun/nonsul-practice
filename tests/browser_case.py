"""Run with python -m unittest discover -s tests after installing Playwright and Chromium."""

import os
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright


class BrowserCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        playwright = sync_playwright().start()
        cls.addClassCleanup(playwright.stop)
        cls.browser = getattr(playwright, os.getenv("BROWSER", "chromium")).launch()
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        context = self.browser.new_context(reduced_motion="reduce")
        self.addCleanup(context.close)
        self.page = context.new_page()
        self.page.set_default_timeout(4000)
        self.errors = []
        self.page.on("pageerror", lambda error: self.errors.append(error))
        self.page.route("https://**/*", lambda route: route.abort())
        self.page.goto((Path(__file__).resolve().parents[1] / "index.html").as_uri())

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def pick_topic(self, topic):
        """Choose a topic the way the screen offers it: the list on wide screens, the select on narrow ones."""
        select = self.page.locator("#studyTopic")
        if select.is_visible():
            select.select_option(topic)
        else:
            self.page.click(f'#topicList [data-topic="{topic}"]')

    def assert_essay_frame(self, essay, outline):
        """Introduction, three or four claims from '첫째', and a conclusion that turns the topic from A to B."""
        opening, *points, closing = essay.split("\n\n")
        self.assertIn("‘모두가 빛나는 강원교육’", opening)
        self.assertRegex(opening, r"이에 본 논고에서는 .*논하고자 한다\.$")
        self.assertIn(len(points), (3, 4))
        orders = ["첫째", "둘째", "셋째", "넷째"][:len(points)]
        for order, point in zip(orders, points):
            self.assertRegex(point, rf"^{order}, [^.]*야 한다\. ")
        self.assertRegex(closing, r"핵심은 .*데 있지 않다\. .*데 있다\. .*’[이가] 아니라 ‘.*전환할 때, ")
        self.assertEqual([line.split(maxsplit=1)[0] for line in outline], ["서론:", *(f"{order}," for order in orders), "결론:"])
