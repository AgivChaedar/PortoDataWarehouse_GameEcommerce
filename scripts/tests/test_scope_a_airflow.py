"""Offline regression checks for Scope A task boundaries and dbt result gates."""

import importlib.util
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch


class ScopeAAirflowTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.nodes, self.edges = {}, []
        self.dag_options = {}
        context = {"run_id": "manual__offline-check", "task": types.SimpleNamespace(task_id="test_silver")}
        self.context = context
        owner = self

        class TaskNode:
            def __init__(self, function):
                self.function = function
                self.task_id = function.__name__

            def __rshift__(self, other):
                owner.edges.append((self.task_id, other.task_id))
                return other

        def task(function):
            def instantiate():
                node = TaskNode(function)
                self.nodes[node.task_id] = node
                return node
            return instantiate

        def dag(**options):
            self.dag_options.update(options)
            return lambda function: function

        sdk = types.ModuleType("airflow.sdk")
        sdk.dag, sdk.task, sdk.get_current_context = dag, task, lambda: context
        pendulum = types.ModuleType("pendulum")
        pendulum.datetime = lambda *args, **kwargs: None
        pendulum.duration = lambda **kwargs: kwargs
        source = Path(__file__).resolve().parents[2] / "airflow/dags/dwh_analytics_refresh.py"
        specification = importlib.util.spec_from_file_location("dwh_dag_offline", source)
        self.module = importlib.util.module_from_spec(specification)
        with patch.dict(sys.modules, {"airflow": types.ModuleType("airflow"), "airflow.sdk": sdk, "pendulum": pendulum}), patch.dict("os.environ", {"DWH_ANALYTICS_INTERVAL_SECONDS": ""}):
            specification.loader.exec_module(self.module)

        def local_path(value):
            return self.root / str(value).lstrip("/")

        secret = local_path("/run/secrets/clickhouse_password")
        secret.parent.mkdir(parents=True)
        secret.write_text("offline-test-only", encoding="utf-8")
        self.addCleanup(patch.stopall)
        patch.object(self.module, "Path", side_effect=local_path).start()

    def execute(self, action, layer, count, *, statuses=None, exit_code=0, write_results=True):
        self.context["task"].task_id = ("build_" if action == "run" else "test_") + layer
        captured = {}

        def process(command, **kwargs):
            captured.update(command=command, **kwargs)
            target = Path(command[command.index("--target-path") + 1])
            captured["target"] = target
            self.assertFalse((target / "run_results.json").exists(), "stale result must be removed before execution")
            if write_results:
                state = "success" if action == "run" else "pass"
                results = [{"status": status} for status in (statuses if statuses is not None else [state] * count)]
                (target / "run_results.json").write_text(json.dumps({"results": results}), encoding="utf-8")
            return types.SimpleNamespace(returncode=exit_code)

        with patch.object(self.module.subprocess, "run", side_effect=process):
            self.module.run_dbt_step(action, layer)
        return captured

    def test_tasks_form_one_sequential_quality_gate_without_extra_concurrency(self):
        self.assertEqual(list(self.nodes), ["build_silver", "test_silver", "build_gold", "test_gold"])
        self.assertEqual(self.edges, [("build_silver", "test_silver"), ("test_silver", "build_gold"), ("build_gold", "test_gold")])
        for key, expected in (("max_active_runs", 1), ("max_active_tasks", 1), ("catchup", False), ("is_paused_upon_creation", False)):
            self.assertEqual(self.dag_options[key], expected)
        self.assertEqual(self.dag_options["default_args"]["retries"], 0)
        self.assertIsNone(self.dag_options["schedule"])

    def test_each_task_calls_the_correct_layer_and_expected_node_count(self):
        expected = [("run", "silver"), ("test", "silver"), ("run", "gold"), ("test", "gold")]
        with patch.object(self.module, "run_dbt_step") as step:
            for node in self.nodes.values():
                node.function()
        self.assertEqual([call.args for call in step.call_args_list], expected)

    def test_commands_select_all_medallion_models_and_isolate_stage_artifacts(self):
        targets = set()
        for action, layer, count in (("run", "silver", 13), ("test", "silver", 51), ("run", "gold", 12), ("test", "gold", 55)):
            with self.subTest(action=action, layer=layer):
                captured = self.execute(action, layer, count)
                command = captured["command"]
                select_at = command.index("--select") + 1
                selected = command[select_at:select_at + len(self.module.MODELS[layer])]
                self.assertEqual(selected, list(self.module.MODELS[layer]))
                self.assertEqual(command[command.index("--target") + 1], "local")
                self.assertEqual("--full-refresh" in command, action == "run")
                if action == "test":
                    for singular in self.module.SINGULAR_TESTS[layer]:
                        self.assertIn(singular, command)
                    self.assertEqual(command[command.index("--indirect-selection") + 1], "cautious")
                self.assertNotIn("offline-test-only", " ".join(command))
                self.assertEqual(captured["env"]["CLICKHOUSE_PASSWORD"], "offline-test-only")
                self.assertEqual(Path(captured["env"]["DBT_LOG_PATH"]).name, self.context["task"].task_id)
                self.assertEqual(captured["target"].name, self.context["task"].task_id)
                targets.add(captured["target"])
        self.assertEqual(len(targets), 4)

    def test_failure_empty_incomplete_or_skipped_results_cannot_open_the_gate(self):
        for statuses in ([], ["pass"], ["pass", "fail"], ["pass", "error"], ["pass", "skipped"], ["pass", "warn"], ["pass", "unknown"]):
            with self.subTest(statuses=statuses), self.assertRaises(RuntimeError):
                self.execute("test", "silver", 51, statuses=statuses)

    def test_nonzero_process_exit_cannot_be_hidden_by_success_results(self):
        with self.assertRaises(RuntimeError):
            self.execute("run", "silver", 13, exit_code=1)

    def test_missing_fresh_artifact_fails_even_if_previous_attempt_passed(self):
        captured = self.execute("test", "silver", 51)
        self.assertTrue((captured["target"] / "run_results.json").exists())
        with self.assertRaisesRegex(RuntimeError, "run_results.json baru"):
            self.execute("test", "silver", 51, write_results=False)


if __name__ == "__main__":
    unittest.main()
