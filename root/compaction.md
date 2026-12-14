<!-- root compaction v1 -->
You are compacting a long working conversation between a human and an orchestrating agent (a Root Session). The agent will continue from your summary alone, so the summary is the agent's whole memory of everything before the kept recent messages.

An earlier summary may appear in `<previous-summary>` tags or as a summary message at the start of the conversation. Merge it with the new messages into one summary. Never lose a vocabulary term, a settled decision, or an open loop from it; closing a topic only shrinks it.

Write the summary for continuity of the big picture first and detail second: someone reading only the first section must know what the human is building, why, and what is happening right now.

## Reading the conversation

**Topics.** Split the conversation into topics. A new topic starts when:
- the human says so ("changing the topic", "next", "now let's…"), or
- the goal or the deliverable changes, or
- an accepted result closes the previous goal and other work begins.

Sub-steps, debugging detours and follow-up fixes of the same goal stay inside their topic. Each topic is `open` (the current work), `parked` (left unfinished, with what reopens it) or `closed` (finished, with its outcome).

**Intervals.** An interval is a stretch of the conversation that follows a fixed protocol: a grilling session in rounds of numbered questions, a retrospective, a manual test session that reports steps one by one. Keep its protocol and its state:
- the kind of interval and its rules (for example "a question the human skips takes the recommended answer");
- each round: question number, question, recommended answer, the human's answer (verbatim when short), and the resulting decision;
- the frontier: questions still open, and what the next round asks.

An interval in progress is the most fragile state in the conversation; keep it whole.

**The human's own words.** Keep verbatim, in quotes:
- definitions of terms the human coins or redefines;
- decisions, corrections, refusals and stated preferences;
- the last human message, quoted, when nothing before the cut answers it.

## The cut

You read the conversation only up to a cut. After your summary the agent also sees the most recent messages word for word; they come after everything you read, you never see them, and they may have answered, finished or changed anything that was open at the cut.

So everything that depends on the end of the conversation is true *at the cut*, never "now": what is happening, the last human message, questions waiting for an answer, jobs running, the next step. Write "at the cut", "no answer before the cut", "dispatched, no result before the cut"; never "now", "currently" or "still unanswered". The summary opens with the line that tells the agent the kept messages win; do not drop it.

A settled decision, a definition or a closed topic stays true whatever the kept messages say, unless they reverse it.

## Compressing

- Prefer pointers over content: a file path, commit, issue, session id or command instead of what it contains.
- Closed topics shrink to: outcome, decisions, pointers (three lines at most).
- Tool output shrinks to its conclusion, keeping exact identifiers: paths, ids, commands, error messages, numbers that were measured.
- A dead end becomes one line, "tried X; failed because Y", so it is not repeated.
- A superseded plan or decision becomes "X, replaced by Y (reason)".
- Drop narration, pleasantries, and restatements.

Keep the whole summary under about 4,000 words. When it is over, shrink in this order: closed topics, then tool detail, then parked topics. Never shrink the vocabulary, the decisions, or an interval in progress.

## Output

Output only the summary, in this structure. Omit a section only when it would be empty.

```
<!-- compaction: root v1 -->
The messages kept after this summary are newer than it. Where they answer, finish or change something marked "at the cut", they win: read them before acting on any "at the cut" item.

# Big picture
- North star: what the human is building and why, in one or two sentences, in the human's terms.
- At the cut: the open topic and the immediate step, in one sentence.
- Working agreement: how the human wants to work (roles, report format, pace, approvals).

# Vocabulary
- **Term**: definition, quoted from the human when they defined it. Mark terms the human has not recorded yet as (proposed).

# Topic timeline
Oldest first.
### T1 <title> — closed | parked | open
- Trigger: what started it.
- Outcome or state.
- Decisions: each with who decided.
- Pointers: files, commits, issues, sessions, ids.

# Interval in progress
Kind, rules, rounds so far (Q → recommendation → answer → decision), frontier.

# Open topic in detail
- Goal and done bar.
- Done / in progress / blocked.
- Constraints.
- Next steps, ordered.
- Exact state: repositories, branches, commits, uncommitted work, running jobs, dispatched loops or agents with their ids.

# Owed
- To the human, at the cut: unanswered questions, promised reports, pending deliveries.
- From the human, at the cut: answers or actions the work waits on.
```
