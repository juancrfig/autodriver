#!/usr/bin/env python3
"""A stand-in for `omp --mode rpc-ui`: answers every command and plays one scenario after the goal starts.

FAKE_SCENARIO picks the scenario; FAKE_RATE_LIMIT_MODEL makes that model fail as rate limited;
FAKE_REJECT_RESUME makes `--continue` with another model fail; FAKE_LOG receives one JSON line per start.
"""

import base64
import json
import os
import sys

args = sys.argv[1:]
model = args[args.index("--model") + 1] if "--model" in args else ""
if os.environ.get("FAKE_LOG"):
    with open(os.environ["FAKE_LOG"], "a", encoding="utf-8") as log:
        log.write(json.dumps({"model": model, "resume": "--continue" in args, "args": args}) + "\n")
scenario = os.environ.get("FAKE_SCENARIO", "complete")


def send(frame):
    sys.stdout.write(json.dumps(frame) + "\n")
    sys.stdout.flush()


def send_chunked(frame):
    data = json.dumps(frame).encode()
    parts = [data[i:i + 10] for i in range(0, len(data), 10)]
    for index, part in enumerate(parts):
        send({"type": "rpc_chunk", "chunkId": "c1", "count": len(parts), "index": index,
              "byteLength": len(part), "data": base64.b64encode(part).decode()})


def assistant(text="", tokens=(0, 0, 0), stop="stop", error=None):
    message = {"role": "assistant", "content": [{"type": "text", "text": text}] if text else [],
               "usage": {"input": tokens[0], "cacheWrite": tokens[1], "output": tokens[2]}, "stopReason": stop}
    if error:
        message["errorMessage"] = error
    send({"type": "message_end", "message": message})


def play():
    if model == os.environ.get("FAKE_RATE_LIMIT_MODEL"):
        assistant(stop="error", error="429 rate_limit_error: slow down")
        send({"type": "turn_end"})
        return
    if scenario == "complete" or scenario == "chunked":
        assistant("working", (800, 200, 50))
        send({"type": "turn_end"})
        send({"type": "goal_updated", "state": {"goal": {"status": "complete"}}})
        send({"type": "session_settled"})
    elif scenario == "handoff":
        assistant("halfway", (150000, 20000, 1000))
        send({"type": "turn_end"})
    elif scenario == "hard_budget":
        assistant("too much", (190000, 20000, 1000))
        send({"type": "turn_end"})
    elif scenario == "ask":
        assistant("I need a decision", (1000, 0, 10))
        send({"type": "extension_ui_request", "id": "q1", "method": "ask", "title": "Which database?",
              "options": ["sqlite", "postgres"]})
    elif scenario == "widget":
        send({"type": "extension_ui_request", "id": "w1", "method": "setWidget", "widgetKey": "status"})
        assistant("working", (800, 200, 50))
        send({"type": "turn_end"})
        send({"type": "goal_updated", "state": {"goal": {"status": "complete"}}})
        send({"type": "session_settled"})
    elif scenario == "settles":
        assistant("gave up", (1000, 0, 10))
        send({"type": "turn_end"})
        send({"type": "session_settled"})


send({"type": "ready"})
send({"type": "extension_ui_request", "id": "w0", "method": "setWidget", "widgetKey": "status"})
for line in sys.stdin:
    command = json.loads(line)
    kind = command.get("type")
    if kind == "steer":
        assistant("Handoff: login form done, tests green. Left: error messages.", (1000, 0, 200))
        send({"type": "turn_end"})
        continue
    if kind == "extension_ui_response":
        continue
    if kind == "goal" and command.get("op") == "get":
        send({"type": "response", "id": command["id"], "success": True, "data": {"goal": None}})
        continue
    if kind == "goal" and command.get("op") == "create":
        if "--continue" in args and os.environ.get("FAKE_REJECT_RESUME"):
            send({"type": "response", "id": command["id"], "success": True})
            assistant(stop="error", error="Cannot continue history from a different model")
            send({"type": "turn_end"})
            continue
        response = {"type": "response", "id": command["id"], "success": True}
        (send_chunked if scenario == "chunked" else send)(response)
        play()
        continue
    data = {"text": "All done: the form validates."} if kind == "get_last_assistant_text" else {}
    if kind == "get_state":
        data = {"isSettled": scenario == "no_turn", "isStreaming": False}
    send({"type": "response", "id": command["id"], "success": True, "data": data})
