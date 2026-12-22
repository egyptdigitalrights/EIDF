import tempfile
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()
