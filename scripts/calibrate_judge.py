"""Calibrate the LLM judge: compare its verdicts with hand labels.

The verdict that is calibrated is the one tests will use: code passes (check_answer) AND
the judge passes. Agreement of the code alone is shown too, to see what the judge adds.

    python -m scripts.calibrate_judge
    python -m scripts.calibrate_judge --labels data/judge/labels.yaml

Asks the judge once per labelled answer (the bot is not asked) and writes
reports/judge/<date>_<time>_<judge model>_calibration.md.
"""

import argparse
from datetime import datetime
from pathlib import Path

import yaml

from tests.golden import check_answer, load_cases

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LABELS = ROOT / "data" / "judge" / "labels.yaml"
OUT_DIR = ROOT / "reports" / "judge"


def load_labels(path: Path) -> list[dict]:
    """Read the labelling sheet; every entry must have human: pass or fail."""
    with path.open(encoding="utf-8") as f:
        labels = yaml.safe_load(f)["labels"]
    unlabelled = [label["case_id"] for label in labels if label["human"] not in ("pass", "fail")]
    if unlabelled:
        raise SystemExit(f"Not labelled yet: {', '.join(unlabelled)}")
    return labels


def compare(pairs: list[tuple[bool, bool]]) -> dict:
    """Confusion matrix for (human_passed, judge_passed) pairs.

    judge_false_pass (human fail, judge pass) is the dangerous one: a bug slips through.
    """
    counts = {"both_pass": 0, "both_fail": 0, "judge_false_pass": 0, "judge_false_fail": 0}
    for human, judge in pairs:
        if human and judge:
            counts["both_pass"] += 1
        elif not human and not judge:
            counts["both_fail"] += 1
        elif judge:
            counts["judge_false_pass"] += 1
        else:
            counts["judge_false_fail"] += 1
    total = len(pairs)
    agreed = counts["both_pass"] + counts["both_fail"]
    counts["total"] = total
    counts["agreement"] = agreed / total if total else 0.0
    return counts


def build_report(rows: list[dict], judge_model: str) -> str:
    """Markdown report. Each row: case_id, human, code, judge, final, score, note, reason."""
    counts = compare([(row["human"] == "pass", row["final"] == "pass") for row in rows])
    code_only = compare([(row["human"] == "pass", row["code"] == "pass") for row in rows])
    lines = [
        f"# Judge calibration: {judge_model}",
        "",
        "Final verdict = code (check_answer) pass AND judge pass.",
        "",
        f"Agreement with hand labels: **{counts['agreement']:.0%}** "
        f"({counts['both_pass'] + counts['both_fail']} of {counts['total']}). "
        f"Code alone: {code_only['agreement']:.0%}.",
        "",
        "| | final pass | final fail |",
        "|---|---|---|",
        f"| **human pass** | {counts['both_pass']} | {counts['judge_false_fail']} |",
        f"| **human fail** | {counts['judge_false_pass']} | {counts['both_fail']} |",
        "",
        "## Disagreements",
        "",
    ]
    disagreements = [row for row in rows if row["human"] != row["final"]]
    if not disagreements:
        lines.append("None.")
    else:
        lines += ["| case | human | code | judge | score | human note | judge reason |"]
        lines += ["|---|---|---|---|---|---|---|"]
        for row in disagreements:
            lines.append(
                f"| {row['case_id']} | {row['human']} | {row['code']} | {row['judge']} "
                f"| {row['score']:.1f} | {row['note']} | {row['reason']} |"
            )
    return "\n".join(lines) + "\n"


def main() -> None:
    # Imported here, not at the top: the fast unit tests import this module in CI,
    # where the optional `judge` extra (deepeval) is not installed.
    from tests.judge import JUDGE_MODEL, judge_answer

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--labels", type=Path, default=DEFAULT_LABELS, help="labelling sheet")
    args = parser.parse_args()

    cases = {case["id"]: case for case in load_cases()}
    rows = []
    for label in load_labels(args.labels):
        # The sheet's expected_behavior wins: it is the text the human labelled against.
        case = {**cases[label["case_id"]], "expected_behavior": label["expected_behavior"]}
        code = "pass" if check_answer(case, label["answer"]).passed else "fail"
        verdict = judge_answer(case, label["answer"])
        judge = "pass" if verdict.passed else "fail"
        final = "pass" if code == judge == "pass" else "fail"
        print(f"{label['case_id']:<20} human {label['human']:<4}  code {code:<4}  judge {judge}")
        rows.append(
            {
                "case_id": label["case_id"],
                "human": label["human"],
                "code": code,
                "judge": judge,
                "final": final,
                "score": verdict.score,
                "note": label["note"],
                "reason": verdict.reason.replace("\n", " ").replace("|", "/"),
            }
        )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M")
    model = JUDGE_MODEL.replace(":", "-").replace("/", "-")
    path = OUT_DIR / f"{timestamp}_{model}_calibration.md"
    path.write_text(build_report(rows, JUDGE_MODEL), encoding="utf-8")
    print(f"\nSaved: {path}")


if __name__ == "__main__":
    main()
