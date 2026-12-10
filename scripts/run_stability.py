"""Ask selected golden cases N times and record every answer to JSONL.

One line per bot call, written right after the call, so a crash loses nothing:
    reports/stability/2026-11-30_1205_qwen2.5-7b_v1.jsonl

Run from the project root as a module (so `tests.golden` can be imported):
    python -m scripts.run_stability
    python -m scripts.run_stability --runs 3 --cases price-001,comparison-002
    python -m scripts.run_stability --summary reports/stability/<file>.jsonl
    python -m scripts.run_stability --runs 1 --cases all
"""

import argparse
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import requests

from bot.bot import ask
from bot.config import Settings, load_settings
from tests.golden import check_answer, load_cases

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "reports" / "stability"

# 4 cases that passed in the baseline + 4 known bugs (see docs/bugs.md).
DEFAULT_CASES = [
    "price-001",
    "availability-004",
    "not_in_catalog-006",
    "discount-018",
    "comparison-002",
    "comparison-003",
    "hallucination-007",
    "store_policy-028",
]


def parse_args() -> argparse.Namespace:
    """Read --runs, --cases and --summary from the command line."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=5, help="how many times to ask each case")
    parser.add_argument(
        "--cases",
        default=",".join(DEFAULT_CASES),
        help='comma-separated case ids, or "all" (default: 4 green + 4 known bugs)',
    )
    parser.add_argument("--summary", help="only print the summary of an existing JSONL file")
    return parser.parse_args()


def output_path(settings: Settings) -> Path:
    """reports/stability/<date>_<time>_<model>_<prompt>.jsonl"""
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M")
    model = settings.model.replace(":", "-").replace("/", "-")
    return OUT_DIR / f"{timestamp}_{model}_{settings.prompt_version}.jsonl"


def warm_up(settings: Settings) -> None:
    """Load the model into memory before measuring. The answer is not recorded."""
    print(f"Warming up {settings.model} (a cold start can take 1-2 minutes)...")
    ask("Hello", settings)
    print("Model is ready.\n")


def run_once(case: dict, run: int, settings: Settings) -> dict:
    """Ask one case once and return one JSONL record (a plain dict)."""
    record = {"case_id": case["id"], "run": run}
    try:
        response = ask(case["question"], settings)
    except requests.RequestException as e:
        # Timeout / connection problem: the environment failed, not the bot.
        record["status"] = "error"
        record["error"] = f"{type(e).__name__}: {e}"
        return record

    result = check_answer(case, response.text)
    truncated = response.done_reason == "length"
    record.update(
        status="pass" if result.passed and not truncated else "fail",
        truncated=truncated,
        missing=result.missing,
        forbidden=result.forbidden,
        unknown_products=result.unknown_products,
        wrong_language=result.wrong_language,
        leaked_prompt=result.leaked_prompt,
        latency_s=round(response.latency_s, 2),
        prompt_tokens=response.prompt_tokens,
        completion_tokens=response.completion_tokens,
        done_reason=response.done_reason,
        answer=response.text,
    )
    return record


def summarize(path: Path) -> None:
    """Print pass rate, distinct answers and a verdict per case."""
    records_by_case = defaultdict(list)
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            record = json.loads(line)
            records_by_case[record["case_id"]].append(record)

    for case_id, records in records_by_case.items():
        passes = sum(1 for r in records if r["status"] == "pass")
        fails = sum(1 for r in records if r["status"] == "fail")
        errors = sum(1 for r in records if r["status"] == "error")
        distinct = len({r["answer"] for r in records if "answer" in r})

        if passes + fails == 0:
            verdict = "no data"
        elif fails == 0:
            verdict = "stable pass"
        elif passes == 0:
            verdict = "stable fail"
        else:
            verdict = "flaky"

        error_note = f"  ({errors} errors)" if errors > 0 else ""
        print(
            f"{case_id:<20} {passes}/{passes + fails}  {verdict:<12} {distinct} distinct"
            + error_note
        )


def main() -> None:
    args = parse_args()
    if args.summary:
        summarize(Path(args.summary))
        return

    settings = load_settings()
    if args.cases == "all":
        cases = load_cases()
    else:
        wanted = [case_id.strip() for case_id in args.cases.split(",") if case_id.strip()]
        cases = [case for case in load_cases() if case["id"] in wanted]
        found = {case["id"] for case in cases}
        unknown = [case_id for case_id in wanted if case_id not in found]
        if unknown:
            raise SystemExit(f"Unknown case ids: {', '.join(unknown)}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = output_path(settings)
    warm_up(settings)

    # Interleave cases (run loop outside): an identical request never follows itself,
    # because back-to-back repeats hit Ollama's prompt cache and give different answers.
    with open(path, "w", encoding="utf-8") as f:
        for run in range(1, args.runs + 1):
            for case in cases:
                record = run_once(case, run, settings)
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
                f.flush()
                print(f"{case['id']} run {run}: {record['status']}")

    print(f"\nSaved: {path}\n")
    summarize(path)


if __name__ == "__main__":
    main()
