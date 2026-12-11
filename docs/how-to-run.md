# How to run

All commands run from the project root. On Windows use PowerShell with the virtual environment active.
Strategy and reasoning: [README](../README.md).

## LLM tests

The tests are split by cost:

| Command | What it checks | Needs Ollama | Time |
|---|---|---|---|
| `pytest -m "not llm"` | golden dataset and helper code | no | < 1 s |
| `python scripts/run_llm_tests.py` | real bot answers against the golden dataset | yes | ~10 min |
| `python -m scripts.run_stability` | how often each case passes, and how many different answers it gives | yes | ~15 min |

### 1. Prepare

```bash
pip install -e ".[dev]"
ollama pull qwen2.5:7b
ollama serve            # skip if Ollama already runs in the background
```

The model, prompt version and Ollama URL come from environment variables or a `.env` file
(`OLLAMA_MODEL`, `PROMPT_VERSION`, `OLLAMA_URL`). Defaults: `qwen2.5:7b`, `v1`, `http://localhost:11434`.

### 2. Run

```bash
python scripts/run_llm_tests.py                 # all LLM cases
python scripts/run_llm_tests.py --lf            # only the cases that failed last time
python scripts/run_llm_tests.py -k comparison   # only cases whose id contains "comparison"
```

Any extra argument is passed to pytest as is.
If Ollama is not reachable, the LLM tests are **skipped** (not failed), and the reason is shown in the report.

### 3. Read the results

Every run saves two files to `reports/`, named by date, time, model and prompt version:

```
reports/2026-11-27_1205_qwen2.5-7b_v1.txt   # console output (UTF-8), for people
reports/2026-11-27_1205_qwen2.5-7b_v1.xml   # JUnit XML, for CI tools
```

Each failure shows the question, the expected values that are missing, the forbidden values that were found, and the full bot answer, so a failure can be triaged without rerunning it.

The exit code is the same as pytest's: `0` means all passed, `1` means at least one case failed.

> A red LLM test is a question, not a verdict. Before filing a bug, check the answer against
> `data/catalog.json` (facts) and `bot/prompts/v1.md` (expected behaviour). Confirmed bugs go to the [bug register](bugs.md).

### Stability runs

One run of the LLM tests is one sample. `run_stability` asks selected cases N times and records
**every** answer, so you can see how often a case passes and whether the answers differ.

```bash
python -m scripts.run_stability                                   # 8 default cases x 5 runs
python -m scripts.run_stability --runs 3 --cases "price-001, comparison-002"
python -m scripts.run_stability --summary reports/stability/<file>.jsonl   # re-read a saved run, no LLM calls
```

Run it with `python -m` from the project root, so the script can import `tests.golden`.

Each call is one line in `reports/stability/<date>_<time>_<model>_<prompt>.jsonl`
(status, missing/forbidden values, latency, tokens, full answer). At the end it prints a summary:

```
comparison-002       0/5  stable fail  1 distinct
price-001            5/5  stable pass  1 distinct
```

How the runner measures:
- **Warm-up first.** One unrecorded request loads the model, so a cold start does not distort latency.
- **`error` is not `fail`.** A timeout means the environment did not answer; it is left out of the pass rate.
- **Cases are interleaved** (run 1 of every case, then run 2, ...). Repeating the identical request
  back to back hits Ollama's prompt cache and gives a *different* answer, which is a separate
  "user asks again" scenario, not general stability. See pattern 6 in `docs/bugs.md`.
- **Read the answers, not only the numbers.** A substring check can pass a wrong answer
  (pattern 7 in `docs/bugs.md`).

## Compare two runs (regression check)

```bash
python -m scripts.compare_runs reports/stability/<before>.jsonl reports/stability/<after>.jsonl
```

Writes `reports/stability/<after>_vs_<before>.md` with a verdict per case: fixed (fail → pass),
regressed (pass → fail), still failing, still passing. No bot calls. Remember the noise floor:
a few flips between two single runs can be noise (pattern 12 in `docs/bugs.md`).

## Latency and token report

```bash
python -m scripts.perf_report reports/stability/<run>.jsonl
```

Writes `reports/stability/<run>.md`: median, p95 and max of latency, prompt and completion tokens,
overall and per case. Computed from the recorded answers, no bot calls.

## Replay set for CI

```bash
python -m scripts.make_replay_set reports/stability/<run1>.jsonl [<run2>.jsonl ...]
```

Freezes real answers and today's verdicts into `data/replay/answers.jsonl`.
`tests/test_replay.py` re-checks them on every PR: if an oracle or case change flips a verdict, CI is red
and the PR has to explain it. Regenerate the file only on purpose (new run, or an intended oracle change).

## LLM judge (advisory)

```bash
pip install -e ".[judge]"
ollama pull llama3.1:8b
python -m scripts.label_sheet reports/stability/<run>.jsonl                                # then label by hand
python -m scripts.calibrate_judge                                                          # judge vs your labels
```

The judge model comes from `JUDGE_MODEL` (default `llama3.1:8b`). The report goes to `reports/judge/`.
The judge does not fail any test: see the README, section 3.1, for why.
