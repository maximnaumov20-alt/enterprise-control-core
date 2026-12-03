import tempfile
import unittest
from pathlib import Path

from scripts.check_markdown_links import broken_links


class MarkdownLinkTests(unittest.TestCase):
    def test_existing_relative_file_and_directory_index_pass(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "docs" / "guide").mkdir(parents=True)
            (root / "docs" / "guide" / "README.md").write_text("# Guide\n", encoding="utf-8")
            (root / "docs" / "start.md").write_text(
                "[guide](guide/) and [readme](guide/README.md#top)\n",
                encoding="utf-8",
            )
            self.assertEqual([], broken_links(root))

    def test_missing_target_is_reported_with_line(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "README.md"
            source.write_text("# Title\n\n[missing](docs/nope.md)\n", encoding="utf-8")
            failures = broken_links(root)
            self.assertEqual(1, len(failures))
            self.assertIn("README.md:3", failures[0])
            self.assertIn("docs/nope.md", failures[0])

    def test_code_fences_are_ignored(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "README.md").write_text(
                "```md\n[example](does-not-exist.md)\n```\n",
                encoding="utf-8",
            )
            self.assertEqual([], broken_links(root))

    def test_repository_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "README.md").write_text("[escape](../outside.md)\n", encoding="utf-8")
            failures = broken_links(root)
            self.assertEqual(1, len(failures))
            self.assertIn("escapes repository", failures[0])


if __name__ == "__main__":
    unittest.main()
