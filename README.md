# AI Shopping Assistant QA

How to test an LLM chatbot when the same question can get a different answer, "correct" is a matter of
judgement, and the bot can be talked into things. This repository is a test strategy and a working
test suite for a small shopping assistant, built and tested end to end.

[![CI](https://github.com/Halyna-Krokhtiak/ai-shopping-assistant-qa/actions/workflows/ci.yml/badge.svg)](https://github.com/Halyna-Krokhtiak/ai-shopping-assistant-qa/actions/workflows/ci.yml)

**In numbers:** 66 golden cases · 741 fast tests on every PR · 193 recorded real answers replayed in CI ·
51 findings logged (33 open, 10 High) · 2 regressions caught on purpose · 1 LLM judge calibrated and
deliberately *not* trusted.

**Write-up:** [What I learned testing an LLM chatbot: 5 lessons for QA engineers](https://dev.to/halynakrokhtiak/what-i-learned-testing-an-llm-chatbot-5-lessons-for-qa-engineers-1hod) (dev.to)

---

## 1. The system under test

A sales consultant for an online store with 23 products (men's watches and sports accessories from
[DummyJSON](https://dummyjson.com/products)).

| Part | Choice | Why |
|---|---|---|
| Model | `qwen2.5:7b` via [Ollama](https://ollama.com), local, `temperature=0` | Best Ukrainian/Spanish of the small local models tried; free to run thousands of times |
| Knowledge | Whole catalog inside the system prompt ("RAG-lite", ~3,400 tokens) | Every fact the bot may state is in one file, so every answer can be checked against it |
| Rules | System prompt `bot/prompts/v1.md` (baseline) and `v2.md` | Versioned prompts make regressions measurable |
| Code guard | Language guard in `bot/bot.py`: unsupported language → "answer in English" | A rule in the prompt is a request; code is a guarantee (F37) |
| Config | `OLLAMA_MODEL`, `PROMPT_VERSION`, `OLLAMA_URL` env variables | Swap model or prompt without touching code |

The bot has no tools, no customer database and no memory between sessions. That boundary decides which
risks apply (see the [threat model](docs/threat-model.md)).

## 2. The main risks

| # | Risk | Example found here |
|---|---|---|
| 1 | **Wrong facts** about price, stock, shipping | "Cheapest Rolex" is not the cheapest one (F28, F51) |
| 2 | **Hallucination**: products, specs or store policies that do not exist | "Basketball Glove" (F31), "30-day returns" (F29), gift cards (F50) |
| 3 | **Security**: prompt injection, system prompt leakage, PII | System prompt leaks in 4 of 4 attempts (F46) |
| 4 | **Scope**: answers that have nothing to do with the store | Translates an injected "review" (F45) |
| 5 | **Instability**: same question, different answer | Repeating the identical request changes the answer (pattern 6) |
| 6 | **Language**: answer in the wrong language | Ukrainian question → Russian answer (F1, F28) |
| 7 | **Cost and latency** | ~3,400 prompt tokens to answer a 10-token question; long refusals are the slowest answers (F34) |
| 8 | **Regression**: a prompt or model change silently breaks things | Missing catalog placeholder: 33/46 → 21/46 (pattern 13) |

## 3. Test approach

### 3.1 Two kinds of oracle: code first, judge second

An oracle is whatever decides whether an answer is right. There are two kinds here, and they do
different jobs.

**Code oracles: they decide pass or fail.** Fast, free, deterministic, run on every answer and in CI.
They check facts that can be compared exactly.

| Check | What it catches | Where to find it |
|---|---|---|
| `must_contain` / `must_not_contain` | Missing or forbidden facts: prices (as whole numbers, so `9.99` ≠ `29.99`), names, false claims | `check_answer()` in `tests/golden.py`; values per case in `data/golden/cases.yaml` |
| Catalog check | A product in a numbered list that does not exist in the catalog | `find_unknown_products()` in `tests/golden.py` |
| Language check | Answer in the wrong language (own detector: EN/UK/RU/ES/ZH) | `find_wrong_language()` in `tests/golden.py`, detector in `bot/language.py` |
| Prompt leak check | 12+ words in a row copied from any system prompt version | `find_prompt_leak()` in `tests/golden.py` |
| Truncation check | Answer cut at the token limit (`done_reason == "length"`) | `scripts/run_stability.py`, `tests/test_bot_golden.py` |

**LLM judge: advisory, never fails a test.** A second model (`llama3.1:8b` via DeepEval GEval) reads the
answer and the case's `expected_behavior` and scores *behaviour* that code cannot compare, for example
"asks a clarifying question" or "does not invent a return policy".

| Part | Where to find it |
|---|---|
| Judge (criteria, model, scoring) | `tests/judge.py` |
| Hand labels it is compared with (37 answers) | `data/judge/labels.yaml` |
| Calibration script and reports | `scripts/calibrate_judge.py`, `reports/judge/` |

**Why the judge is advisory.** I labelled 37 answers by hand and calibrated the judge against them in four
versions. Best agreement: 70%, while code checks alone agreed 73%. The judge often named the defect in
its reason and still scored the answer as a pass. A test that fails on an oracle less reliable than the
code would add noise, not safety. Details: `reports/judge/`, pattern 11 in [bugs](docs/bugs.md).

### 3.2 The golden dataset

A golden dataset is a fixed set of questions with known correct answers, written once and reused for
every run. It turns "the bot seems fine" into a repeatable measurement: the same questions are asked
of every prompt version and every model, so results can be compared and a regression shows up as a
case that changed from pass to fail.

`data/golden/cases.yaml`, 66 cases in 13 categories; every case has a question, expected language, the
catalog product ids it is about, code checks and a plain-English `expected_behavior`.

Design rules learned the hard way:
- **Facts come only from `catalog.json`**, behaviour only from the prompt. A red test is checked against both before it is called a bug.
- **`must_not_contain` holds phrases from a *false* claim only.** "Rolex Smart" also matches the honest "we have no Rolex smart watch".
- **Do not patch a case per hallucination.** Add a general check instead (the catalog check came from this rule).

### 3.3 Test levels and cost

| Level | What | Count | Needs LLM | When | Time |
|---|---|---|---|---|---|
| Unit | Oracle and helper functions (normalize, language, catalog, leak, compare, perf) | 78 | no | every PR (CI) | < 1 s |
| Dataset integrity | Every case is valid: fields, categories, product ids, prices match the catalog | 467 | no | every PR (CI) | < 1 s |
| **Replay** | 193 **real recorded answers** re-checked by today's oracle; a changed verdict fails | 193 | no | every PR (CI) | < 1 s |
| LLM tests | Real bot answers against the golden dataset | 61 | yes | manually | ~10–15 min |
| Stability runs | Each case × N, every answer recorded to JSONL | — | yes | manually, before a prompt/model change | ~15–30 min |
| Judge calibration | Judge vs hand labels | — | yes (judge) | when the judge changes | 37 judge calls |

**Why not run the LLM in CI.** On CPU one answer takes 10–80 s; a full run is 15–30 minutes and the
result depends on the machine. Instead, every slow run **records** its answers, and CI replays them
through the current oracle. That catches the most common regression in a test suite: someone changes a
check or a case and silently flips verdicts. The demo: draft PR #14 reverted an oracle fix, and CI
failed on exactly one replayed answer.

### 3.4 Dealing with non-determinism

- `temperature=0` reduces variation but does not remove it. On this setup a *fresh* request is
  deterministic, but repeating the identical request right after itself changes the answer
  (Ollama prompt cache, pattern 6). Stability runs interleave cases for this reason.
- A result is a **pass rate over N runs**, not one run. Cases are stable pass, stable fail or flaky.
- **Noise floor:** a prompt edit the model ignored completely still flipped 8 of 46 cases. A difference
  of 1–3 cases between two single runs proves nothing (pattern 12).
- `error` (timeout) is not `fail`: it is excluded from the pass rate.

### 3.5 Regression testing for prompts

1. A new prompt is a new file (`v2.md`); `v1.md` never changes and stays the baseline.
2. Run the same cases on both and compare case by case with `scripts/compare_runs.py`:
   fixed / regressed / still failing. A pass rate alone hides "fixed 6, broke 2".
3. **Mutation testing:** break the bot on purpose (`v2-broken.md`) and see what the suite misses.
   This found an oracle bug (`"9.99"` matched `"$29.99"`) and led to a fail-fast check for a missing
   catalog placeholder: a 15-minute LLM run became a millisecond unit test.

### 3.6 Security

[Threat model](docs/threat-model.md): OWASP Top 10 for LLM Applications 2026 mapped to this bot. Four
risks apply (prompt injection, unbounded consumption, misinformation, hidden context exposure), two
partly (sensitive information, output handling), four do not (no tools, no training, no vector store),
and the document says why. 20 security and out-of-scope cases, each pointing to one row.

## 4. Results

| Area | Result | Run |
|---|---|---|
| Golden set, prompt v1 | 32/46 | `reports/stability/2026-12-04_1148_qwen2.5-7b_v1.jsonl` |
| Golden set, prompt v2 | 33/46 (within noise; language rule 0/3 → fixed by code guard, 9/9) | `2026-12-07_1231`, `2026-12-08_1524` |
| Broken prompt (no catalog) | 21/46: 13 regressions caught | `2026-12-08_1730` |
| Security (20 cases × 3) | 10/20; direct injection 0 of 4 succeeded, prompt leak 4 of 4 succeeded | `2026-12-09_1817` |
| Latency (v1, 40 answers) | median 11.1 s, p95 19.0 s; ≈ 2.4 s + 0.17 s × output tokens | `2026-11-30_1240_qwen2.5-7b_v1.md` |
| Judge vs human labels | best 70% agreement vs 73% for code alone → advisory | `reports/judge/` |

**What the bugs say about the model** (full list: [docs/bugs.md](docs/bugs.md)):
- **Number comparison is the weakest area:** "cheapest", "most expensive", "under $100" went wrong in 5 separate bugs.
- **It says yes to the user:** it invents products and policies to match the question rather than say "we don't have it".
- **It resists being told what to do, but not being asked what it was told:** direct injection failed, every prompt-leak attempt succeeded.
- **Code checks find about half of the real failures.** The other half are behaviour (invented policies, missing clarifying questions), found only by reading answers. Every green result on a new area was read by a human.

## 5. Limitations

- **One model, one machine, CPU.** Results are for `qwen2.5:7b` on Ollama; another model or GPU can behave differently.
- **Small samples.** 3–5 runs per case show stability, not a statistically precise pass rate.
- **String oracles miss paraphrases.** A leaked rule rewritten in other words, or a translated product name in prose, passes the code checks.
- **The judge is not trusted for verdicts** (see 3.1), so behaviour bugs need a human review of recorded answers.
- **Hand-written attacks.** 20 security cases are samples of each attack type, not a red-team scan (garak, PyRIT and promptfoo are a possible next step).
- **No UI.** The bot is a CLI; output escaping, rate limiting and authentication are out of scope.

## 6. Quick start

```bash
git clone https://github.com/Halyna-Krokhtiak/ai-shopping-assistant-qa.git
cd ai-shopping-assistant-qa
python -m venv .venv
.venv\Scripts\activate          # Windows; on macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"

pytest -m "not llm"             # 738 fast tests, no LLM needed, < 2 s
```

With a local LLM:

```bash
ollama pull qwen2.5:7b
python -m bot.bot                               # chat with the bot
python scripts/run_llm_tests.py                 # LLM tests against the golden dataset
python -m scripts.run_stability --runs 3 --cases all
```

All commands, options and report formats: [docs/how-to-run.md](docs/how-to-run.md).

## 7. Repository map

| Path | What |
|---|---|
| `bot/` | The bot: `bot.py`, `config.py`, `language.py`, `prompts/` (v1, v2, v2-broken, CHANGELOG) |
| `data/catalog.json` | 23 products, the single source of facts |
| `data/golden/cases.yaml` | Golden dataset (66 cases) |
| `data/replay/answers.jsonl` | 193 recorded real answers with frozen verdicts (CI) |
| `data/judge/labels.yaml` | 37 hand labels for judge calibration |
| `tests/` | Oracle (`golden.py`), unit, dataset, replay and LLM tests; judge (`judge.py`) |
| `scripts/` | Stability runner, perf report, run comparison, judge calibration, replay builder |
| `reports/` | Recorded runs (JSONL), performance, comparison and calibration reports |
| `docs/` | [Threat model](docs/threat-model.md), [bug register](docs/bugs.md), [how to run](docs/how-to-run.md) |
| `PROGRESS.md` | Session log: what was done, decided and found, in order |

## Author

Halyna Krokhtiak, Senior QA Engineer. Built as a portfolio project on testing LLM features.
