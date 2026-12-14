---
name: omp-dispatch
description: Send one ticket to a coding agent as an omp goal with `autodrive dispatch`, then read its outcome. Use for every code change, build, test run or repository investigation.
---
<!-- omp-dispatch skill v1 -->

# Dispatching a ticket

1. Copy `templates/brief.md` from the autodriver Hub and fill every section. Save it outside the repository, for example `$AUTODRIVER_STATE/briefs/<task-id>.md`.
2. Check it: `autodrive brief check <file>`. Fix what it names.
3. Dispatch:

   ```
   autodrive dispatch <task-id> <repo> <brief-file> --branch <branch> [--role architect]
   ```

   `--branch` gives the ticket its own worktree beside the repository. Leave `--role` out for coding; use `architect` for read-only design analysis. Run independent tickets as separate dispatches at the same time.
4. Read the JSON it prints:
   - `complete` (exit 0): check the diff and the `answer` against the done bar.
   - `failed` (1): read `error`; fix the cause or the Brief.
   - `needs_human` (2): `questions` holds what the agent asked. Ask the operator, then dispatch again with the same task id and a Brief that adds the answer.
   - `budget_exhausted` (4): the slice was too big. The `handoff_note` says what is done; split the rest into new tickets.
   - `brief_refused` (5): the Brief lacks a part; nothing ran.
5. A follow-up with the same task id resumes the session. After a large session, use a new task id instead.
