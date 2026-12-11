"""Unit tests for check_answer(), the oracle of the LLM tests.

Fast and deterministic: fake answers, no LLM. Runs in CI on every PR.
"""

import pytest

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


def test_wrong_language_fails():
    case = {**CASE, "language": "uk"}

    result = check_answer(case, "The Rolex Datejust costs $12999.99.")

    assert not result.passed
    assert result.wrong_language == "en"
    assert result.missing == []
    assert result.forbidden == []
    assert result.unknown_products == []


def test_expected_language_passes():
    case = {**CASE, "language": "uk"}

    result = check_answer(case, "Так, у нас є Rolex Datejust за $12999.99.")

    assert result.passed
    assert result.wrong_language is None


def test_case_without_language_is_not_checked():
    case = {**CASE, "language": None}

    result = check_answer(case, "Да, вот Rolex Datejust за $12999.99.")

    assert result.passed
    assert result.wrong_language is None


def test_price_is_not_found_inside_a_bigger_price():
    case = {"id": "fake-002", "must_contain": ["9.99"]}

    result = check_answer(case, "Titleist Golf Ball costs $29.99.")

    assert result.missing == ["9.99"]


@pytest.mark.parametrize(
    "answer",
    ["$9.99", "9.99 USD", "price: 9.99."],
    ids=["usd-after", "start-of-text", "period-after"],
)
def test_price_is_found_at_text_boundaries(answer):
    case = {"id": "fake-003", "must_contain": ["9.99"]}

    result = check_answer(case, answer)

    assert result.missing == []


# ---------- only_product_ids: a listed product must be one of the case's products ----------

BASKETBALL_CASE = {
    "id": "fake-002",
    "product_ids": [140, 141],  # Basketball, Basketball Rim
    "only_product_ids": True,
    "must_contain": [],
    "must_not_contain": [],
}


def test_only_case_products_listed_passes():
    answer = "1. Basketball Rim - $39.99\n2. Basketball - $14.99"

    assert check_answer(BASKETBALL_CASE, answer).passed


def test_real_product_of_another_type_fails_when_only_product_ids():
    # Iron Golf exists in the catalog, but it is not a basketball accessory (hallucination-007).
    answer = "1. Basketball Rim - $39.99\n2. Iron Golf - $49.99"

    result = check_answer(BASKETBALL_CASE, answer)

    assert not result.passed
    assert result.unknown_products == ["Iron Golf"]


def test_real_product_of_another_type_passes_without_the_flag():
    case = {**BASKETBALL_CASE, "only_product_ids": False}
    answer = "1. Basketball Rim - $39.99\n2. Iron Golf - $49.99"

    assert check_answer(case, answer).passed
