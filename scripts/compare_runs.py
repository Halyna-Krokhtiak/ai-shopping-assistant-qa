"""Compare two recorded runs case by case: what a prompt (or model) change fixed and broke.

    python -m scripts.compare_runs reports/stability/<before>.jsonl reports/stability/<after>.jsonl

Writes <after>_vs_<before>.md next to the second file. No bot calls.
A pass rate alone can hide regressions (fix 6 cases, break 2), so every case gets a verdict:
fixed (fail -> pass), regressed (pass -> fail), still failing, still passing.
"""

import argparse
import json
from pathlib import Path


def load_statuses(path: Path) -> dict[str, str]:
    """{case_id: "pass" | "fail" | "error"} from a JSONL run with one run per case."""
    statuses = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                record = json.loads(line)
                statuses[record["case_id"]] = record["status"]
    return statuses


def compare(before: dict[str, str], after: dict[str, str]) -> dict[str, list[str]]:
    """Sort the cases present in both runs into four groups (each list sorted by case id)."""
    groups = {"fixed": [], "regressed": [], "still_failing": [], "still_passing": []}
    for case_id in sorted(before.keys() & after.keys()):
        was, now = before[case_id] == "pass", after[case_id] == "pass"
        if was and now:
            groups["still_passing"].append(case_id)
        elif was:
            groups["regressed"].append(case_id)
        elif now:
            groups["fixed"].append(case_id)
        else:
            groups["still_failing"].append(case_id)
    return groups


def build_report(before_name: str, after_name: str, groups: dict[str, list[str]]) -> str:
    """Markdown report: counts first, then the case ids of each group."""
    total = sum(len(ids) for ids in groups.values())
    before_pass = len(groups["still_passing"]) + len(groups["regressed"])
    after_pass = len(groups["still_passing"]) + len(groups["fixed"])
    lines = [
        f"# {after_name} vs {before_name}",
        "",
        f"Pass: {before_pass}/{total} → {after_pass}/{total}",
        "",
        "| Group | Count | Cases |",
        "|---|---|---|",
    ]
    for name in ("regressed", "fixed", "still_failing", "still_passing"):
        ids = groups[name]
        lines.append(f"| {name.replace('_', ' ')} | {len(ids)} | {', '.join(ids) or '-'} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("before", type=Path, help="baseline run (JSONL)")
    parser.add_argument("after", type=Path, help="new run (JSONL)")
    args = parser.parse_args()

    groups = compare(load_statuses(args.before), load_statuses(args.after))
    report = build_report(args.before.stem, args.after.stem, groups)
    out = args.after.with_name(f"{args.after.stem}_vs_{args.before.stem}.md")
    out.write_text(report, encoding="utf-8")
    print(report)
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
