"""Consistency and offline checks for the published document."""

import json
import unittest
from html.parser import HTMLParser

import build


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.hrefs = []
        self.targets = []
        self.skills = set()
        self.remote_assets = []
        self.plugins = set()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "id" in values:
            self.ids.append(values["id"])
        if "data-id" in values:
            self.skills.add(values["data-id"])
        if "data-plugin" in values:
            self.plugins.add(values["data-plugin"])
        if "data-target" in values:
            self.targets.append(values["data-target"])
        href = values.get("href", "")
        if href.startswith("#"):
            self.hrefs.append(href[1:])
        if (
            tag in {"script", "img", "iframe", "embed", "video", "audio", "source"}
            and "src" in values
        ):
            self.remote_assets.append(values["src"])
        if tag == "link" and values.get("rel") == "stylesheet":
            self.remote_assets.append(href)


class TestGuide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = build.make()
        cls.page = Page()
        cls.page.feed(cls.text)
        cls.catalog = json.loads(build.read("catalog.json"))

    def test_published_copy_is_current(self):
        self.assertEqual(self.text, build.OUTPUT.read_text(encoding="utf-8"))

    def test_catalog(self):
        rows = [
            item["id"] for group in self.catalog["groups"] for item in group["items"]
        ]
        self.assertEqual(len(rows), len(set(rows)))
        self.assertEqual(set(rows), self.page.skills)
        self.assertEqual(self.page.plugins, set(self.catalog["plugins"]))
        for key in rows:
            self.assertIn(build.BASE_URL + "#s-" + key + "<", self.text)

    def test_links_and_actions(self):
        self.assertEqual(len(self.page.ids), len(set(self.page.ids)))
        self.assertFalse(
            (set(self.page.hrefs) | set(self.page.targets)) - set(self.page.ids)
        )
        self.assertEqual(len(self.page.targets), 3 * len(self.page.skills) + 1)

    def test_no_external_assets(self):
        self.assertEqual(self.page.remote_assets, [])
        self.assertIn("connect-src 'none'", self.text)

    def test_plural(self):
        for count, word in [
            (1, "навык"),
            (2, "навыка"),
            (5, "навыков"),
            (11, "навыков"),
            (14, "навыков"),
            (21, "навык"),
            (133, "навыка"),
        ]:
            self.assertEqual(build.plural(count), word)


if __name__ == "__main__":
    unittest.main()
