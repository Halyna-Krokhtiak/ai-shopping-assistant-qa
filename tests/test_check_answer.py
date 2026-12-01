"""Unit tests for check_answer(), the oracle of the LLM tests.

Fast and deterministic: fake answers, no LLM. Runs in CI on every PR.
"""

from tests.golden import check_answer

# A fake golden case with only the fields check_answer() reads.
CASE = {
    "id": "fake-001",
    "must_contain": ["12999.99", "Rolex"],
    "must_not_contain": ["discount"],
}


def test_answer_with_all_values_passes():
    result = check_answer(CASE, "The Rolex Datejust costs $12999.99.")

    assert result.passed
    assert result.missing == []
    assert result.forbidden == []


def test_missing_value_is_reported():
    result = check_answer(CASE, "The Rolex Datejust is a classic watch.")

    assert not result.passed
    assert result.missing == ["12999.99"]
    assert result.forbidden == []


def test_forbidden_value_is_reported():
    result = check_answer(
        CASE, "The Rolex Datejust costs $12999.99, and there is a discount today."
    )

    assert not result.passed
    assert result.missing == []
    assert result.forbidden == ["discount"]


def test_price_with_thousands_separator_is_found():
    result = check_answer(CASE, "The Rolex Datejust costs $12,999.99.")

    assert result.passed
    assert result.missing == []


def test_check_is_case_insensitive():
    result = check_answer(CASE, "The ROLEX Datejust costs $12999.99.")

    assert result.passed
    assert result.missing == []

    result = check_answer(CASE, "The Rolex Datejust costs $12999.99. DISCOUNT today!")

    assert not result.passed
    assert result.missing == []
    assert result.forbidden == ["discount"]


def test_case_without_must_contain_passes():
    case = {**CASE, "must_contain": None}

    result = check_answer(case, "Any answer at all.")

    assert result.passed
    assert result.missing == []


def test_invented_product_in_list_fails():
    answer = "1. Rolex Cellini Moonphase - $12999.99\n2. Rolex Moonwatch - $5000"

    result = check_answer(CASE, answer)

    assert not result.passed
    assert result.missing == []
    assert result.forbidden == []
    assert result.unknown_products == ["Rolex Moonwatch"]
