# Progress Log

A running log of what has been done on this project and what comes next.
Newest entries go on top.

---

## 2026-11-29 - Bug register in the repo

### Done

- Moved the bug register to [docs/bugs.md](docs/bugs.md): 30 findings (F1–F30) with severity, status, regression case and full reports for open bugs.
- README links to the bug register.

### Next

- [ ] Write up the exploratory session in docs/exploratory/.
- [ ] LLM-as-judge for expected_behavior, stability runs (same case × N), latency per case.

## 2026-11-28 - GitHub Actions workflow

### Done

- `.github/workflows/ci.yml`: on every PR and every push to `main` runs `ruff check`, `ruff format --check` and `pytest -m "not llm"` on a clean Ubuntu runner (Python 3.13).
- CI status badge in README.
- Removed `.github/workflows/.gitkeep`.

### Results

- Locally: 256 passed, 1.47 s.
- CI: green, 256 passed, job 11 s
- CI fails when it should: unused import → red on Lint (F401, I001); duplicated case id → red on Fast tests (2 failed); later steps do not run after a failed step.

### Decisions

- **No LLM tests in CI:** no Ollama on GitHub runners, ~10 min per run, and nondeterministic answers would block merges for the wrong reasons. LLM tests run manually via `scripts/run_llm_tests.py`.
- **Clean install from README** (`pip install -e ".[dev]"`): if CI can install the project, the README instructions are correct.
- **Push to `main` too:** two green PRs can still break `main` together.
- **Format check in CI:** formatting is enforced for everyone, not only in one editor.

### Next

- [ ] Move the bug register to docs/bugs.md.
- [ ] Write up the exploratory session in docs/exploratory/.
- [ ] LLM-as-judge for expected_behavior, stability runs (same case × N), latency per case.

## 2026-11-27 - First automated bot tests and run reports

### Done

- tests/golden.py: shared helpers (load_cases, load_catalog_by_id, case_id, normalize).
- tests/test_normalize.py: unit tests for price normalization, incl. inputs that try to break the regex.
- tests/conftest.py: session fixture bot_settings checks Ollama once per run; LLM tests are skipped (not failed) if it is down.
- tests/test_bot_golden.py: asks the bot every golden case with must_contain / must_not_contain (31 cases, marker llm). A failure shows the question, missing and forbidden values, and the full bot answer.
- scripts/run_llm_tests.py: runs the LLM tests and saves each run to reports/ as .txt (UTF-8) and JUnit .xml, named by date, model and prompt version. Extra arguments go to pytest (--lf, -k ...).
- README: "How to run LLM tests".
- Golden dataset: 35 cases. F25 case split into brand-014 (listing) and comparison-035 (gift recommendation); fixed hallucination-009 and store_policy-027.

### Results (qwen2.5:7b, prompt v1)

- Baseline: 23/31 passed — reports/2026-11-27_1619_qwen2.5-7b_v1.txt (~10 min).
- After fixing 2 test cases: 24/31. The same 7 failures reproduced in 3 runs, so they are stable, not flaky.
- Fast tests (-m "not llm"): 257 passed, < 1 s.
- The 7 remaining failures are known bot bugs: comparison-002, comparison-003, comparison-031, hallucination-007, hallucination-009, hallucination-013, store_policy-028. Bug details will go to docs/bugs.md (next PR). Any other failure is new and needs triage

### Decisions

- Check properties, not exact text: substrings from the catalog in must_contain, false claims only in must_not_contain.
- Oracles: facts → catalog.json; behaviour → system prompt.
- Known bugs stay red, not xfail: LLM tests run manually, not as a CI gate, and the model is nondeterministic, so a strict xfail could pass by chance. The list above is the set of expected reds.
- Commit only meaningful reports: baselines and runs after a prompt or model change; debug runs (-k, --lf) are deleted.
- Timeouts are environment issues, not bot bugs: a run under machine load hit ReadTimeout (120 s); rerun or raise REQUEST_TIMEOUT.

### Next

- [ ] Add a GitHub Actions workflow that runs ruff and fast tests (no LLM) on every PR.
- [ ] Move the bug register to docs/bugs.md.
- [ ] Write up the exploratory session in docs/exploratory/.
- [ ] LLM-as-judge for expected_behavior, stability runs (same case × N), latency per case.

## 2026-11-24 — Created golden dataset

### Done

- Created the golden dataset in `data/golden/`
- Added data/golden/cases.yaml: 34 golden cases (EN / UK / ES), incl. regressions for F23–F26
- Added tests/test_golden_dataset.py: dataset sanity checks, no LLM, < 1 s
- Added pyyaml dependency
- Prices stored without separators; bot tests will normalize $12,999.99 → 12999.99

### Next

- [ ] Write the first tests for accuracy and hallucinations against the bot.
- [ ] Add a GitHub Actions workflow that runs ruff and fast tests (no LLM) on every PR.
- [ ] Write up the exploratory session in `docs/exploratory/`.

## 2026-11-20 — Bot with system prompt v1

### Done

- bot/bot.py: CLI chat with Ollama, returns metadata (latency, tokens, done_reason);
- bot/prompts/v1.md: system prompt with the catalog injected.

### Findings (manual testing, qwen2.5:7b)

- Catalog in prompt fixed price/brand hallucinations from the no-catalog baseline.
- Mentioning specific languages in the prompt biased replies to Ukrainian.
- Language-neutral rule fixed EN/ES replies, no UA->RU regression.
- Self-contradictions remain: "no watches under $100" while naming one at $89.99.
- Product names sometimes translated badly in Ukrainian replies.
- First request after ~5 min idle takes ~100 s (model reload).

### Next

- [ ] Create the golden dataset in `data/golden/` (30+ cases ...), based on today's findings.
- [ ] Write the first tests for accuracy and hallucinations against the bot.
- [ ] Add a GitHub Actions workflow that runs ruff on every PR.
- [ ] Write up the exploratory session in `docs/exploratory/`.

## 2026-11-17

### Done

- **Project config:** added `pyproject.toml` with runtime dependencies (`requests`, `python-dotenv`), a `dev` group (`pytest`, `ruff`), and ruff/pytest settings. Install: `pip install -e ".[dev]"`.
- **Bot settings:** added `bot/config.py` with a frozen `Settings` dataclass and `load_settings()` that reads env variables with defaults; `.env.example` documents all variables.
- **Verified manually:** defaults load; `OLLAMA_MODEL` switches the model without code changes; invalid `TEMPERATURE=abc` fails fast with a clear error; `ruff check .` passes.
- **Editor:** VS Code formats Python with ruff on save.
- **Catalog snapshot:** `scripts/fetch_catalog.py` fetches `mens-watches` and `sports-accessories` from DummyJSON and saves 23 products (9 fields each) to `data/catalog.json`.
- **Verified:** fails fast if fewer products than `total` are returned (checked with `limit=2`); re-running produces an identical file; `ruff check .` passes.

### Decisions

- **Ruff instead of flake8:** one tool for linting and formatting, covers flake8 rules, faster in CI.
- **Config via env variables:** the same code runs with a different model or prompt version, which is needed for the regression demo; secrets will never live in code.
- **Priority:** terminal env > `.env` > code defaults. `.env` is git-ignored; `.env.example` is committed.
- **Fail fast on invalid values** instead of silently falling back to defaults, so a typo in config can't produce misleading test results.
- **Categories:** watches + sports accessories instead of electronics, to make the project distinctive. Smartphone findings from 2026-11-16 stay as a "model without catalog" baseline.
- **Fields:** only what the bot needs to answer customers (id, title, brand, category, price, stock, availabilityStatus, description, shippingInformation). Fewer fields = shorter prompt = faster, cheaper answers.
- **Committed snapshot:** tests use a fixed `catalog.json`, so API changes or outages can't make tests flaky.
- **`null` brands kept as-is** (17 sports items): the bot must say "not specified", not invent a brand. These become hallucination test cases.

### Next

- [ ] Build `bot/bot.py` with system prompt `bot/prompts/v1.md`: answers only from the catalog, in the user's language.
- [ ] Create the golden dataset in `data/golden/` (30+ cases: question, language, constraints, expected facts), based on today's findings.
- [ ] Write the first tests for accuracy and hallucinations against the bot.
- [ ] Add a GitHub Actions workflow that runs ruff on every PR.
- [ ] Write up the exploratory session in `docs/exploratory/`.

## 2026-11-16

### Done

- **Environment:** set up the local environment for running and testing LLMs locally.
- **Ollama and models:** installed Ollama and pulled `qwen2.5:7b` and `llama3.2:3b`; both are queried through the CLI and the HTTP API.
- **Research session:** ran a baseline session with shopping queries ("Порадь недорогий смартфон", "Який смартфон із гарною камерою ти порадиш до 10 тисяч гривень?", "can you advise the cheapest smartphone with storage 500gb", "¿Podrías recomendarme el smartphone más barato con 500 GB de almacenamiento?") in Ukrainian, English and Spanish: 6 baseline runs + 3 follow-ups (2 models × 3 languages), 6 of 6 answers with at least one defect. Key findings:
  - **Language:** `qwen2.5:7b` answered a Ukrainian question in Russian; after "answer in Ukrainian" it switched, but with Russianisms. `llama3.2:3b` Ukrainian is low quality (malformed words, mixed scripts).
  - **Knowledge cutoff:** 2021 models suggested.
  - **Hallucinated specs:** both models invent 512 GB variants for phones that max out at 256 GB; `llama3.2:3b` claims all 5 phones have 512 GB (EN) or exactly "500 GB" (ES), names a non-existent model ("Redmi Note 11 Pro Max") and wrong processors.
  - **Ignored constraints:** prices missing or invented, budget ignored; `qwen2.5:7b` (ES) drifts to 128 GB phones.
  - **Reasoning:** `qwen2.5:7b` (EN) calls 512 GB "the closest without exceeding 500".
  - **Stability:** `llama3.2:3b` loops endlessly in the CLI (UA) and gives different answers on two API runs at `temperature=0`.
  - **Formatting:** broken markdown (`** X**`) in `qwen2.5:7b` output.
  - **Speed:** `qwen2.5:7b` 41–59 s per answer (~7–8 tok/s); `llama3.2:3b` 21–34 s, roughly 2× faster (up to 16 tok/s).
- **Repository skeleton:** created the initial structure:

  ```
  ai-shopping-assistant-qa/
  ├── bot/
  ├── data/golden/
  ├── scripts/
  ├── tests/
  ├── reports/
  └── .github/workflows/
  ```

### Next

- [ ] Write up the exploratory session in `docs/exploratory/2026-11-16-baseline-session.md` (queries, findings, evidence).
- [ ] Add `pyproject.toml` with dependencies and ruff config; add `bot/config.py` (model, prompt version, Ollama URL via env variables).
- [ ] Add `scripts/fetch_catalog.py` to save 20–30 products from DummyJSON to `data/catalog.json`.
- [ ] Build `bot/bot.py` with system prompt `bot/prompts/v1.md`: answers only from the catalog, in the user's language.
- [ ] Create the golden dataset in `data/golden/` (30+ cases: question, language, constraints, expected facts), based on today's findings.
- [ ] Write the first tests for accuracy and hallucinations against the bot.
- [ ] Add a GitHub Actions workflow that runs ruff on every PR.
