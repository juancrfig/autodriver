import os
import sys

from autodriver.goal_loop import GoalLoop
from tests.helpers import FAKE_OMP, IsolatedTest


class GoalLoopTest(IsolatedTest):
    def run_scenario(self, scenario):
        os.environ["FAKE_SCENARIO"] = scenario
        return GoalLoop([sys.executable, FAKE_OMP, "--model", "m"], "do it", 200000, 160000,
                        start_check_seconds=0).run()

    def test_complete(self):
        result = self.run_scenario("complete")
        self.assertEqual((result.outcome, result.exit_code), ("complete", 0))
        self.assertEqual(result.tokens, 1050)  # 800 input + 200 cache write, plus the last output once
        self.assertEqual(result.answer, "All done: the form validates.")

    def test_chunked_frames_are_joined(self):
        self.assertEqual(self.run_scenario("chunked").outcome, "complete")

    def test_clean_stop_writes_a_handoff(self):
        result = self.run_scenario("handoff")
        self.assertEqual((result.outcome, result.exit_code), ("budget_exhausted", 4))
        self.assertIn("Left: error messages", result.handoff_note)

    def test_hard_budget_stops_without_handoff(self):
        result = self.run_scenario("hard_budget")
        self.assertEqual(result.outcome, "budget_exhausted")
        self.assertIsNone(result.handoff_note)

    def test_a_question_needs_a_human(self):
        result = self.run_scenario("ask")
        self.assertEqual((result.outcome, result.exit_code), ("needs_human", 2))
        self.assertEqual(result.questions[0]["title"], "Which database?")
        self.assertEqual(result.questions[0]["options"], ["sqlite", "postgres"])
        self.assertNotIn("id", result.questions[0])

    def test_display_only_ui_requests_are_ignored(self):
        self.assertEqual(self.run_scenario("widget").outcome, "complete")

    def test_a_goal_that_starts_no_turn_fails_fast(self):
        result = self.run_scenario("no_turn")
        self.assertEqual(result.outcome, "failed")
        self.assertIn("sign-in or an API key", result.error)

    def test_settling_without_the_goal_fails(self):
        self.assertEqual(self.run_scenario("settles").outcome, "failed")

    def test_omp_that_never_starts_fails_cleanly(self):
        result = GoalLoop([sys.executable, "-c", "pass"], "do it", 200000, 160000).run()
        self.assertEqual(result.outcome, "failed")
        self.assertIn("closed its output", result.error)
