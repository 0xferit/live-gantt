from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from live_gantt import plan
from live_gantt.codex import CodexSourceStore
from live_gantt.providers import ProviderStore
from live_gantt.schedule import project
from live_gantt.server import Monitor


REPOSITORY = Path(__file__).resolve().parents[1]
SESSION = "11111111-1111-4111-8111-111111111111"
CHILD = "22222222-2222-4222-8222-222222222222"
ESTIMATE = {"low": 1, "likely": 2, "high": 3}
COMMAND = "python3 -B -m live_gantt.python_support live_gantt.plan '{}'"


def task(identifier="1", status="pending", blocked_by=(), **metadata):
    return {"id": identifier, "subject": f"Task {identifier}", "status": status, "blockedBy": list(blocked_by),
            "metadata": {"estimate": ESTIMATE, "lane": "Build", **metadata}}


def run(document):
    output, errors = io.StringIO(), io.StringIO()
    with redirect_stdout(output), redirect_stderr(errors):
        code = plan.main([document if isinstance(document, str) else json.dumps(document)])
    return code, output.getvalue(), errors.getvalue()


def execution(output, command=COMMAND, exit_code=0):
    return {"type": "CommandExecution", "command": ["/bin/zsh", "-lc", command],
            "aggregated_output": output, "exit_code": exit_code}


class PlanCommandTests(unittest.TestCase):
    def test_command_prints_a_plan_the_reader_recovers(self):
        tasks = [task("1", "in_progress", progress=25), task("2", blocked_by=["1"])]
        code, output, errors = run({"tasks": tasks})
        self.assertEqual((code, errors), (0, ""))
        self.assertIn("Published 2 task(s)", output)
        self.assertEqual(plan.published_tasks(execution(f"earlier output\n{output}")), tasks)

    def test_command_works_through_the_interpreter_launcher_without_writing(self):
        with tempfile.TemporaryDirectory() as home:
            result = subprocess.run(
                [sys.executable, "-B", "-m", "live_gantt.python_support", plan.MODULE, json.dumps({"tasks": [task()]})],
                cwd=REPOSITORY, env={"HOME": home, "PATH": "/usr/bin:/bin"}, capture_output=True, text=True, check=False)
            self.assertEqual((result.returncode, result.stderr), (0, ""))
            self.assertTrue(result.stdout.startswith(plan.MARKER))
            self.assertEqual(list(Path(home).iterdir()), [])

    def test_invalid_plans_are_never_published_and_name_the_problem(self):
        cases = {
            "{": "Fix", "[]": "`tasks` list", '{"tasks":[1]}': "task 1 must be an object",
            json.dumps({"tasks": [task(), task()]}): "unique text `id`",
            json.dumps({"tasks": [{"id": "1", "status": "pending"}]}): "`subject`",
            json.dumps({"tasks": [task(status="done")]}): "`status`",
            json.dumps({"tasks": [task(estimate={"low": 3})]}): "task 1: estimate requires",
            json.dumps({"tasks": [task(progress=140)]}): "task 1: progress must be",
            json.dumps({"tasks": [task(blocked_by=["9"])]}): "unknown task 9",
            json.dumps({"tasks": [{**task(), "description": "x" * plan.MAX_PLAN_CHARACTERS}]}): "longer than",
        }
        for document, problem in cases.items():
            with self.subTest(problem=problem):
                code, output, errors = run(document)
                self.assertEqual((code, output), (1, ""))
                self.assertIn(problem, errors)

    def test_stale_plan_is_published_with_advice(self):
        code, output, _ = run({"tasks": [{"id": "1", "subject": "Build", "status": "in_progress"}]})
        self.assertEqual(code, 0)
        self.assertIn("Fix these and publish again", output)
        self.assertIn("estimate", output)
        self.assertIn("progress", output)

    def test_only_a_successful_plan_command_counts_as_a_publication(self):
        output = run({"tasks": [task()]})[1]
        rejected = (None, [], {"type": "FileChange"}, execution(output, exit_code=1), execution(output, "cat notes.txt"),
                    execution("no marker"), execution(plan.MARKER + "{"), execution(plan.MARKER + '{"tasks":[{}]}'),
                    {**execution(output), "command": None}, {**execution(output), "aggregated_output": None})
        for item in rejected:
            with self.subTest(item=str(item)[:80]):
                self.assertIsNone(plan.published_tasks(item))


class PublishedPlanTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.now = datetime(2026, 12, 28, 12, tzinfo=timezone.utc)
        self.path = self.write(SESSION)

    def write(self, identifier, parent=None):
        path = self.root / "sessions/2026/12/28" / f"rollout-{identifier}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        source = {"subagent": {"thread_spawn": {"parent_thread_id": parent}}} if parent else "cli"
        self.append(path, "session_meta", {"id": identifier, "cwd": "/example/project", "source": source}, "10:00")
        return path

    def append(self, path, kind, payload, at):
        with path.open("a") as stream:
            stream.write(json.dumps({"timestamp": f"2026-12-28T{at}:00Z", "type": kind, "payload": payload}) + "\n")

    def publish(self, at, *tasks):
        item = execution(plan.MARKER + json.dumps({"tasks": tasks}))
        self.append(self.path, "event_msg", {"type": "item_completed", "item": item}, at)

    def state(self):
        return CodexSourceStore(self.root).state(SESSION, self.now)

    def test_publications_build_history_and_a_forecast(self):
        self.publish("10:05", task("1", "in_progress", progress=10), task("2", blocked_by=["1"], lane="Docs"))
        self.publish("11:00", task("1", "completed", progress=100), task("2", "in_progress", ["1"], lane="Docs", progress=0))
        tasks = {item["id"]: item for item in self.state()["tasks"]}
        self.assertEqual((tasks["1"]["started"], tasks["1"]["ended"]), ("2026-12-28T10:05:00Z", "2026-12-28T11:00:00Z"))
        self.assertEqual([event["event"] for event in tasks["1"]["history"]],
                         ["created", "started", "progress", "completed", "progress"])
        self.assertEqual((tasks["2"]["started"], tasks["2"]["lane"]), ("2026-12-28T11:00:00Z", "Docs"))
        milestone, = project(list(tasks.values()), self.now, provider="codex")["milestones"]
        self.assertIsNotNone(milestone["p50"])
        self.assertIsNotNone(milestone["p90"])

    def test_published_plan_supersedes_native_steps(self):
        native = {"type": "plan_update", "plan": [{"step": "Native", "status": "pending"}]}
        self.append(self.path, "event_msg", native, "10:01")
        self.assertEqual([item["subject"] for item in self.state()["tasks"]], ["Native"])
        self.publish("10:05", task("1"))
        self.append(self.path, "event_msg", native, "10:06")
        self.assertEqual([item["subject"] for item in self.state()["tasks"]], ["Task 1"])
        self.publish("10:07")
        self.assertEqual(self.state()["tasks"], [])

    def test_assigned_child_session_moves_under_its_task(self):
        self.write(CHILD, SESSION)
        self.publish("10:05", task("1", "in_progress", progress=1, agents=[CHILD, SESSION, "unknown"]))
        state = self.state()
        self.assertEqual([agent["id"] for agent in state["tasks"][0]["agents"]], [CHILD])
        self.assertEqual([agent["id"] for agent in state["agents"]], [SESSION])

    def test_chart_judges_published_plans_but_not_native_steps(self):
        source = ProviderStore(self.root / "claude", codex_root=self.root, usage_root=self.root / "usage")
        self.addCleanup(source.close)
        monitor = Monitor(source)
        self.addCleanup(monitor.close)
        self.append(self.path, "event_msg", {"type": "plan_update", "plan": [{"step": "Native", "status": "pending"}]}, "10:01")
        self.assertEqual(self.findings(monitor), [])
        self.publish("10:05", {"id": "1", "subject": "Build", "status": "pending"})
        self.assertEqual(self.findings(monitor), ["missing-schedule"])

    def findings(self, monitor):
        monitor._refresh([f"codex-{SESSION}"])
        model = monitor.models[f"codex-{SESSION}"][1]
        self.assertNotIn("_published", model)
        return [finding["rule"] for finding in model["freshness"]["findings"]]


if __name__ == "__main__":
    unittest.main()
