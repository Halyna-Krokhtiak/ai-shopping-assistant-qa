from scripts.compare_runs import build_report, compare


def test_fixed_and_regressed_are_separate():
    before = {"a": "fail", "b": "pass"}
    after = {"a": "pass", "b": "fail"}

    groups = compare(before, after)

    assert groups == {
        "fixed": ["a"],
        "regressed": ["b"],
        "still_failing": [],
        "still_passing": [],
    }


def test_same_pass_rate_can_hide_regression():
    before = {"a": "fail", "b": "pass"}
    after = {"a": "pass", "b": "fail"}

    groups = compare(before, after)
    report = build_report("before", "after", groups)

    assert "Pass: 1/2 → 1/2" in report
    assert "| regressed | 1 | b |" in report


def test_error_counts_as_not_pass():
    groups = compare({"a": "error"}, {"a": "pass"})

    assert groups["fixed"] == ["a"]


def test_case_missing_in_one_run_is_ignored():
    before = {"a": "pass", "x": "fail"}
    after = {"a": "pass"}

    groups = compare(before, after)
    all_ids = [case_id for ids in groups.values() for case_id in ids]

    assert "x" not in all_ids
    assert all_ids == ["a"]
