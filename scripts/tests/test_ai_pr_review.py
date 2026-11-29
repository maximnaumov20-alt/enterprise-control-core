"""Regression tests for the AI PR reviewer's secret redaction."""
from __future__ import annotations

import os
import unittest

os.environ.setdefault("GITHUB_REPOSITORY", "example/repository")
os.environ.setdefault("PR_NUMBER", "1")
os.environ.setdefault("PR_HEAD_SHA", "0" * 40)
os.environ.setdefault("GITHUB_TOKEN", "test-token")

from scripts.ai_pr_review import redact


class RedactionTests(unittest.TestCase):
    def test_redacts_private_key_block(self):
        value = "before\n-----BEGIN PRIVATE KEY-----\nsecret-material\n-----END PRIVATE KEY-----\nafter"
        result = redact(value)
        self.assertIn("[REDACTED PRIVATE KEY]", result)
        self.assertNotIn("secret-material", result)

    def test_redacts_common_provider_tokens(self):
        values = (
            "ghp_" + "a" * 30,
            "github_pat_" + "b" * 30,
            "Bearer " + "c" * 30,
            "xoxb-" + "d" * 30,
            "AIza" + "e" * 35,
            "eyJ" + "f" * 15 + "." + "g" * 15 + "." + "h" * 15,
            "sk-" + "i" * 30,
            "AKIA" + "J" * 16,
        )
        result = redact("\n".join(values))
        for value in values:
            self.assertNotIn(value, result)

    def test_redacts_named_secret_assignments(self):
        result = redact('api_key="supersecretvalue123" password=anothersecretvalue123')
        self.assertNotIn("supersecretvalue123", result)
        self.assertNotIn("anothersecretvalue123", result)
        self.assertIn("[REDACTED]", result)

    def test_preserves_ordinary_diff_text(self):
        source = "def calculate_total(items):\n    return sum(items)\n"
        self.assertEqual(redact(source), source)


if __name__ == "__main__":
    unittest.main()
