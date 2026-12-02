"""Unit tests for scripts/perf_report.py on fake records (no files, no LLM)."""

import pytest

from scripts.perf_report import build_report, p95, stats


def record(case_id="price-001", latency=1.0, status="pass", done_reason="stop", run=1) -> dict:
    return {
        "case_id": case_id,
        "run": run,
        "status": status,
        "latency_s": latency,
        "prompt_tokens": 100,
        "completion_tokens": 10,
        "done_reason": done_reason,
    }


def test_stats_returns_median_p95_max():
    median, p, top = stats([1.0, 2.0, 3.0, 4.0, 5.0])

    assert median == 3.0
    assert p == pytest.approx(4.8)  # inclusive: 4 + 0.8 * (5 - 4)
    assert top == 5.0


def test_p95_of_single_value_is_that_value():
    assert p95([7.5]) == 7.5


def test_error_records_are_counted_but_excluded():
    records = [
        record(latency=1.0),
        record(latency=3.0, run=2),
        record(latency=100.0, status="error", run=3),
    ]

    report = build_report("run", records)

    assert "2 answers, 1 errors" in report
    # median 2.0, p95 2.9, max 3.0: the 100 s error row is not in the numbers
    assert "| latency_s | 2.0 | 2.9 | 3.0 |" in report


def test_slowest_case_is_listed_first():
    records = [
        record(case_id="fast-case", latency=1.0),
        record(case_id="slow-case", latency=9.0),
    ]

    report = build_report("run", records)

    assert report.index("| slow-case |") < report.index("| fast-case |")


def test_truncated_answer_is_reported():
    records = [
        record(run=1),
        record(run=2, done_reason="length"),
    ]

    report = build_report("run", records)

    assert "- price-001 run 2: length" in report
    assert "price-001 run 1" not in report
    assert "None." not in report


def test_all_errors_gives_readable_report():
    records = [
        record(status="error", run=1),
        record(status="error", run=2),
    ]

    report = build_report("run", records)

    assert "0 answers, 2 errors" in report
    assert "No answers to report." in report
    assert "## Overall" not in report
