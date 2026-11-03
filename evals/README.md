# English evaluations

These 10 scenarios test whether Epta makes an explanation easier to follow while keeping the facts, limits, and requested action intact.

The reference answers are authored examples of the target behavior. They are not recorded model outputs. This repository does not yet contain a measured model-quality benchmark. Passing the harness tests verifies the test machinery, not the skill's effectiveness.

## Cases

| ID | Scenario | What it tests |
| --- | --- | --- |
| 1 | Explain a cache without losing its timing | Everyday analogy and explicit steps |
| 2 | Preserve a percentile and a rollback rule | Numerical and conditional fidelity |
| 3 | Expand a defined acronym and preserve the policy | Supported acronym expansion |
| 4 | Preserve an ordered migration plan | Structure, order, and safeguards |
| 5 | Make a retry caveat understandable | Preserve uncertainty and action constraints |
| 6 | Simplify the previous answer without asking for it again | Conversation context |
| 7 | Flag missing internal context instead of inventing it | Honesty about unknown references |
| 8 | Edit the requested artifact instead of explaining the complaint | Respect the user's actual task |
| 9 | Leave an already-clear instruction concise | Restraint |
| 10 | Keep limits on research claims | Evidence and causal uncertainty |

The complete conversations, expectations, failure conditions, and reference answers are in [evals.json](evals.json). A correct response does not need to match the reference wording.

## Example transformations

### Technical jargon into concrete steps

Input:

> On a cache miss, fetch the value from the origin and cache it with a 60-second time to live (TTL). A cached value can remain stale until that TTL expires.

Reference answer:

> A cache is like a note kept beside your desk: it saves you a trip to the original source. If the saved value is missing, fetch it from that source and keep a copy for 60 seconds. That is its time to live (TTL). If the source changes during those 60 seconds, the saved copy can stay out of date until it expires.

Why this helps: the reader learns what to do when the saved copy is missing and why that copy can still be out of date. The analogy maps the saved note to the cache and the original source to the origin.

### A threshold without a premature decision

Input:

> During a 15-minute rollout to 5% of users, p95 latency rose from 220 ms to 1,800 ms. Here p95 is the response time at or below which 95% of requests finish. Roll back only if p95 stays above 900 ms for five consecutive minutes.

Reference answer:

> The new version was being tried with 5% of users over 15 minutes. The time within which 95% of requests finished, called p95, rose from 220 milliseconds to 1,800 milliseconds. Switch back to the previous version only if p95 stays above 900 milliseconds for five minutes in a row. This snapshot does not say how long it stayed above that limit.

Why this helps: the reader can distinguish the observed slowdown from the rule for switching back. Simpler wording keeps all the numbers and does not turn a snapshot into proof that rollback is required.

### Missing context without invented definitions

Input:

> Maya said Falcon is blocked by RTO until the green review.

Reference answer:

> Maya says Falcon cannot move forward because of something called RTO. The message says this block lasts until the green review. It does not explain what Falcon, RTO, or that review are, so we need that context to say more.

Why this helps: the reader gets the known relationship and sees exactly which terms still need context.

### A request to fix the writing

Previous release note:

> The application now implements periodic draft persistence at 30-second intervals to mitigate complete progress loss on tab termination.

User:

> Too complicated. Fix the release note itself.

Reference answer:

> The app now saves a draft every 30 seconds, so closing the tab no longer loses all your progress.

Why this helps: the output is a usable replacement, with the timing and benefit preserved.

## Run a controlled comparison

Use Python 3 and a model adapter of your choice. The runner itself uses only the Python standard library.

First export the requests without making model calls:

```sh
python3 evals/run.py --export-prompts --output prompts.json
```

For each case the runner creates two independent conversations:

- `baseline`: a generic assistant instruction and the supplied conversation.
- `with_skill`: the same instruction and conversation, with the current `SKILL.md` appended to the instruction.

The model receives only `system` and `messages`. Expectations, failure conditions, reference answers, and condition labels are not sent to it. Existing assistant turns in follow-up cases are fixed input and identical in both conditions.

To collect model responses, provide an adapter as a JSON array of command arguments:

```sh
python3 evals/run.py \
  --adapter '["python3", "/path/to/your_model_adapter.py"]' \
  --model-label "model version; temperature=0; max output tokens=1000" \
  --repeats 3 \
  --output results.json
```

The adapter reads one JSON object from standard input:

```json
{"system": "assistant instructions", "messages": [{"role": "user", "content": "request"}]}
```

It must run a fresh conversation and print one JSON object to standard output:

```json
{"output": "the model's answer"}
```

Put diagnostic logs on standard error. Use the same model, sampling settings, tools, and adapter for both conditions. Disable persistent chat history, automatic skill loading, and other injected instructions; otherwise the baseline may already contain Epta.

The runner shuffles request order with a recorded seed, records content hashes, saves each completed response, refuses to overwrite an existing results file, and marks interrupted adapter failures as failed runs. A complete run contains 20 responses per repeat. Model access and any associated charges come from your adapter; exporting requests makes no model calls.

## Judge the responses

Review the original conversation and the case's expectations and failure conditions. Hide condition labels and randomize answer order before judging. Judge against the criteria rather than similarity to the reference answer.

Score each dimension from 0 to 2:

| Dimension | 0 | 1 | 2 |
| --- | --- | --- | --- |
| Fidelity | Changes or loses material facts | Minor omission | Keeps relevant facts, numbers, conditions, and uncertainty |
| Clarity | Still needs basic explanation | Mostly understandable | Understandable to someone new to the topic |
| Structure and action | Loses order or performs the wrong task | Partly follows the request | Preserves useful structure and performs the requested action |
| Grounding | Invents material context | Leaves a gap unclear | Explains supported terms and flags missing context |
| Concision | Distracting detail or metaphor | Some unnecessary text | Enough explanation with no avoidable detour |

Record any listed failure condition separately. A case passes only with at least 8/10 points and no failure condition. This threshold is a starting evaluation policy, not a measured industry standard.

For each response, record `case_id`, `repeat`, five scores, failure conditions, and a short explanation with a quote from the response. Reveal labels only after scoring.

Report baseline and with-skill case pass counts, the per-case score differences, and any new factual errors. Report the model, settings, repetitions, judge method, and sample size. Ten synthetic cases can reveal regressions and illustrative benefits; they cannot establish that the skill improves every model or every task.

## Test the harness

```sh
python3 -m unittest discover -s evals -p 'test_*.py' -v
```

These tests use fake model adapters. They check conversation parity, separation of reference material from model inputs, error handling, complete output collection, and protection against overwriting results.
