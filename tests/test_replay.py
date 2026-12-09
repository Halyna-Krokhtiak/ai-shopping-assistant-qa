"""Replay real recorded bot answers through the oracle. No LLM, runs in CI."""

import json
from pathlib import Path

import pytest

from tests.golden import check_answer, load_cases

REPLAY_FILE = Path(__file__).resolve().parent.parent / "data" / "replay" / "answers.jsonl"
CASES = {case["id"]: case for case in load_cases()}


def load_replay_set() -> list[dict]:
    with REPLAY_FILE.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


RECORDS = load_replay_set()


@pytest.mark.parametrize(
    "record", RECORDS, ids=[f"{r['case_id']}-{r['source'][:15]}" for r in RECORDS]
)
def test_oracle_verdict_on_recorded_answer_is_unchanged(record):
    assert record["case_id"] in CASES, f"Replay record points to unknown case {record['case_id']}"
    result = check_answer(CASES[record["case_id"]], record["answer"])
    verdict = "pass" if result.passed else "fail"

    assert verdict == record["expected"], (
        f"Oracle verdict changed for {record['case_id']} ({record['source']}): "
        f"{record['expected']} -> {verdict}\n"
        f"{result}\n"
        f"Answer:\n{record['answer']}"
    )
