"""`autodrive`: the command the Root Session and the githooks call."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

from . import brief, context, dispatch, settings


def _dispatch(args: argparse.Namespace) -> int:
    brief_text = pathlib.Path(args.brief_file).read_text(encoding="utf-8")
    try:
        report = dispatch.run(args.task_id, pathlib.Path(args.repo), brief_text, settings.load(),
                              branch=args.branch, role=args.role)
    except (dispatch.DispatchError, settings.SettingsError) as error:
        print(f"dispatch: {error}", file=sys.stderr)
        return 1
    print(dispatch.as_json(report))
    return report.exit_code


def _brief_check(args: argparse.Namespace) -> int:
    checked = brief.check(pathlib.Path(args.file).read_text(encoding="utf-8"))
    if checked.ok:
        print(f"brief v{checked.version}: ok")
        return 0
    for problem in checked.problems():
        print(f"brief: {problem}", file=sys.stderr)
    return dispatch.BRIEF_REFUSED


def _root_prompt(args: argparse.Namespace) -> int:
    text = context.root_prompt()
    if args.output:
        pathlib.Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(args.output).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


def _omp_config(args: argparse.Namespace) -> int:
    loaded = settings.load()
    config = (dispatch.omp_config(loaded) if args.kind == "dispatch"
              else {"skills": {"customDirectories": [str(context.HUB / "skills"), str(context.HUB / "root" / "skills")],
                               "manualSkills": list(loaded.manual_skills)}})
    print(json.dumps(config, indent=2))
    return 0


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="autodrive", description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)

    run = commands.add_parser("dispatch", help="run one Brief as an omp goal")
    run.add_argument("task_id")
    run.add_argument("repo", help="the repository the agent works in")
    run.add_argument("brief_file")
    run.add_argument("--branch", help="work in this branch's own worktree beside the repository")
    run.add_argument("--role", help="model role from settings.json (default: default)")
    run.set_defaults(handler=_dispatch)

    check = commands.add_parser("brief", help="check a Brief before dispatching it")
    check.add_argument("action", choices=["check"])
    check.add_argument("file")
    check.set_defaults(handler=_brief_check)

    prompt = commands.add_parser("root-prompt", help="print the Root Session's Base Context")
    prompt.add_argument("--output", help="write it to this file instead")
    prompt.set_defaults(handler=_root_prompt)

    config = commands.add_parser("omp-config", help="print an omp config overlay")
    config.add_argument("kind", choices=["root", "dispatch"])
    config.set_defaults(handler=_omp_config)
    return root


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    return args.handler(args)
