#!/usr/bin/env python3
"""Export Epta A/B prompts or run them through a user-supplied model adapter."""

import argparse
import datetime
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent.parent


def load_cases(root=ROOT):
    dataset = json.loads((root / "evals" / "evals.json").read_text())
    cases = dataset["evals"]
    ids = [case["id"] for case in cases]
    if not cases or len(ids) != len(set(ids)):
        raise ValueError("Evaluation IDs must be present and unique.")
    for case in cases:
        if not case["expectations"] or not case["fail_if"]:
            raise ValueError(f"Case {case['id']} is missing review criteria.")
        messages = case["messages"]
        if not messages or messages[-1]["role"] != "user":
            raise ValueError(f"Case {case['id']} must end with a user message.")
        for message in messages:
            if message["role"] not in ("user", "assistant") or not message["content"].strip():
                raise ValueError(f"Case {case['id']} contains an invalid message.")
    return dataset


def build_requests(dataset, skill, repeats=1, seed=0):
    requests = []
    for repeat in range(1, repeats + 1):
        for case in dataset["evals"]:
            for mode in ("baseline", "with_skill"):
                system = "You are a helpful assistant."
                if mode == "with_skill":
                    system += "\n\n" + skill
                requests.append({
                    "case_id": case["id"],
                    "repeat": repeat,
                    "mode": mode,
                    "request": {"system": system, "messages": case["messages"]},
                })
    random.Random(seed).shuffle(requests)
    return requests


def call_adapter(command, request, timeout):
    completed = subprocess.run(
        command,
        input=json.dumps(request),
        text=True,
        capture_output=True,
        timeout=timeout,
        check=False,
    )
    if completed.returncode:
        # Adapters may handle credentials; do not echo their raw stderr.
        raise ValueError(f"Adapter exited with status {completed.returncode}.")
    try:
        response = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise ValueError("Adapter stdout must be a JSON object.") from error
    if not isinstance(response, dict) or not isinstance(response.get("output"), str):
        raise ValueError('Adapter must return {"output": "assistant response"}.')
    if not response["output"].strip():
        raise ValueError("Adapter returned an empty response.")
    return response["output"]


def write_json(path, payload):
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--export-prompts", action="store_true")
    parser.add_argument("--adapter", help="JSON array of adapter command arguments; no shell is used")
    parser.add_argument("--model-label", help="Model, version, and sampling settings used by the adapter")
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--timeout", type=float, default=120)
    args = parser.parse_args(argv)
    if args.output.exists():
        parser.error("Output already exists; choose a new file.")
    if args.repeats < 1 or args.timeout <= 0:
        parser.error("Repeats and timeout must be positive.")
    if not args.export_prompts and (not args.adapter or not args.model_label):
        parser.error("Running a model requires --adapter and --model-label.")
    command = None
    if not args.export_prompts:
        try:
            command = json.loads(args.adapter)
        except json.JSONDecodeError:
            parser.error("--adapter must be a JSON array of command arguments.")
        if not isinstance(command, list) or not command or not all(
            isinstance(part, str) and part for part in command
        ):
            parser.error("--adapter must be a non-empty JSON array of non-empty strings.")
    dataset = load_cases()
    skill = (ROOT / "SKILL.md").read_text()
    requests = build_requests(dataset, skill, args.repeats, args.seed)
    report = {
        "schema_version": 1,
        "skill_version": dataset["skill_version"],
        "skill_sha256": hashlib.sha256(skill.encode()).hexdigest(),
        "dataset_sha256": hashlib.sha256((ROOT / "evals" / "evals.json").read_bytes()).hexdigest(),
        "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "model_label": args.model_label,
        "seed": args.seed,
        "repeats": args.repeats,
        "status": "prompts_only" if args.export_prompts else "in_progress",
        "results": [],
    }
    if args.export_prompts:
        report["requests"] = requests
        write_json(args.output, report)
        print(f"Exported {len(requests)} requests to {args.output}")
        return 0
    for item in requests:
        start = time.monotonic()
        try:
            output = call_adapter(command, item["request"], args.timeout)
        except (OSError, ValueError, subprocess.TimeoutExpired) as error:
            report["status"] = "failed"
            report["failed_case"] = {key: item[key] for key in ("case_id", "repeat", "mode")}
            report["error"] = str(error)
            write_json(args.output, report)
            print(f"Run stopped; partial results saved to {args.output}: {error}", file=sys.stderr)
            return 1
        report["results"].append({
            "case_id": item["case_id"],
            "repeat": item["repeat"],
            "mode": item["mode"],
            "output": output,
            "elapsed_seconds": round(time.monotonic() - start, 3),
        })
        # Keep completed calls if a later call fails or the run is interrupted.
        write_json(args.output, report)
    report["status"] = "completed"
    write_json(args.output, report)
    print(f"Saved {len(report['results'])} responses to {args.output}; semantic review is still required.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
