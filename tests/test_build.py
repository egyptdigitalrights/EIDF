import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from xml.etree import ElementTree as ET

from eidf.ansi import render_ansi, stylesheet
from eidf.content import discover, load
from eidf import render
from eidf.indexnow import ping


class BuildTests(unittest.TestCase):
    def page(self, directory, body, name="about.en.md"):
        path = Path(directory) / "pages" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, "utf-8")
        return path

    def test_load_rejects_missing_description(self):
        with tempfile.TemporaryDirectory() as directory:
            page = self.page(directory, "---\ntitle: Sample\n---\nBody\n")
            with self.assertRaisesRegex(ValueError, 'missing required frontmatter field "description"'):
                load(page)

    def test_load_rejects_invalid_date(self):
        with tempfile.TemporaryDirectory() as directory:
            page = self.page(
                directory,
                "---\ntitle: Sample\ndescription: Description\ndate: 22/12/2026\n---\nBody\n",
            )
            with self.assertRaisesRegex(ValueError, "date must use YYYY-MM-DD"):
                load(page)

    def test_load_strips_script_markup(self):
        with tempfile.TemporaryDirectory() as directory:
            page = self.page(
                directory,
                "---\ntitle: Sample\ndescription: Description\n---\n"
                "<script>alert(1)</script><strong>Safe</strong>\n",
            )
            document = load(page)
            self.assertNotIn("<script>", document.body)
            self.assertIn("<strong>Safe</strong>", document.body)

    def test_load_renders_ansi_and_escapes_text(self):
        with tempfile.TemporaryDirectory() as directory:
            page = self.page(
                directory,
                "---\ntitle: Sample\ndescription: Description\n---\n"
                "```ansi\n\\x1b[31m<red>\\x1b[0m plain\n```\n",
            )
            document = load(page)
            self.assertIn('<pre class="ansi-art">', document.body)
            self.assertIn("color:#aa0000", stylesheet())
            self.assertIn("&lt;red&gt;", document.body)
            self.assertIn(" plain", document.body)

    def test_render_ansi_supports_256_and_truecolor(self):
        output = render_ansi("\x1b[38;5;196mred\x1b[48;2;1;2;3mblock")
        self.assertIn("color:#ff0000", stylesheet())
        self.assertIn("background-color:#010203", stylesheet())
        self.assertIn(">red</span>", output)
        self.assertIn(">block</span>", output)

    def test_existing_pages_moved_and_keep_their_content(self):
        documents = discover(Path("content"))
        by_key = {(document.slug, document.lang): document for document in documents}
        self.assertIn(("legal", "en"), by_key)
        self.assertIn(("legal", "ar"), by_key)
        self.assertIn("Legal Disclaimer", by_key[("legal", "en")].body)
        self.assertIn("الإشعار القانوني", by_key[("legal", "ar")].body)
        self.assertIn("How we research", by_key[("about", "en")].body)
        self.assertIn("منهجنا البحثي", by_key[("about", "ar")].body)

    def test_research_images_are_copied_and_indexed_in_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "content"
            article = root / "research" / "first-study"
            article.mkdir(parents=True)
            (article / "images").mkdir()
            (article / "images" / "cover.jpg").write_bytes(b"image")
            (article / "en.md").write_text(
                "---\ntitle: First study\ndescription: Study summary\n"
                "date: 2026-12-21\nimage: images/cover.jpg\n---\n"
                "A searchable study body.\n",
                "utf-8",
            )
            (article / "ar.md").write_text(
                "---\ntitle: الدراسة الأولى\ndescription: ملخص الدراسة\n"
                "date: 2026-12-21\nimage: images/cover.jpg\n---\n"
                "محتوى الدراسة.\n",
                "utf-8",
            )
            output = Path(directory) / "dist"
            with patch.object(render, "OUTPUT", output):
                render.build(root)
            en = (output / "en/research/first-study/index.html").read_text("utf-8")
            ar = (output / "ar/research/first-study/index.html").read_text("utf-8")
            home = (output / "index.html").read_text("utf-8")
            schema = json.loads(en.split('<script type="application/ld+json">', 1)[1].split("</script>", 1)[0])
            self.assertIn("a searchable study body.", (output / "en/search-index.json").read_text("utf-8").lower())
            self.assertIn("en/research/first-study/", home)
            self.assertIn("assets/research/first-study/images/cover.jpg", en)
            self.assertTrue((output / "assets/research/first-study/images/cover.jpg").is_file())
            self.assertEqual(schema["@graph"][-2]["image"], "https://egyptdigitalrights.github.io/assets/research/first-study/images/cover.jpg")
            self.assertIn("workTranslation", schema["@graph"][-2])
            self.assertIn("translationOfWork", ar)
            combined_feed = ET.parse(output / "rss.xml").getroot().find("channel")
            english_feed = ET.parse(output / "en/rss.xml").getroot().find("channel")
            self.assertEqual(combined_feed.findtext("link"), "https://egyptdigitalrights.github.io/")
            self.assertEqual(
                {item.findtext("title") for item in combined_feed.findall("item")},
                {"First study", "الدراسة الأولى"},
            )
            self.assertEqual(
                [item.findtext("title") for item in english_feed.findall("item")],
                ["First study"],
            )

    def test_current_site_build_keeps_urls_and_static_search(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "dist"
            with patch.object(render, "OUTPUT", output):
                render.build(Path("content"))
            root = (output / "index.html").read_text("utf-8")
            english = (output / "en/index.html").read_text("utf-8")
            arabic = (output / "ar/index.html").read_text("utf-8")
            self.assertIn('id="q"', root)
            self.assertIn("Search research in English or Arabic", root)
            self.assertLess(root.index('class="hero-art"'), root.index('id="q"'))
            self.assertLess(root.index('id="q"'), root.index("<h1>"))
            self.assertIn('href="https://egyptdigitalrights.github.io/en/"', root)
            self.assertIn('href="https://egyptdigitalrights.github.io/ar/"', root)
            self.assertIn('lang="ar" dir="rtl"', arabic)
            self.assertIn('class="language-switch"', english)
            self.assertIn("© ", root)
            self.assertIn("assets/js/site.js", root)
            self.assertIn('type="application/rss+xml"', root)
            self.assertIn('href="/rss.xml"', root)
            about = (output / "en/about/index.html").read_text("utf-8")
            self.assertIn('class="about-logo"', about)
            sitemap = (output / "sitemap.xml").read_text("utf-8")
            feed = (output / "rss.xml").read_text("utf-8")
            for lang in ("en", "ar"):
                study = f"{lang}/research/conservative-networks-and-institutional-influence-in-egypt/"
                self.assertIn(study, sitemap)
                self.assertIn(study, feed)
                self.assertIn(study, (output / "llms.txt").read_text("utf-8"))
            self.assertIn('href="/en/rss.xml"', about)
            self.assertTrue((output / "robots.txt").is_file())
            self.assertTrue((output / "sitemap.xml").is_file())
            self.assertTrue((output / "rss.xml").is_file())
            self.assertTrue((output / "en/rss.xml").is_file())
            self.assertTrue((output / "ar/rss.xml").is_file())
            self.assertIn("Sitemap: https://egyptdigitalrights.github.io/sitemap.xml", (output / "robots.txt").read_text("utf-8"))
            self.assertIn("https://egyptdigitalrights.github.io/", (output / "rss.xml").read_text("utf-8"))
            self.assertIn("https://egyptdigitalrights.github.io/en/", (output / "en/rss.xml").read_text("utf-8"))
            self.assertEqual(
                (output / "7f3c9a1e5b2d48c6a0e4f917d3b85c21.txt").read_text("utf-8"),
                "7f3c9a1e5b2d48c6a0e4f917d3b85c21",
            )

    def test_indexnow_submits_only_changed_urls_on_site_origin(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            (output / "hashes.json").write_text(json.dumps({
                "https://egyptdigitalrights.github.io/en/": "new",
                "https://egyptdigitalrights.github.io.evil/en/": "new",
            }), "utf-8")
            old_path = output / "old.json"
            old_path.write_text(json.dumps({
                "https://egyptdigitalrights.github.io/en/": "old",
            }), "utf-8")
            response = MagicMock()
            response.__enter__.return_value.status = 202
            with patch("eidf.indexnow.urllib.request.urlopen", return_value=response) as urlopen:
                ping(output, old_path)
            request = urlopen.call_args.args[0]
            body = json.loads(request.data)
            self.assertEqual(body["host"], "egyptdigitalrights.github.io")
            self.assertEqual(body["urlList"], ["https://egyptdigitalrights.github.io/en/"])

    def test_indexnow_skips_requests_when_hashes_are_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            hashes = {"https://egyptdigitalrights.github.io/en/": "same"}
            (output / "hashes.json").write_text(json.dumps(hashes), "utf-8")
            old_path = output / "old.json"
            old_path.write_text(json.dumps(hashes), "utf-8")
            with patch("eidf.indexnow.urllib.request.urlopen") as urlopen:
                ping(output, old_path)
            urlopen.assert_not_called()


if __name__ == "__main__":
    unittest.main()
