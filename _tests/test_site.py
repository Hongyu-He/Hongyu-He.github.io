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
    def test_navigation_connects_the_four_public_pages(self):
        pages = {"index.html", "research.html", "publications.html", "cv.html"}
        for filename in pages:
            with self.subTest(page=filename):
                links = Page(ROOT / filename).attributes("a")
                paths = {urlsplit(a["href"]).path for a in links if not urlsplit(a["href"]).scheme}
                self.assertEqual({path for path in paths if path.endswith(".html")}, pages)
                self.assertEqual([a["href"] for a in links if a.get("aria-current") == "page"], [filename])

    def test_public_pages_are_indexable_with_sharing_metadata(self):
        for path in ROOT.glob("*.html"):
            with self.subTest(page=path.name):
                meta = Page(path).attributes("meta")
                for field in meta:
                    if field.get("name") == "robots":
                        self.assertNotIn("noindex", field["content"].lower())
                self.assertTrue(any(field.get("name") == "description" for field in meta))
                self.assertTrue(any(field.get("property") == "og:title" for field in meta))

    def test_homepage_contact_links(self):
        links = {a["href"] for a in Page(ROOT / "index.html").attributes("a")}
        for href in ("mailto:hongyu.h@nus.edu.sg", "https://github.com/Hongyu-He",
                     "https://scholar.google.com/citations?user=anDp3o0AAAAJ&hl=en"):
            with self.subTest(href=href):
                self.assertIn(href, links)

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
        headings = [attrs.get("id") for tag, attrs in home.elements if tag in ("h2", "h3")]
        self.assertLess(headings.index("questions"), headings.index("study"))

    def test_homepage_topics_open_the_corresponding_research_sections(self):
        home = Page(ROOT / "index.html")
        research = Page(ROOT / "research.html")
        links = [a["href"] for a in home.attributes("a") if a.get("class") == "inquiry"]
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
        topics = [link["href"] for link in home.attributes("a") if link.get("class") == "inquiry"]
        self.assertIn("research.html#collapse", topics)

    def test_feature_links_to_the_public_preprint(self):
        home = Page(ROOT / "index.html")
        self.assertIn("https://arxiv.org/abs/2601.12946", [a["href"] for a in home.attributes("a")])

    def test_feedback_loop_has_one_initial_step(self):
        research = Page(ROOT / "research.html")
        steps = [field for field in research.attributes("input") if field.get("name") == "feedback"]
        self.assertEqual([step["value"] for step in steps], ["note", "data", "model"])
        self.assertEqual(sum("checked" in step for step in steps), 1)

    def test_feature_and_publications_link_to_the_feedback_loop(self):
        for filename in ["index.html", "publications.html"]:
            with self.subTest(page=filename):
                links = Page(ROOT / filename).attributes("a")
                self.assertIn("research.html#feedback", [a["href"] for a in links])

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
