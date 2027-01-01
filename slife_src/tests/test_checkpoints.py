import tempfile
import unittest
from pathlib import Path
from slife_engine.checkpoints import save_text, load_text, checkpoint_status


class CheckpointTests(unittest.TestCase):
    def test_save_and_resume_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            save_text(folder / "chapter_01.md", "A finished first chapter.", minimum_words=3)
            self.assertEqual(load_text(folder / "chapter_01.md", 3), "A finished first chapter.")
            self.assertEqual(checkpoint_status(folder, 3, 3),
                             {"completed": [1], "missing": [2, 3], "total": 3})

    def test_invalid_write_does_not_overwrite_completed_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "chapter_01.md"
            save_text(target, "This chapter is finished.", 3)
            with self.assertRaises(ValueError):
                save_text(target, "", 3)
            self.assertEqual(target.read_text(encoding="utf-8"), "This chapter is finished.")

    def test_truncated_checkpoint_requires_regeneration(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "chapter_01.md"
            target.write_text("incomplete", encoding="utf-8")
            self.assertIsNone(load_text(target, minimum_words=3))


if __name__ == "__main__":
    unittest.main()
