"""Run from slife_src: python -m unittest discover -s tests -v"""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from ebooklib import epub
from slife_engine import export


class ExportTests(unittest.TestCase):
    def test_escapes_markup_and_preserves_chapters(self):
        spec = SimpleNamespace(title="Test & Story")
        text = "# Test & Story\n\n### Chapter 1: A < B\n\nRain & thunder <again>.\n\n### Chapter 2: Ending\n\nThe end."
        with tempfile.TemporaryDirectory() as tmp:
            files = export.export_all(spec, text, None, [], tmp)
            self.assertEqual(export.validate(files), {"epub": True, "pdf": True, "docx": True})
            book = epub.read_epub(files["epub"])
            sections = [item for item in book.get_items() if item.get_type() == 9]
            content = " ".join(item.get_content().decode("utf-8") for item in sections)
            self.assertIn("Rain &amp; thunder &lt;again&gt;", content)
            self.assertIn("Chapter 2", content)

    def test_empty_manuscript_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                export.to_epub(SimpleNamespace(title="Empty"), "", None, [], Path(tmp) / "empty.epub")


if __name__ == "__main__":
    unittest.main()
