"""Make a labelling sheet from a recorded run: one entry per answer to judge by hand.

    python -m scripts.label_sheet reports/stability/<run>.jsonl

Writes data/judge/labels.yaml (UTF-8) and refuses to overwrite it, because it holds hand labels.

Only cases with expected_behavior are included: that is what the judge will check.
Fill `human` with pass or fail and add a short `note`, before you see any judge verdict.
"""

import argparse
import json
from pathlib import Path

import yaml

from tests.golden import load_cases

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "data" / "judge" / "labels.yaml"


class _LiteralDumper(yaml.SafeDumper):
    """Write multi-line strings as readable | blocks instead of one line with \\n."""


def _str_representer(dumper: yaml.SafeDumper, value: str) -> yaml.ScalarNode:
    style = "|" if "\n" in value else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style=style)


_LiteralDumper.add_representer(str, _str_representer)


def build_sheet(records: list[dict], cases: list[dict]) -> dict:
    """{"source": ..., "labels": [...]}: one label entry per recorded answer with a criterion."""
    by_id = {case["id"]: case for case in cases}
    labels = []
    for record in records:
        case = by_id.get(record["case_id"])
        if not case or not case.get("expected_behavior") or record["status"] == "error":
            continue
        labels.append(
            {
                "case_id": record["case_id"],
                "run": record["run"],
                "question": case["question"],
                "expected_behavior": case["expected_behavior"],
                "answer": record["answer"],
                "human": "",
                "note": "",
            }
        )
    return {"labels": labels}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("jsonl", type=Path, help="recorded run")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="where to write the sheet")
    parser.add_argument("--force", action="store_true", help="overwrite an existing sheet")
    args = parser.parse_args()

    if args.out.exists() and not args.force:
        raise SystemExit(f"{args.out} already exists (it may hold your labels). Use --force.")

    with args.jsonl.open(encoding="utf-8") as f:
        records = [json.loads(line) for line in f if line.strip()]
    sheet = {"source": args.jsonl.as_posix(), **build_sheet(records, load_cases())}

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as f:
        yaml.dump(sheet, f, Dumper=_LiteralDumper, allow_unicode=True, sort_keys=False, width=100)
    print(f"Saved {len(sheet['labels'])} labels to {args.out}")


if __name__ == "__main__":
    main()
