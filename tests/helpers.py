import os
import pathlib
import subprocess
import tempfile
import unittest

from autodriver import goal_loop
from autodriver.settings import Settings, Sprint

FAKE_OMP = str(pathlib.Path(__file__).with_name("fake_omp.py"))

GOOD_BRIEF = """<!-- brief v1 -->
# Goal
Add a login form.
# Done bar
The form submits.
# Where
- Repository: app
# Start here
src/login.py
# Sprint size
One file.
# Constraints and glossary terms
None.
# Verify and return
- Run the tests.
"""


def settings(models=("model-a", "model-b")):
    return Settings(models={"default": list(models)},
                    sprint=Sprint(budget_tokens=200000, clean_stop_share=0.85, handoff_reserve_tokens=40000),
                    omp_dispatch_config={"compaction": {"enabled": False}}, manual_skills=["grilling"])


class IsolatedTest(unittest.TestCase):
    """Each test gets its own state folder and a clean environment for the fake omp."""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.env = {"AUTODRIVER_STATE": str(self.tmp / "state"), "AUTODRIVER_OMP": FAKE_OMP,
                    "AUTODRIVER_LOCAL_PROMPTS": str(self.tmp / "prompts"), "FAKE_LOG": str(self.tmp / "omp.log")}
        self.saved = {key: os.environ.get(key) for key in
                      [*self.env, "FAKE_SCENARIO", "FAKE_RATE_LIMIT_MODEL", "FAKE_REJECT_RESUME"]}
        os.environ.update(self.env)
        goal_loop.START_CHECK_SECONDS = 0

    def tearDown(self):
        for key, value in self.saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def git_repo(self) -> pathlib.Path:
        repo = self.tmp / "app"
        repo.mkdir()
        for args in (["init", "-q", "-b", "main"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q",
                                                     "--allow-empty", "-m", "start"]):
            subprocess.run(["git", "-C", str(repo), *args], check=True)
        return repo
