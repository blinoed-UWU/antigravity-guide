"""Verify every download and the offline Linux handler in isolated directories."""
import base64
import io
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

import build
import packages_guide as bundle
from linux import guide


class Packages(unittest.TestCase):
    def test_artifacts(self):
        data = json.loads(build.read("catalog.json"))
        packages = bundle.build_packages(data, build.SRC)
        independent = {i["id"] for g in data["groups"] for i in g["items"] if not i.get("plugin")}
        self.assertEqual(independent | {bundle.WORKBENCH}, set(packages))
        for key, artifact in packages.items():
            files = artifact["files"]
            with ZipFile(io.BytesIO(base64.b64decode(artifact["zip"]))) as zipped:
                self.assertIsNone(zipped.testzip())
                self.assertEqual(sorted(zipped.namelist()), sorted(key + "/" + p for p in files))
                for path, body in files.items():
                    self.assertNotIn("..", Path(path).parts)
                    self.assertFalse(Path(path).is_absolute())
                    self.assertEqual(zipped.read(key + "/" + path).decode(), body)
                    if path.endswith(".py"):
                        compile(body, path, "exec")
                    if path.endswith("SKILL.md"):
                        name = key if key in independent else path.split("/")[1]
                        self.assertTrue(body.startswith(f"---\nname: {name}\ndescription: "))
                        self.assertTrue(body.split("\n---\n", 1)[1].strip())

    def test_routes(self):
        document = build.make()
        data = json.loads(build.read("catalog.json"))
        links = re.findall(r'href="antigravity-guide://install/(.*?)"', document)
        expected = ["plugin/" + name for name in data["plugins"]]
        for group in data["groups"]:
            for item in group["items"]:
                expected.append("plugin/" + item["plugin"] if item.get("plugin") else "skill/" + item["id"])
        self.assertCountEqual(links, expected)
        for key in bundle.MARKET:
            self.assertIn(f'antigravity://plugin/{key}', document)
        self.assertIn("figma?marketplace=antigravity-plugins-partners", document)
        self.assertIn(bundle.COMMUNITY, document)


@unittest.skipUnless(sys.platform == "linux" and sys.version_info >= (3, 11), "Linux with Python 3.11+")
class Handler(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "test/config"
        self.src = self.base / "packages/skills/demo"
        self.dest = self.root / "skills/demo"
        self.dest.parent.mkdir(parents=True)
        self.src.mkdir(parents=True)
        (self.src / "SKILL.md").write_text("demo", encoding="utf-8")
        index = {"skills/demo": guide.inventory(self.src)}
        (self.base / "index.json").write_text(json.dumps(index), encoding="utf-8")
        self.url = "antigravity-guide://install/skill/demo"

    def restore(self, confirm):
        return guide.install(self.url, self.base, self.root, confirm)

    def test_cancel_install_preserve(self):
        self.assertIsNone(self.restore(lambda _: False))
        self.assertFalse(self.dest.exists())
        self.restore(lambda _: True)
        self.assertEqual(guide.inventory(self.dest), guide.inventory(self.src))
        marker = self.dest / "SKILL.md"
        marker.write_text("changed", encoding="utf-8")
        self.restore(self.fail)
        self.assertEqual(marker.read_text(encoding="utf-8"), "changed")

    def test_fail_closed(self):
        for suffix in ("-unknown", "/../file", "%00", "#fragment", "?q=a", "\n"):
            with self.assertRaises(ValueError):
                guide.install(self.url + suffix, self.base, self.root, self.fail)
        self.dest.symlink_to(self.src)
        with self.assertRaises(ValueError):
            self.restore(self.fail)
        self.dest.unlink()
        (self.src / "SKILL.md").write_text("changed", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.restore(self.fail)
        self.assertFalse(self.dest.exists())

    def test_concurrent_creation(self):
        def other_writer(_):
            self.dest.mkdir()
            return True

        with self.assertRaises(OSError):
            self.restore(other_writer)
        self.assertEqual(os.listdir(self.dest), [])
