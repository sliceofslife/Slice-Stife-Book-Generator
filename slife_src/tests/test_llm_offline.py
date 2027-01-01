"""Offline regression checks. No API keys or network requests are used.

Run from slife_src: python -m unittest discover -s tests -v
"""
import unittest
from unittest.mock import patch
from slife_engine import llm


class LLMOfflineTests(unittest.TestCase):
    def test_primary_failure_uses_fallback(self):
        attempted = []

        def fake_call(backend, system, user, max_tokens, temperature):
            attempted.append(backend)
            if backend == "openrouter":
                raise RuntimeError("simulated rate limit")
            return "Fallback completed", 0.0

        with patch.object(llm, "require_api", return_value=["openrouter", "groq"]), \
             patch.object(llm, "_call_one", side_effect=fake_call), \
             patch.object(llm, "_load_track", return_value={}), \
             patch.object(llm, "_save_track"):
            result, cost = llm.call("system", "user")
        self.assertEqual(result, "Fallback completed")
        self.assertEqual(cost, 0.0)
        self.assertEqual(attempted, ["openrouter", "groq"])

    def test_all_providers_fail_explicitly(self):
        with patch.object(llm, "require_api", return_value=["openrouter", "groq"]), \
             patch.object(llm, "_call_one", side_effect=RuntimeError("simulated failure")):
            with self.assertRaisesRegex(RuntimeError, "All LLM backends failed"):
                llm.call("system", "user")

    def test_humanize_preserves_short_manuscript(self):
        text = "A quiet, original opening."
        self.assertEqual(llm.humanize(text).strip(), text)


if __name__ == "__main__":
    unittest.main()
