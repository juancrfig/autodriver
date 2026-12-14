"""Run one coding task as an omp goal: check the Brief, pick the worktree, try each model, report how it ended.

The first dispatch of a task id starts an omp session in state/omp-sessions/<task-id>; later ones continue
it, so a follow-up keeps the agent's context. A capacity refusal moves to the role's next model.
"""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import tempfile
from dataclasses import asdict, dataclass

from . import brief, budget, context, models, worktree
from .goal_loop import GoalLoop, Result
from .paths import HUB, state_dir
from .settings import Settings

BRIEF_REFUSED = 5
_TASK_ID_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-")


class DispatchError(RuntimeError):
    """The dispatch could not start: a bad task id, a missing omp, a busy worktree."""


@dataclass
class Report:
    task_id: str
    workdir: str
    model: str | None
    outcome: str
    exit_code: int
    tokens: int
    turns: int
    error: str | None = None
    answer: str | None = None
    handoff_note: str | None = None
    questions: list | None = None
    fallbacks: list | None = None


def omp_config(settings: Settings, hub: pathlib.Path = HUB) -> dict:
    """The config layered over the user's own for coding agents: dispatch limits plus the Hub's skills."""
    config = json.loads(json.dumps(settings.omp_dispatch_config))
    skills = config.setdefault("skills", {})
    skills["customDirectories"] = [str(hub / "skills")] + list(skills.get("customDirectories", []))
    skills["manualSkills"] = list(settings.manual_skills)
    return config


def omp_command(model: str, workdir: pathlib.Path, session_dir: pathlib.Path, config_path: pathlib.Path,
                resume: bool) -> list[str]:
    command = [os.environ.get("AUTODRIVER_OMP", "omp"), "--mode", "rpc-ui", "--cwd", str(workdir),
               "--session-dir", str(session_dir), "--model", model, "--config", str(config_path)]
    return command + (["--continue"] if resume else [])


def run(task_id: str, repo: pathlib.Path, brief_text: str, settings: Settings, branch: str | None = None,
        role: str | None = None, hub: pathlib.Path = HUB) -> Report:
    if not task_id or not set(task_id) <= _TASK_ID_CHARS:
        raise DispatchError("task id may hold only letters, digits, dot, dash and underscore")
    checked = brief.check(brief_text)
    if not checked.ok:
        return Report(task_id, str(repo), None, "brief_refused", BRIEF_REFUSED, 0, 0,
                      error="; ".join(checked.problems()))
    if shutil.which(os.environ.get("AUTODRIVER_OMP", "omp")) is None:
        raise DispatchError("omp is not on PATH; install it or set AUTODRIVER_OMP")

    state = state_dir()
    try:
        workdir = worktree.ensure(repo, branch) if branch else repo.resolve()
    except worktree.WorktreeError as error:
        raise DispatchError(str(error)) from error
    session_dir = state / "omp-sessions" / task_id
    session_dir.mkdir(parents=True, exist_ok=True)
    objective = context.coding_message(brief_text, hub)
    sprint = settings.sprint
    steer_at = budget.clean_stop_threshold(sprint.budget_tokens, sprint.clean_stop_share,
                                           sprint.handoff_reserve_tokens)

    try:
        with worktree.locked(workdir, state / "locks", task_id), \
                tempfile.TemporaryDirectory(prefix="autodriver-omp-") as config_dir:
            config_path = pathlib.Path(config_dir) / "dispatch.yml"
            config_path.write_text(json.dumps(omp_config(settings, hub), indent=2) + "\n", encoding="utf-8")
            report = _run_models(task_id, workdir, session_dir, config_path, objective, settings.models_for(role),
                                 sprint.budget_tokens, steer_at)
    except worktree.WorktreeError as error:
        raise DispatchError(str(error)) from error
    if report.handoff_note:
        _save_handoff(state, task_id, report.handoff_note)
    return report


def _run_models(task_id: str, workdir: pathlib.Path, session_dir: pathlib.Path, config_path: pathlib.Path,
                objective: str, candidates: list[str], token_budget: int, steer_at: int) -> Report:
    fallbacks: list[dict] = []
    result, model = Result(), None
    for model in candidates:
        resume = any(session_dir.iterdir())
        result = GoalLoop(omp_command(model, workdir, session_dir, config_path, resume), objective,
                          token_budget, steer_at).run()
        if resume and models.rejected_cross_model_resume(result.error):
            fallbacks.append({"model": model, "reason": "omp would not resume another model's session"})
            result = GoalLoop(omp_command(model, workdir, session_dir, config_path, False), objective,
                              token_budget, steer_at).run()
        reason = models.fallback_reason(result.error) if result.outcome == "failed" else None
        if reason is None:
            break
        fallbacks.append({"model": model, "reason": reason})
    return Report(task_id, str(workdir), model, result.outcome, result.exit_code, result.tokens, result.turns,
                  error=result.error, answer=result.answer, handoff_note=result.handoff_note,
                  questions=result.questions or None, fallbacks=fallbacks or None)


def _save_handoff(state: pathlib.Path, task_id: str, note: str) -> pathlib.Path:
    folder = state / "handoffs"
    folder.mkdir(parents=True, exist_ok=True)
    number = 1 + sum(1 for _ in folder.glob(f"{task_id}-*.md"))
    path = folder / f"{task_id}-{number}.md"
    path.write_text(note.rstrip() + "\n", encoding="utf-8")
    return path


def as_json(report: Report) -> str:
    return json.dumps({key: value for key, value in asdict(report).items() if value is not None}, indent=2)
