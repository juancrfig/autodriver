# The ideas behind each module

autodriver is small on purpose, so each module can be read as an example of one software engineering idea.

| Module | Idea | Where to read about it |
|---|---|---|
| `budget.py`, `brief.py`, `models.py` | **Functional core, imperative shell.** The rules are pure functions with no I/O, so they are trivial to test; the code that talks to processes and files stays thin. | Gary Bernhardt, "Boundaries" (talk) |
| `brief.py` | **Validate at the boundary / design by contract.** A dispatch refuses bad input before anything expensive starts, and says exactly what is missing. | *The Pragmatic Programmer*, "Design by Contract" and "Dead Programs Tell No Lies" |
| `settings.py` | **Configuration as data, fail fast.** One file, one local override, checked once at load time instead of everywhere it is used. | *The Pragmatic Programmer*, "Parameterize Your App Using External Configuration" |
| `goal_loop.py` | **A protocol client and a state machine.** omp speaks newline-delimited JSON; the loop frames messages, joins chunked ones, and moves between states on events. | *Computer Networking: A Top-Down Approach*, application-layer protocols; any text on finite state machines |
| `goal_loop.py` | **Timeouts and process lifecycle.** Every wait has a bound at startup; the child process is always closed, and killed if it will not exit. | *Release It!*, "Timeouts"; *The Linux Programming Interface*, process creation and termination |
| `models.py`, `dispatch.py` | **Graceful degradation.** Only capacity errors fall back to another model; real errors surface. | *Release It!*, stability patterns |
| `worktree.py` | **Isolation and mutual exclusion.** Each ticket gets its own checkout; an advisory file lock stops two dispatches in one worktree. | *Operating Systems: Three Easy Pieces*, locks; `man 2 flock` |
| `dispatch.py` | **Seams.** `AUTODRIVER_OMP` and `AUTODRIVER_STATE` let the tests swap omp and the state folder without changing the code. | *Working Effectively with Legacy Code*, ch. 4 "The Seam Model" |
| `tests/fake_omp.py` | **Test doubles.** A fake speaks the real protocol, so the tests exercise the real loop end to end. | `skills/tdd/mocking.md`; Martin Fowler, "Mocks Aren't Stubs" |
| `githooks/private_data_check.py` | **Parsing a format you do not own.** It reads git's unified diff to find added lines, and never prints what it matched. | `git help diff`, "Generating patch text" |
