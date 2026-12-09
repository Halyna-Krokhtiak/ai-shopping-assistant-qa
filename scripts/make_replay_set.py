"""Freeze real bot answers and today's verdicts into a replay set for CI.

    python -m scripts.make_replay_set reports/stability/<run1>.jsonl [<run2>.jsonl ...]

Writes data/replay/answers.jsonl: one line per distinct (case, answer) with the verdict
check_answer() gives NOW. tests/test_replay.py then re-checks every answer on each PR,
so any change to the oracle or to cases.yaml that flips a verdict on a real answer
turns CI red, and the PR has to explain it (and regenerate this file on purpose).
"""

import argparse
import json
from pathlib import Path

from tests.golden import check_answer, load_cases

OUT = Path("data/replay/answers.jsonl")


def build_replay_set(paths: list[Path], cases: dict[str, dict]) -> list[dict]:
    """Distinct real answers for known cases, each with its current verdict."""
    seen = set()
    records = []
    for path in paths:
        with path.open(encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                run = json.loads(line)
                key = (run["case_id"], run["answer"])
                if run["status"] == "error" or run["case_id"] not in cases or key in seen:
                    continue
                seen.add(key)
                passed = check_answer(cases[run["case_id"]], run["answer"]).passed
                records.append(
                    {
                        "case_id": run["case_id"],
                        "source": path.stem,
                        "expected": "pass" if passed else "fail",
                        "answer": run["answer"],
                    }
                )
    return sorted(records, key=lambda r: (r["case_id"], r["source"]))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("runs", nargs="+", type=Path, help="recorded runs (JSONL)")
    args = parser.parse_args()

    cases = {case["id"]: case for case in load_cases()}
    records = build_replay_set(args.runs, cases)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="\n") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    fails = sum(r["expected"] == "fail" for r in records)
    print(f"Saved {len(records)} answers ({len(records) - fails} pass, {fails} fail) to {OUT}")


if __name__ == "__main__":
    main()
