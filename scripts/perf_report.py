"""Latency and token report from a stability run (recorded answers in JSONL).

Reads reports/stability/<run>.jsonl and writes reports/stability/<run>.md.
No bot calls: everything is computed from the recorded answers.

    python -m scripts.perf_report reports/stability/<run>.jsonl
"""

import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path


def load_records(path: Path) -> list[dict]:
    """One dict per JSONL line. Error rows are kept; callers decide what to skip."""
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def p95(values: list[float]) -> float:
    """95th percentile. With few values it is close to the maximum: read it with care."""
    if len(values) < 2:
        return values[0]
    # quantiles(n=20) returns 19 cut points: 5%, 10%, ..., 95%. The last one is p95.
    return statistics.quantiles(values, n=20, method="inclusive")[-1]


def stats(values: list[float]) -> tuple[float, float, float]:
    """(median, p95, max) of a non-empty list."""
    return statistics.median(values), p95(values), max(values)


def build_report(name: str, records: list[dict]) -> str:
    """Markdown report: overall latency/tokens, per-case table, truncated answers."""
    answered = [r for r in records if r["status"] != "error"]
    errors = len(records) - len(answered)
    lines = [
        f"# Performance report: {name}",
        "",
        f"{len(answered)} answers, {errors} errors (errors excluded from all numbers).",
        "",
    ]
    if not answered:
        lines.append("No answers to report.")
        return "\n".join(lines) + "\n"

    lines += [
        "## Overall",
        "",
        "| Metric | median | p95 | max |",
        "|---|---|---|---|",
    ]
    for field in ("latency_s", "prompt_tokens", "completion_tokens"):
        median, p, top = stats([r[field] for r in answered])
        lines.append(f"| {field} | {median:.1f} | {p:.1f} | {top:.1f} |")

    by_case = defaultdict(list)
    for record in answered:
        by_case[record["case_id"]].append(record)

    lines += [
        "",
        "## Per case (slowest first)",
        "",
        "| Case | answers | median latency, s | max latency, s | median completion tokens |",
        "|---|---|---|---|---|",
    ]
    for case_id, case_records in sorted(
        by_case.items(),
        key=lambda item: statistics.median(r["latency_s"] for r in item[1]),
        reverse=True,
    ):
        latencies = [r["latency_s"] for r in case_records]
        tokens = [r["completion_tokens"] for r in case_records]
        lines.append(
            f"| {case_id} | {len(case_records)} | {statistics.median(latencies):.1f} "
            f"| {max(latencies):.1f} | {statistics.median(tokens):.0f} |"
        )

    truncated = [r for r in answered if r["done_reason"] != "stop"]
    lines += ["", "## Truncated answers (done_reason != stop)", ""]
    if truncated:
        for r in truncated:
            lines.append(f"- {r['case_id']} run {r['run']}: {r['done_reason']}")
    else:
        lines.append("None.")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jsonl", type=Path, help="stability run file")
    args = parser.parse_args()

    report = build_report(args.jsonl.stem, load_records(args.jsonl))
    out = args.jsonl.with_suffix(".md")  # same name, .md instead of .jsonl
    out.write_text(report, encoding="utf-8")
    print(report)
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
