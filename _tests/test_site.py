"""Static site checks. Run with conda run -n ai4med python -m unittest discover -s _tests."""
from html.parser import HTMLParser
from pathlib import Path
import re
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
    def test_illustrations_referenced_by_stylesheets_exist(self):
        ink = ROOT / "assets" / "ink"
        for stylesheet in ["print.css", "pages.css"]:
            css = (ink / stylesheet).read_text(encoding="utf-8")
            for url in re.findall(r'url\("([^"]+)"\)', css):
                if not urlsplit(url).scheme:
                    with self.subTest(stylesheet=stylesheet, asset=url):
                        self.assertTrue((ink / url).is_file())

    def test_research_overview_precedes_the_featured_paper(self):
        home = Page(ROOT / "index.html")
        headings = [heading["id"] for heading in home.attributes("h2")]
        self.assertLess(headings.index("questions"), headings.index("study"))

    def test_homepage_topics_open_the_corresponding_research_sections(self):
        home = Page(ROOT / "index.html")
        research = Page(ROOT / "research.html")
        links = [a["href"] for a in home.attributes("a") if a.get("class") == "topic"]
        sections = [s["id"] for s in research.attributes("section") if "id" in s]
        self.assertEqual(links, ["research.html#" + section for section in sections])

    def test_smoothing_control_has_a_label_and_an_explanation(self):
        home = Page(ROOT / "index.html")
        sliders = [field for field in home.attributes("input") if field.get("type") == "range"]
        self.assertEqual(len(sliders), 1)
        slider = sliders[0]
        self.assertIn(slider["id"], [label.get("for") for label in home.attributes("label")])
        self.assertIn(slider["aria-describedby"], [attrs.get("id") for _, attrs in home.elements])

    def test_model_collapse_is_a_current_research_topic(self):
        home = Page(ROOT / "index.html")
        topics = [link["href"] for link in home.attributes("a") if link.get("class") == "topic"]
        self.assertIn("research.html#collapse", topics)

    def test_feature_links_to_the_public_preprint(self):
        home = Page(ROOT / "index.html")
        self.assertIn("https://arxiv.org/abs/2601.12946", [a["href"] for a in home.attributes("a")])

    def test_feedback_loop_has_one_initial_step(self):
        home = Page(ROOT / "index.html")
        steps = [field for field in home.attributes("input") if field.get("name") == "feedback"]
        self.assertEqual([step["value"] for step in steps], ["note", "data", "model"])
        self.assertEqual(sum("checked" in step for step in steps), 1)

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
