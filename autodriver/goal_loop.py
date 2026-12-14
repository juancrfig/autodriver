"""Drive one omp goal over omp's RPC mode (newline-delimited JSON on stdin and stdout).

omp runs the agent. This module only starts the goal, counts the tokens it ingests, asks for a clean
stop near the Sprint budget, stops it at the budget, and reports how it ended.
"""

from __future__ import annotations

import base64
import json
import os
import select
import subprocess
import time
from dataclasses import dataclass, field

from . import budget

STARTUP_TIMEOUT_SECONDS = 120
START_CHECK_SECONDS = 2.0  # how long after creating the goal to ask omp whether a turn started
# omp's ask-style UI requests block the agent until answered; others (setWidget, notify, ...) are display only.
BLOCKING_UI_METHODS = {"ask", "form", "select", "input", "editor", "confirm"}
NO_TURN_ERROR = ("omp started no turn for the goal; check that the model has a sign-in or an API key "
                 "(run omp once by hand to see why)")
OUTCOMES = {"complete": 0, "failed": 1, "needs_human": 2, "budget_exhausted": 4}
HANDOFF_STEER = (
    "You are close to this Sprint's token budget. Commit what is green on the current branch, then reply with a "
    "handoff note: what is done, what is left, the files and functions to start from, and any failing check."
)
_EVENTS = ["goal_updated", "turn_end", "message_end", "session_settled", "extension_ui_request"]


class RpcError(RuntimeError):
    """omp exited, sent something unreadable, or rejected a command."""


@dataclass
class Result:
    outcome: str = "failed"
    error: str | None = None
    tokens: int = 0
    turns: int = 0
    answer: str | None = None
    handoff_note: str | None = None
    questions: list = field(default_factory=list)

    @property
    def exit_code(self) -> int:
        return OUTCOMES[self.outcome]


class GoalLoop:
    def __init__(self, command: list[str], objective: str, token_budget: int, steer_at: int,
                 env: dict | None = None, cwd: str | None = None, start_check_seconds: float | None = None):
        self.objective = objective
        self.token_budget = token_budget
        self.steer_at = steer_at
        self.start_check_seconds = START_CHECK_SECONDS if start_check_seconds is None else start_check_seconds
        self._turn_seen = False
        self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        env=env, cwd=cwd)
        self._buffer = b""
        self._chunks: dict[str, dict] = {}
        self._request_id = 0
        self._started = False
        self._steered = False
        self._steer_due = False
        self._pending_output = 0
        self._settled = False
        self.result = Result(outcome="")

    # Reading frames -------------------------------------------------------------------------------

    def _read_line(self) -> bytes:
        deadline = None if self._started else time.monotonic() + STARTUP_TIMEOUT_SECONDS
        assert self.process.stdout is not None
        while b"\n" not in self._buffer:
            timeout = None if deadline is None else deadline - time.monotonic()
            if timeout is not None and timeout <= 0:
                raise RpcError(f"omp sent nothing for {STARTUP_TIMEOUT_SECONDS}s while starting")
            readable, _, _ = select.select([self.process.stdout], [], [], timeout)
            if not readable:
                continue
            data = os.read(self.process.stdout.fileno(), 65536)
            if not data:
                raise RpcError(f"omp closed its output (exit {self.process.poll()})")
            self._buffer += data
        line, self._buffer = self._buffer.split(b"\n", 1)
        return line

    def _read_frame(self) -> dict:
        while True:
            try:
                frame = json.loads(self._read_line())
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                raise RpcError(f"unreadable omp frame: {error}") from error
            if not isinstance(frame, dict):
                raise RpcError("omp frame is not an object")
            if frame.get("type") != "rpc_chunk":
                return frame
            whole = self._add_chunk(frame)
            if whole is not None:
                return whole

    def _add_chunk(self, frame: dict) -> dict | None:
        """omp splits large frames into base64 chunks; return the frame once every chunk is in."""
        chunk_id, count, index = frame.get("chunkId"), frame.get("count"), frame.get("index")
        if not isinstance(chunk_id, str) or not isinstance(count, int) or not isinstance(index, int):
            raise RpcError("malformed omp chunk")
        parts = self._chunks.setdefault(chunk_id, {})
        try:
            parts[index] = base64.b64decode(frame.get("data", ""), validate=True)
        except ValueError as error:
            raise RpcError("malformed omp chunk data") from error
        if len(parts) < count:
            return None
        del self._chunks[chunk_id]
        try:
            whole = json.loads(b"".join(parts[i] for i in range(count)))
        except (KeyError, UnicodeDecodeError, json.JSONDecodeError) as error:
            raise RpcError("omp chunks do not form a frame") from error
        if not isinstance(whole, dict):
            raise RpcError("omp chunked frame is not an object")
        return whole

    # Commands -------------------------------------------------------------------------------------

    def _send(self, payload: dict) -> None:
        assert self.process.stdin is not None
        self.process.stdin.write((json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8"))
        self.process.stdin.flush()

    def _command(self, command: dict) -> dict:
        """Send a command and handle events until omp answers it."""
        self._request_id += 1
        request_id = str(self._request_id)
        self._send({**command, "id": request_id})
        while True:
            frame = self._read_frame()
            if frame.get("type") == "response" and frame.get("id") == request_id:
                if frame.get("success") is not True:
                    raise RpcError(str(frame.get("error") or f"omp rejected {command['type']}"))
                data = frame.get("data")
                return data if isinstance(data, dict) else {}
            self._event(frame)

    # Events ---------------------------------------------------------------------------------------

    def _stop(self, outcome: str, error: str | None = None) -> None:
        """Record how the goal ended; the first outcome stands."""
        if not self.result.outcome:
            self.result.outcome, self.result.error = outcome, error

    def _event(self, frame: dict) -> None:
        kind = frame.get("type")
        if not self._started:
            if kind == "prompt_result" and frame.get("status") == "error":
                raise RpcError(_error_text(frame.get("error")))
            return
        if kind in ("message_end", "turn_end"):
            self._turn_seen = True
        if kind == "message_end":
            self._on_message(frame.get("message"))
        elif kind == "turn_end":
            self.result.turns += 1
            if self._steer_due and not self._steered:
                self._steered = True
                self.result.answer = None
                self._send({"type": "steer", "message": HANDOFF_STEER})
            elif self._steered and self.result.answer:
                self.result.handoff_note = self.result.answer.strip()
                self._stop("budget_exhausted", "clean stop at the Sprint budget")
        elif kind == "goal_updated":
            goal = (frame.get("state") or {}).get("goal") or frame.get("goal") or {}
            if isinstance(goal, dict) and goal.get("status") == "complete":
                self._stop("complete")
        elif kind == "extension_ui_request" and frame.get("method") in BLOCKING_UI_METHODS:
            self.result.questions.append({key: frame[key] for key in ("method", "title", "message", "questions",
                                                                      "options") if key in frame})
            self._ui_request_id = frame.get("id")
            self._stop("needs_human", "the agent asked for a human decision")
        elif kind == "session_settled":
            self._settled = True
            if self.result.outcome == "complete":
                return
            if self._steered and self.result.answer:
                self.result.handoff_note = self.result.answer.strip()
                self._stop("budget_exhausted", "clean stop at the Sprint budget")
            self._stop("failed", "the goal settled without completing")
        elif kind == "prompt_result" and frame.get("status") == "error":
            self._stop("failed", _error_text(frame.get("error")))

    def _on_message(self, message: object) -> None:
        if not isinstance(message, dict) or message.get("role") != "assistant":
            return
        if message.get("stopReason") == "error":
            self._stop("failed", str(message.get("errorMessage") or "the assistant turn failed"))
        counted = budget.ingested(message.get("usage") or {})
        if counted is not None:
            fresh, output = counted
            self.result.tokens += fresh
            self._pending_output = output
            if self.result.tokens >= self.token_budget:
                self._stop("budget_exhausted", f"Sprint budget of {self.token_budget} tokens reached")
            elif self.result.tokens >= self.steer_at:
                self._steer_due = True
        text = "".join(block.get("text", "") for block in message.get("content") or []
                       if isinstance(block, dict) and block.get("type") == "text")
        if text:
            self.result.answer = text

    # Running --------------------------------------------------------------------------------------

    def run(self) -> Result:
        try:
            if self._read_frame().get("type") != "ready":
                raise RpcError("omp did not start with a ready frame")
            self._command({"type": "set_auto_compaction", "enabled": False})
            self._command({"type": "set_ask_dialog", "enabled": True})
            self._command({"type": "set_event_filter", "events": _EVENTS})
            current = self._command({"type": "goal", "op": "get"})
            goal = current.get("goal") or (current.get("state") or {}).get("goal")
            if isinstance(goal, dict) and goal.get("status") not in ("complete", "dropped"):
                self._command({"type": "goal", "op": "drop"})  # a follow-up replaces the old goal
            self._started = True
            self._command({"type": "goal", "op": "create", "objective": self.objective})
            self._check_turn_started()
            while not self.result.outcome or (self.result.outcome == "complete" and not self._settled):
                self._event(self._read_frame())
            self._wind_down()
        except (OSError, RpcError) as error:
            self._stop("failed", str(error))
        finally:
            self._close()
        self.result.tokens += self._pending_output  # the last call's output, counted once
        return self.result

    def _check_turn_started(self) -> None:
        """omp reports a failed goal turn (no API key, for one) only in its log, so ask whether a turn is running."""
        time.sleep(self.start_check_seconds)
        state = self._command({"type": "get_state"})
        if (not self.result.outcome and not self._turn_seen and state.get("isSettled") is True
                and not state.get("isStreaming")):
            self._stop("failed", NO_TURN_ERROR)

    def _wind_down(self) -> None:
        """Leave the session quiet: answer a pending question, stop a running goal, fetch the final text."""
        outcome = self.result.outcome
        if outcome == "needs_human" and getattr(self, "_ui_request_id", None):
            self._send({"type": "extension_ui_response", "id": self._ui_request_id, "cancelled": True})
        if outcome in ("needs_human", "budget_exhausted"):
            for command in ({"type": "abort"}, {"type": "goal", "op": "drop"}):
                try:
                    self._command(command)
                except RpcError:
                    pass
        if outcome == "complete":
            try:
                self.result.answer = self._command({"type": "get_last_assistant_text"}).get("text") or self.result.answer
            except RpcError:
                pass

    def _close(self) -> None:
        if self.process.stdin is not None:
            self.process.stdin.close()
        try:
            self.process.wait(timeout=30)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        if self.result.outcome == "complete" and self.process.returncode not in (0, None):
            self.result.outcome, self.result.error = "failed", f"omp exited with status {self.process.returncode}"
        if not self.result.outcome:
            self.result.outcome, self.result.error = "failed", self.result.error or "omp ended without an outcome"


def _error_text(error: object) -> str:
    if isinstance(error, dict):
        return str(error.get("message") or "omp prompt failed")
    return str(error or "omp prompt failed")
