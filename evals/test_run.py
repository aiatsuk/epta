"""Harness tests use a fake adapter; they do not measure model quality."""

import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import run


class EvalHarnessTests(unittest.TestCase):
    def test_dataset_and_blind_ab_requests(self):
        dataset = run.load_cases()
        self.assertEqual(len(dataset["evals"]), 10)
        skill = (run.ROOT / "SKILL.md").read_text()
        requests = run.build_requests(dataset, skill, repeats=2)
        self.assertEqual(len(requests), 40)
        self.assertEqual(requests, run.build_requests(dataset, skill, repeats=2))
        by_key = {(item["case_id"], item["repeat"], item["mode"]): item["request"]
                  for item in requests}
        for case in dataset["evals"]:
            for repeat in (1, 2):
                baseline = by_key[(case["id"], repeat, "baseline")]
                treatment = by_key[(case["id"], repeat, "with_skill")]
                self.assertEqual(baseline["messages"], case["messages"])
                self.assertEqual(baseline["messages"], treatment["messages"])
                self.assertNotIn(skill, baseline["system"])
                self.assertEqual(treatment["system"], baseline["system"] + "\n\n" + skill)
                self.assertEqual(set(treatment), {"system", "messages"})

    def test_adapter_receives_only_model_input(self):
        adapter = [
            sys.executable, "-c",
            'import json,sys; request=json.load(sys.stdin); '
            'assert set(request)=={"system","messages"}; '
            'print(json.dumps({"output":request["messages"][-1]["content"]}))',
        ]
        request = {"system": "Test", "messages": [{"role": "user", "content": "Hello"}]}
        self.assertEqual(run.call_adapter(adapter, request, timeout=5), "Hello")

    def test_adapter_failures_are_not_successful_responses(self):
        with self.assertRaisesRegex(ValueError, "JSON"):
            run.call_adapter([sys.executable, "-c", 'print("not json")'], {}, 5)
        with self.assertRaisesRegex(ValueError, "empty"):
            run.call_adapter([sys.executable, "-c", 'print(\'{"output": ""}\')'], {}, 5)
        with self.assertRaisesRegex(ValueError, "status 2"):
            run.call_adapter([sys.executable, "-c", "raise SystemExit(2)"], {}, 5)

    def test_export_is_complete_and_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "prompts.json"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(run.main(["--export-prompts", "--output", str(output)]), 0)
            report = json.loads(output.read_text())
            self.assertEqual(report["status"], "prompts_only")
            self.assertEqual(len(report["requests"]), 20)
            before = output.read_bytes()
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                run.main(["--export-prompts", "--output", str(output)])
            self.assertEqual(output.read_bytes(), before)

    def test_partial_run_is_marked_failed(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "results.json"
            with mock.patch("run.call_adapter", side_effect=["First response", ValueError("Bad adapter")]):
                with contextlib.redirect_stderr(io.StringIO()):
                    status = run.main([
                        "--adapter", '["fake-adapter"]', "--model-label", "test-only",
                        "--output", str(output),
                    ])
            report = json.loads(output.read_text())
            self.assertEqual(status, 1)
            self.assertEqual(report["status"], "failed")
            self.assertEqual(len(report["results"]), 1)
            self.assertIn("failed_case", report)

    def test_completed_run_records_both_conditions(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "results.json"
            with mock.patch("run.call_adapter", return_value="Test response"):
                with contextlib.redirect_stdout(io.StringIO()):
                    status = run.main([
                        "--adapter", '["fake-adapter"]', "--model-label", "test-only",
                        "--output", str(output),
                    ])
            report = json.loads(output.read_text())
            self.assertEqual(status, 0)
            self.assertEqual(report["status"], "completed")
            self.assertEqual(len(report["results"]), 20)
            self.assertEqual({row["mode"] for row in report["results"]}, {"baseline", "with_skill"})


if __name__ == "__main__":
    unittest.main()
