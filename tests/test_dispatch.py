import pathlib
import json
import os

from autodriver import dispatch
from tests.helpers import GOOD_BRIEF, IsolatedTest, settings


class DispatchTest(IsolatedTest):
    def starts(self):
        return [json.loads(line) for line in open(self.env["FAKE_LOG"], encoding="utf-8")]

    def test_bad_brief_is_refused_before_omp(self):
        report = dispatch.run("t1", self.git_repo(), "# Goal\nx\n", settings())
        self.assertEqual((report.outcome, report.exit_code), ("brief_refused", 5))
        self.assertFalse(os.path.exists(self.env["FAKE_LOG"]))

    def test_branch_gets_its_own_worktree(self):
        repo = self.git_repo()
        report = dispatch.run("t1", repo, GOOD_BRIEF, settings(), branch="feat/login")
        self.assertEqual(report.outcome, "complete")
        self.assertEqual(report.workdir, str(repo.parent / "app-worktrees" / "feat-login"))
        self.assertTrue((repo.parent / "app-worktrees" / "feat-login" / ".git").exists())

    def test_rate_limit_moves_to_the_next_model(self):
        os.environ["FAKE_RATE_LIMIT_MODEL"] = "model-a"
        report = dispatch.run("t1", self.git_repo(), GOOD_BRIEF, settings())
        self.assertEqual((report.outcome, report.model), ("complete", "model-b"))
        self.assertEqual(report.fallbacks[0]["model"], "model-a")

    def test_follow_up_resumes_and_restarts_when_omp_refuses(self):
        repo = self.git_repo()
        dispatch.run("t1", repo, GOOD_BRIEF, settings())
        os.environ["FAKE_REJECT_RESUME"] = "1"
        (self.tmp / "state" / "omp-sessions" / "t1" / "session.jsonl").write_text("{}\n")
        report = dispatch.run("t1", repo, GOOD_BRIEF, settings())
        self.assertEqual(report.outcome, "complete")
        self.assertEqual([start["resume"] for start in self.starts()], [False, True, False])

    def test_handoff_note_is_saved(self):
        os.environ["FAKE_SCENARIO"] = "handoff"
        report = dispatch.run("t1", self.git_repo(), GOOD_BRIEF, settings())
        self.assertEqual(report.exit_code, 4)
        note = self.tmp / "state" / "handoffs" / "t1-1.md"
        self.assertIn("Left: error messages", note.read_text())

    def test_overlay_carries_skills_and_limits(self):
        config = dispatch.omp_config(settings())
        self.assertFalse(config["compaction"]["enabled"])
        self.assertTrue(config["skills"]["customDirectories"][0].endswith("skills"))
        self.assertEqual(config["skills"]["manualSkills"], ["grilling"])

    def test_bad_task_id_is_rejected(self):
        with self.assertRaises(dispatch.DispatchError):
            dispatch.run("../x", self.git_repo(), GOOD_BRIEF, settings())

    def test_coding_agents_do_not_get_the_dispatch_skill(self):
        folders = dispatch.omp_config(settings())["skills"]["customDirectories"]
        for folder in folders:
            self.assertFalse((pathlib.Path(folder) / "omp-dispatch").exists(), folder)
