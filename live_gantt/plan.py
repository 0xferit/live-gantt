"""Publish a Codex session's plan by printing it, so Codex records it in its own transcript.

Codex has no task tool with metadata. The live-gantt skill runs this command with the whole plan;
Codex stores the command's output with the session, where the chart reads it. Nothing is written
and no connection is made, so the command also works inside Codex's read-only sandbox.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from .freshness import assess
from .sources import LIST_ID, TASK_STATUSES, SourceStore

MODULE = "live_gantt.plan"
MARKER = "live-gantt-plan-v1 "
MAX_TASKS = 256
MAX_PLAN_CHARACTERS = 64 * 1024
UNAVAILABLE_SUFFIX = "unavailable"
USAGE = f"usage: python3 -B -m live_gantt.python_support {MODULE} '{{\"tasks\": [...]}}'"


def _documents(value):
    """Return a plan's task documents, or raise ValueError naming the first structural problem."""
    tasks = value.get("tasks") if isinstance(value, dict) else None
    if not isinstance(tasks, list) or len(tasks) > MAX_TASKS:
        raise ValueError(f"the plan must be an object with a `tasks` list of at most {MAX_TASKS} tasks")
    seen = set()
    for position, task in enumerate(tasks, 1):
        if not isinstance(task, dict):
            raise ValueError(f"task {position} must be an object")
        identifier = task.get("id")
        if not isinstance(identifier, str) or not LIST_ID.fullmatch(identifier) or identifier in seen:
            raise ValueError(f"task {position} needs a unique text `id`, such as \"{position}\"")
        seen.add(identifier)
        if not isinstance(task.get("subject"), str) or not task["subject"].strip():
            raise ValueError(f"task {identifier} needs a `subject`")
        if task.get("status") not in TASK_STATUSES:
            raise ValueError(f"task {identifier} needs a `status` of pending, in_progress or completed")
    return tasks


def published_tasks(item):
    """Return the task documents a finished Codex command published, or None for any other item."""
    if (not isinstance(item, dict) or item.get("type") != "CommandExecution" or item.get("exit_code") != 0
            or not isinstance(item.get("command"), list) or not isinstance(item.get("aggregated_output"), str)):
        return None
    if not any(isinstance(part, str) and MODULE in part for part in item["command"]):
        return None
    for line in reversed(item["aggregated_output"].splitlines()):
        if line.startswith(MARKER) and len(line) <= MAX_PLAN_CHARACTERS:
            try:
                return _documents(json.loads(line.removeprefix(MARKER)))
            except (ValueError, TypeError, RecursionError):
                return None
    return None


def _problems(documents, now):
    """Return the values that must be fixed before publishing, and advice about a stale plan."""
    store, directory = SourceStore(Path.cwd()), Path.cwd()
    identifiers = {document["id"] for document in documents}
    errors, tasks = [], []
    for document in documents:
        warnings = []
        task = store.normalize_task(document, directory, lambda _: None, warnings, updated=now.isoformat())
        tasks.append(task)
        errors += [f"task {task['id']}: {warning}" for warning in warnings if not warning.endswith(UNAVAILABLE_SUFFIX)]
        errors += [f"task {task['id']}: blockedBy names unknown task {blocker}"
                   for blocker in task["blockedBy"] if blocker not in identifiers]
    return errors, [finding["message"] for finding in assess(tasks, None, now)["findings"]]


def main(arguments=None):
    """Validate one plan and print it for the transcript, then print advice Codex can act on."""
    arguments = sys.argv[1:] if arguments is None else arguments
    if len(arguments) != 1:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        documents = _documents(json.loads(arguments[0]))
        errors, advice = _problems(documents, datetime.now(timezone.utc))
        line = MARKER + json.dumps({"tasks": documents}, separators=(",", ":"), allow_nan=False)
        if len(line) > MAX_PLAN_CHARACTERS:
            errors.append(f"the plan is longer than {MAX_PLAN_CHARACTERS} characters; shorten descriptions")
    except (ValueError, TypeError, RecursionError) as error:
        errors = [str(error)]
    if errors:
        print("Plan not published. Fix:\n" + "\n".join(f"- {error}" for error in errors), file=sys.stderr)
        return 1
    print(line)
    print(f"Published {len(documents)} task(s) to Live Gantt.")
    if advice:
        print("Fix these and publish again:\n" + "\n".join(f"- {message}" for message in advice))
    return 0


if __name__ == "__main__":
    sys.exit(main())
