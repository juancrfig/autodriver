import os
import pathlib
import subprocess
import sys

from tests.helpers import IsolatedTest

HOOK = pathlib.Path(__file__).parents[1] / "githooks" / "private_data_check.py"


class PrivateDataCheckTest(IsolatedTest):
    def setUp(self):
        super().setUp()
        self.home = self.tmp / "home"
        (self.home / ".config" / "autodriver").mkdir(parents=True)
        (self.home / ".config" / "autodriver" / "deny-terms.txt").write_text("# comment\nSecretCorp\n")
        self.repo = self.git_repo()

    def hook(self, mode="pre-commit"):
        return subprocess.run([sys.executable, str(HOOK), mode], cwd=self.repo, capture_output=True, text=True,
                              env={**os.environ, "HOME": str(self.home)})

    def stage(self, text):
        (self.repo / "notes.md").write_text(text)
        subprocess.run(["git", "-C", str(self.repo), "add", "notes.md"], check=True)

    def test_blocks_a_denied_term_without_printing_it(self):
        self.stage("we ship to secretcorp next week\n")
        result = self.hook()
        self.assertEqual(result.returncode, 1)
        self.assertIn("notes.md:1", result.stderr)
        self.assertNotIn("secretcorp", result.stderr.casefold())

    def test_allows_clean_lines(self):
        self.stage("nothing private here\n")
        self.assertEqual(self.hook().returncode, 0)
