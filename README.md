# autodriver

A small software factory on omp (oh-my-pi). You talk an idea through with a Root Session until it becomes an approved spec; from there, each ticket runs as an omp goal in its own git worktree, inside a token budget, and comes back as a reviewable change.

```
idea ──grilling──▶ spec ──to-tickets──▶ tickets ──autodrive dispatch──▶ omp goal per ticket ──▶ pull request ──Gate──▶ merge
       (Root Session, with you)          (Loop Start Point)                (coding agents, alone)
```

## What it keeps true

- **Briefs are complete.** A coding agent starts blind, so `autodrive dispatch` refuses a Brief that lacks a goal, a done bar, where to work, where to start, its size, its constraints or how to verify.
- **Every goal fits a Sprint.** A goal may ingest at most 200k tokens. Near the limit the agent is asked to commit what is green and write a handoff note; at the limit it is stopped.
- **One ticket, one worktree.** Parallel goals never share a checkout.
- **Capacity limits are not failures.** A rate-limited or overloaded model hands over to the role's next model.
- **Words mean one thing.** `GLOSSARY.md` holds the operator's definitions; the Root Session and every Brief use them.
- **Private words stay out.** A githook blocks commits and pushes that contain terms from a local deny list.

## Use

Needs Python 3.11+, git and omp.

```
git config core.hooksPath githooks                  # once per clone
bin/root-session ~/code/my-project                  # talk to the Root Session there
bin/autodrive brief check brief.md                  # what the Root Session runs before a dispatch
bin/autodrive dispatch login-1 ~/code/my-project brief.md --branch feat/login
```

`dispatch` prints a JSON report and exits 0 `complete`, 1 `failed`, 2 `needs_human`, 4 `budget_exhausted` or 5 when the Brief was refused.

Per machine, without touching the repository:

- `~/.local/state/autodriver/settings.local.json` overrides models or Sprint numbers from `settings.json`.
- `~/.config/autodriver/prompts/root/*.md` and `prompts/coding/*.md` are appended to the Root Session's and the coding agents' context.
- `~/.config/autodriver/deny-terms.txt` lists the private terms the githook blocks, one per line.

## Layout

| Path | What it is |
|---|---|
| `autodriver/` | the Python package behind `bin/autodrive` |
| `root/` | the Root Session's system prompt and compaction prompt |
| `rules/coding.md` | rules every coding agent gets after its Brief |
| `templates/` | the Brief and pull request templates |
| `skills/` | skills for every agent: grilling, to-spec, to-tickets, tdd |
| `root/skills/` | skills only the Root Session gets: omp-dispatch |
| `.omp/` | the Root Session's omp config and compaction extension |
| `githooks/` | the private-data check |
| `docs/concepts.md` | the software engineering ideas behind each module |

Run the tests with `python3 -m unittest discover -s tests -t .`. They use a fake omp, so omp need not be installed.
