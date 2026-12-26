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

    def test_shows_the_original_photo_and_returns_to_the_drawing(self):
        home = self.open_page("index.html", java_script_enabled=False)
        portrait = home.get_by_role("switch", name="Show original photograph")
        photo = home.get_by_role("img", name="Photograph of Hongyu He")
        sketch = home.get_by_role("img", name="A sketch of Hongyu He", exact=False)
        self.assertEqual(sketch.get_attribute("src"), "assets/ink/desk.webp")
        self.assertTrue(sketch.is_visible())
        self.assertFalse(photo.is_visible())
        portrait.press("Space")
        self.assertTrue(photo.is_visible())
        self.assertFalse(sketch.is_visible())
        portrait.press("Space")
        self.assertFalse(photo.is_visible())

    def test_night_mode_changes_the_page_and_keeps_research_accessible(self):
        home = self.open_page("index.html", java_script_enabled=False)
        paper = home.locator("body")
        initial = paper.evaluate("el => getComputedStyle(el).backgroundColor")
        home.get_by_role("switch", name="Night mode").click()
        ink = home.locator(".drawing").evaluate("el => getComputedStyle(el).content")
        self.assertIn("desk-night.webp", ink)
        self.assertNotEqual(paper.evaluate("el => getComputedStyle(el).backgroundColor"), initial)
        home.get_by_role("link", name="Belief revision", exact=False).click()
        self.assertTrue(home.url.endswith("research.html#beliefs"))

    def test_keeps_night_mode_between_pages(self):
        page = self.open_page("index.html")
        mode = page.get_by_role("switch", name="Night mode")
        mode.click()
        navigation = page.get_by_role("navigation", name="Primary")
        for label in ["Research", "Publications", "CV", "Home"]:
            navigation.get_by_role("link", name=label).click()
            self.assertTrue(mode.is_checked())

    def test_feedback_link_opens_the_diagram_without_scripts(self):
        page = self.open_page("publications.html", java_script_enabled=False)
        page.get_by_role("link", name="Feedback loop").click()
        page.get_by_text("Training data", exact=True).click()
        self.assertTrue(page.get_by_text("When records are collected", exact=False).is_visible())

    def test_questions_fit_on_a_laptop_screen(self):
        for width, height in [(1280, 800), (1366, 768), (1440, 900)]:
            with self.subTest(width=width, height=height):
                home = self.open_page("index.html", viewport={"width": width, "height": height})
                questions = home.get_by_role("region", name="Current research").bounding_box()
                self.assertLessEqual(questions["y"] + questions["height"], height)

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
