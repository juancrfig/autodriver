# Working on autodriver

- Read `GLOSSARY.md` first and use its words.
- Run `python3 -m unittest discover -s tests -t .` before every commit; add a test with every behavior change. The tests drive `tests/fake_omp.py`, never a real omp.
- Prompt, rule, template and skill files carry a version marker on their first line (`<!-- brief v1 -->`). Raise it when you change the file's meaning.
- Keep the package small: one module per idea, pure functions where possible (`budget.py`, `brief.py`, `models.py`), side effects at the edges (`goal_loop.py`, `worktree.py`, `dispatch.py`).
- Nothing from a private or client project goes in this repository. The githook in `githooks/` enforces a local deny list; set it up with `git config core.hooksPath githooks`.
- A change goes: an issue, a branch, a pull request that closes the issue. The operator merges.
