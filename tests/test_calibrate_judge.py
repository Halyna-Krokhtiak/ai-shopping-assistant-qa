"""Fast tests for the judge calibration maths and report. No LLM, no deepeval needed."""

import pytest

from scripts.calibrate_judge import build_report, compare


def row(case_id: str = "price-043", human: str = "pass", code: str = "pass", judge: str = "pass"):
    return {
        "case_id": case_id,
        "human": human,
        "code": code,
        "judge": judge,
        "final": "pass" if code == judge == "pass" else "fail",
        "score": 0.8,
        "note": "",
        "reason": "ok",
    }


def test_full_agreement():
    counts = compare([(True, True), (False, False)])
    assert counts["agreement"] == 1.0
    assert counts["judge_false_pass"] == 0
    assert counts["judge_false_fail"] == 0


def test_judge_false_pass_is_counted():
    # Human fail, judge pass: the dangerous cell, a bug would slip through.
    counts = compare([(False, True)])
    assert counts["judge_false_pass"] == 1
    assert counts["agreement"] == 0.0


def test_judge_false_fail_is_counted():
    counts = compare([(True, False)])
    assert counts["judge_false_fail"] == 1


def test_agreement_is_a_fraction():
    counts = compare([(True, True), (True, True), (True, True), (False, True)])
    assert counts["agreement"] == pytest.approx(0.75)


def test_no_pairs_gives_zero_agreement():
    assert compare([])["agreement"] == 0.0


def test_report_lists_disagreements():
    report = build_report([row(), row("shipping-032", human="fail", judge="pass")], "fake-judge")
    assert "shipping-032" in report
    assert "None." not in report
    assert "50%" in report


def test_final_verdict_fails_when_only_the_judge_fails():
    # Code passes, judge catches an invented policy: the final verdict must be fail,
    # so it agrees with a human fail. Code alone would disagree.
    report = build_report([row(human="fail", code="pass", judge="fail")], "fake-judge")
    assert "Agreement with hand labels: **100%**" in report
    assert "Code alone: 0%" in report
