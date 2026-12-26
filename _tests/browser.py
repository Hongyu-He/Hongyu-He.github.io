"""Offline UI checks with local Chrome. Run with conda run -n ai4med python _tests/browser.py."""
from pathlib import Path
import unittest

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]


class BrowserTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        driver = sync_playwright().start()
        cls.addClassCleanup(driver.stop)
        cls.browser = driver.chromium.launch(channel="chrome")
        cls.addClassCleanup(cls.browser.close)

    def open_page(self, filename, **options):
        page = self.browser.new_page(offline=True, **options)
        self.addCleanup(page.close)
        page.set_default_timeout(2500)
        page.goto((ROOT / filename).as_uri())
        return page

    def test_keyboard_smoothing_and_reset(self):
        home = self.open_page("index.html")
        slider = home.get_by_role("slider", name="Smoothing")
        canvas = home.locator("canvas")
        original = canvas.evaluate("el => el.toDataURL()")
        initial_value = slider.input_value()
        slider.press("End")
        self.assertNotEqual(canvas.evaluate("el => el.toDataURL()"), original)
        self.assertEqual(home.locator("output").inner_text(), "Blends in")
        home.get_by_role("button", name="Reset smoothing").click()
        self.assertEqual(slider.input_value(), initial_value)
        self.assertEqual(home.locator("output").inner_text(), "Small peak")
        self.assertEqual(canvas.evaluate("el => el.toDataURL()"), original)

    def test_search_across_fields_and_clear(self):
        archive = self.open_page("publications.html")
        search = archive.get_by_role("searchbox")
        results = archive.locator(".pub:visible")
        count = results.count()
        search.fill("Hongyu supermask")
        self.assertEqual(results.count(), 1)
        self.assertIn("SuperMask", results.inner_text())
        search.fill("no such title")
        self.assertEqual(results.count(), 0)
        self.assertIn("No matches", archive.locator("output").inner_text())
        search.fill("")
        self.assertEqual(results.count(), count)
        self.assertTrue(archive.get_by_role("navigation", name="Jump to year").is_visible())

    def test_publications_and_questions_work_without_javascript(self):
        archive = self.open_page("publications.html", java_script_enabled=False)
        self.assertFalse(archive.locator('input[type="search"]').is_visible())
        self.assertTrue(archive.locator("#supermask").is_visible())
        home = self.open_page("index.html", java_script_enabled=False)
        home.get_by_role("link", name="AI scientists", exact=False).click()
        self.assertTrue(home.url.endswith("research.html#questions"))

    def test_mobile_pages_fit_a_narrow_screen(self):
        for filename in ROOT.glob("*.html"):
            with self.subTest(page=filename.name):
                page = self.open_page(filename, viewport={"width": 320, "height": 720})
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))


if __name__ == "__main__":
    unittest.main()
