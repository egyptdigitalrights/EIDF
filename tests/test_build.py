import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build


class BuildTests(unittest.TestCase):
    def test_load_rejects_missing_description(self):
        with tempfile.TemporaryDirectory() as directory:
            page = Path(directory) / "sample.en.md"
            page.write_text("---\ntitle: Sample\n---\nBody\n", "utf-8")
            with self.assertRaisesRegex(ValueError, 'missing required frontmatter field "description"'):
                build.load(page)

    def test_load_rejects_invalid_date(self):
        with tempfile.TemporaryDirectory() as directory:
            page = Path(directory) / "sample.en.md"
            page.write_text(
                "---\ntitle: Sample\ndescription: Description\ndate: 22/12/2026\n---\nBody\n",
                "utf-8",
            )
            with self.assertRaisesRegex(ValueError, "date must use YYYY-MM-DD"):
                build.load(page)

    def test_load_strips_script_markup(self):
        with tempfile.TemporaryDirectory() as directory:
            page = Path(directory) / "sample.en.md"
            page.write_text(
                "---\ntitle: Sample\ndescription: Description\n---\n<script>alert(1)</script><strong>Safe</strong>\n",
                "utf-8",
            )
            document = build.load(page)
            self.assertNotIn("<script>", document["body"])
            self.assertIn("<strong>Safe</strong>", document["body"])

    def test_load_uses_separate_article_content_file(self):
        with tempfile.TemporaryDirectory() as directory:
            content = Path(directory)
            page = content / "study.en.md"
            article = content / "research" / "study.en.md"
            article.parent.mkdir()
            article.write_text("## Searchable article\n\nResearch text.\n", "utf-8")
            page.write_text(
                "---\ntitle: Study\ndescription: Description\ncontent_file: research/study.en.md\n---\n",
                "utf-8",
            )

            document = build.load(page)

            self.assertIn("Searchable article</h2>", document["body"])
            self.assertIn("Research text.", document["plain"])

    def test_load_rejects_content_file_outside_content_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            page = Path(directory) / "study.en.md"
            page.write_text(
                "---\ntitle: Study\ndescription: Description\ncontent_file: ../outside.md\n---\n",
                "utf-8",
            )
            with self.assertRaisesRegex(ValueError, "content_file must stay inside the content directory"):
                build.load(page)

    def test_load_renders_ansi_art_with_escaped_text(self):
        with tempfile.TemporaryDirectory() as directory:
            page = Path(directory) / "sample.en.md"
            page.write_text(
                "---\ntitle: Sample\ndescription: Description\n---\n"
                "```ansi\n\\x1b[31m<red>\\x1b[0m plain\n```\n",
                "utf-8",
            )
            document = build.load(page)
            self.assertIn('<pre class="ansi-art">', document["body"])
            self.assertIn("color:#aa0000", build.ansi_stylesheet())
            self.assertIn("&lt;red&gt;", document["body"])
            self.assertNotIn("\\x1b", document["body"])
            self.assertIn(" plain", document["body"])

    def test_render_ansi_supports_256_and_truecolor(self):
        output = build.render_ansi("\x1b[38;5;196mred\x1b[48;2;1;2;3mblock")
        self.assertIn("color:#ff0000", build.ansi_stylesheet())
        self.assertIn("background-color:#010203", build.ansi_stylesheet())
        self.assertIn(">red</span>", output)
        self.assertIn(">block</span>", output)

    def test_hero_art_renders_uploaded_colored_art(self):
        output = build.hero_art()
        self.assertIn('<pre class="hero-art">', output)
        self.assertIn('<span class="ansi-', output)
        self.assertNotIn("\x1b[", output)
        self.assertIn(".hero-art .ansi-", build.ansi_stylesheet())

    def test_loads_legal_page_in_both_languages(self):
        english = build.load(Path("content/legal.en.md"))
        arabic = build.load(Path("content/legal.ar.md"))
        self.assertEqual(english["slug"], "legal")
        self.assertEqual(arabic["slug"], "legal")
        self.assertIn("Legal Disclaimer", english["body"])
        self.assertIn("الإشعار القانوني", arabic["body"])

    def test_contact_and_about_content_are_available_in_both_languages(self):
        english_contact = build.load(Path("content/contact.en.md"))
        arabic_contact = build.load(Path("content/contact.ar.md"))
        english_about = build.load(Path("content/about.en.md"))
        arabic_about = build.load(Path("content/about.ar.md"))
        self.assertIn("egyptdigitalrights.cymbal152@passinbox.com", english_contact["body"])
        self.assertIn("egyptdigitalrights.cymbal152@passinbox.com", arabic_contact["body"])
        self.assertIn("How we research", english_about["body"])
        self.assertIn("منهجنا البحثي", arabic_about["body"])

    def test_root_page_has_bilingual_search_and_copyright(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "dist"

            def skip_font_download(destination):
                (destination / "cairo-arabic.woff2").write_bytes(b"font")
                (destination / "Cairo-OFL.txt").write_text("license", "utf-8")

            with patch.object(build, "O", output), patch.object(build, "fetch_cairo", skip_font_download):
                build.build()

            root = (output / "index.html").read_text("utf-8")
            english = (output / "en/index.html").read_text("utf-8")
            arabic = (output / "ar/index.html").read_text("utf-8")
            self.assertIn('id="q"', root)
            self.assertIn("Search research in English or Arabic", root)
            self.assertIn('addEventListener("input",update)', root)
            self.assertIn('lang="ar"', root)
            self.assertIn('class="language-switch"', english)
            self.assertIn('<svg aria-hidden="true"', english)
            self.assertIn("© ", root)
            self.assertIn("© ", english)
            self.assertIn("© ", arabic)
            english_legal = (output / "en/legal/index.html").read_text("utf-8")
            arabic_legal = (output / "ar/legal/index.html").read_text("utf-8")
            self.assertIn('"workTranslation": {"@id":', english_legal)
            self.assertIn('"translationOfWork": {"@id":', arabic_legal)


if __name__ == "__main__":
    unittest.main()
