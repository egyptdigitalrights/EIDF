import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from eidf.ansi import render_ansi, stylesheet
from eidf.content import discover, load
from eidf import render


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
            self.assertIn("a searchable study body.", home.lower())
            self.assertIn("assets/research/first-study/images/cover.jpg", en)
            self.assertTrue((output / "assets/research/first-study/images/cover.jpg").is_file())
            self.assertEqual(schema["@graph"][-1]["image"], "https://egyptdigitalrights.github.io/EIDF/assets/research/first-study/images/cover.jpg")
            self.assertIn("workTranslation", schema["@graph"][-1])
            self.assertIn("translationOfWork", ar)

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
            self.assertLess(root.index('class="site-logo"'), root.index('id="q"'))
            self.assertLess(root.index('id="q"'), root.index("<h1>"))
            self.assertIn('href="https://egyptdigitalrights.github.io/EIDF/en/"', root)
            self.assertIn('href="https://egyptdigitalrights.github.io/EIDF/ar/"', root)
            self.assertIn('lang="ar" dir="rtl"', arabic)
            self.assertIn('class="language-switch"', english)
            self.assertIn("© ", root)
            self.assertIn("assets/js/search.js", root)
            about = (output / "en/about/index.html").read_text("utf-8")
            self.assertNotIn('<script src=', about)
            self.assertEqual(
                (output / "7f3c9a1e5b2d48c6a0e4f917d3b85c21.txt").read_text("utf-8"),
                "7f3c9a1e5b2d48c6a0e4f917d3b85c21",
            )


if __name__ == "__main__":
    unittest.main()
