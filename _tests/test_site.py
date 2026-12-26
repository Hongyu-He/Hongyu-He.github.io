"""Static site checks. Run with conda run -n ai4med python -m unittest discover -s _tests."""
from html.parser import HTMLParser
from pathlib import Path
import unittest
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.elements = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))

    def attributes(self, tag):
        return [attrs for name, attrs in self.elements if name == tag]


class SiteTest(unittest.TestCase):
    def test_terms_match_preprint_table_one(self):
        home = Page(ROOT / "index.html")
        choices = [field for field in home.attributes("input") if field.get("name") == "generation"]
        self.assertEqual([int(field["value"]) for field in choices], [656, 464, 379, 303, 222])
        self.assertEqual(sum("checked" in field for field in choices), 1)
        sources = [a["href"] for a in home.attributes("a")]
        self.assertIn("https://arxiv.org/pdf/2601.12946v4#page=7", sources)

    def test_internal_links_and_assets_resolve(self):
        pages = {path: Page(path) for path in ROOT.glob("*.html")}
        for path, page in pages.items():
            for _, element in page.elements:
                link = element.get("href") or element.get("src")
                if not link or urlsplit(link).scheme:
                    continue
                with self.subTest(page=path.name, link=link):
                    url = urlsplit(link)
                    target = path.parent / url.path if url.path else path
                    self.assertTrue(target.is_file())
                    if url.fragment:
                        ids = [attrs.get("id") for _, attrs in pages[target].elements]
                        self.assertEqual(ids.count(url.fragment), 1)

    def test_cv_can_be_downloaded_from_home_and_cv_page(self):
        for file in ["index.html", "cv.html"]:
            with self.subTest(page=file):
                links = Page(ROOT / file).attributes("a")
                self.assertIn("assets/Hongyu-He-CV.pdf", [a["href"] for a in links if "download" in a])

    def test_publication_links_include_the_featured_work(self):
        publications = Page(ROOT / "publications.html")
        resources = {a["href"] for a in publications.attributes("a")}
        self.assertIn("https://arxiv.org/abs/2601.12946", resources)
        self.assertIn("https://github.com/mazurowski-lab/Supermask", resources)
