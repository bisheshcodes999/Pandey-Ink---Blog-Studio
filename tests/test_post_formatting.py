"""Unit tests for backend/reducer/post_formatting.py.

Pure string logic, zero heavy deps -- runs anywhere with just the
stdlib:

    python -m unittest tests.test_post_formatting -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.reducer.post_formatting import (
    build_cost_badge,
    format_duration,
    insert_after_title,
)


class FormatDurationTests(unittest.TestCase):
    def test_seconds_only(self):
        self.assertEqual(format_duration(42), "42s")

    def test_minutes_and_seconds(self):
        self.assertEqual(format_duration(222), "3m 42s")

    def test_rounds_to_nearest_second(self):
        self.assertEqual(format_duration(41.6), "42s")

    def test_negative_floors_to_zero(self):
        self.assertEqual(format_duration(-5), "0s")

    def test_zero(self):
        self.assertEqual(format_duration(0), "0s")


class BuildCostBadgeTests(unittest.TestCase):
    def test_contains_dollar_amount_and_duration(self):
        badge = build_cost_badge(65, images_used=False)
        self.assertIn("$0.00", badge)
        self.assertIn("1m 5s", badge)

    def test_mentions_ollama_only_without_images(self):
        badge = build_cost_badge(10, images_used=False)
        self.assertIn("Ollama", badge)
        self.assertNotIn("Stable Diffusion", badge)

    def test_mentions_stable_diffusion_when_images_used(self):
        badge = build_cost_badge(10, images_used=True)
        self.assertIn("Stable Diffusion", badge)

    def test_is_a_markdown_blockquote(self):
        badge = build_cost_badge(10)
        self.assertTrue(badge.startswith("> "))


class InsertAfterTitleTests(unittest.TestCase):
    def test_inserts_right_after_h1(self):
        md = "# My Post\n\nIntro text.\n\n## Section\n\nBody.\n"
        result = insert_after_title(md, "BADGE_LINE")

        title_pos = result.index("# My Post")
        badge_pos = result.index("BADGE_LINE")
        section_pos = result.index("## Section")
        self.assertTrue(title_pos < badge_pos < section_pos)

    def test_does_not_treat_h2_as_the_title(self):
        md = "## Not a title\n\nBody.\n"
        result = insert_after_title(md, "BADGE_LINE")
        # No real H1 present -- falls back to prepending.
        self.assertTrue(result.startswith("BADGE_LINE"))

    def test_falls_back_to_prepend_when_no_heading_at_all(self):
        md = "Just body text, no heading.\n"
        result = insert_after_title(md, "BADGE_LINE")
        self.assertTrue(result.startswith("BADGE_LINE"))

    def test_leaves_rest_of_document_untouched(self):
        md = "# Title\n\nParagraph one.\n\n## Section\n\nParagraph two.\n"
        result = insert_after_title(md, "BADGE")
        self.assertIn("Paragraph one.", result)
        self.assertIn("Paragraph two.", result)


if __name__ == "__main__":
    unittest.main()
