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
