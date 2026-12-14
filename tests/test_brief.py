import unittest

from autodriver import brief
from tests.helpers import GOOD_BRIEF


class BriefTest(unittest.TestCase):
    def test_complete_brief_passes(self):
        checked = brief.check(GOOD_BRIEF)
        self.assertTrue(checked.ok)
        self.assertEqual(checked.version, 1)

    def test_missing_marker_and_empty_section_are_named(self):
        text = GOOD_BRIEF.replace("<!-- brief v1 -->", "").replace("One file.", "")
        problems = brief.check(text).problems()
        self.assertIn("no `<!-- brief vN -->` marker", problems)
        self.assertTrue(any("Sprint size" in problem for problem in problems))

    def test_heading_inside_code_block_does_not_count(self):
        text = "<!-- brief v1 -->\n```\n# Goal\nexample\n```\n"
        self.assertIn("Goal", brief.check(text).missing)

    def test_the_template_has_every_heading(self):
        import pathlib
        template = (pathlib.Path(__file__).parents[1] / "templates" / "brief.md").read_text()
        self.assertEqual(brief.check(template).missing, ())
