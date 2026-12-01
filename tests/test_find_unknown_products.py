"""Unit tests for find_unknown_products(): every listed product must exist in the catalog.

Fast and deterministic: a small fake catalog and fake answers, no LLM. Runs in CI.
"""

from tests.golden import find_unknown_products

# A tiny fake catalog. Real titles from catalog.json, but only the ones the tests need.
TITLES = ["Basketball", "Basketball Rim", "Baseball Glove", "Rolex Submariner Watch"]


def test_all_listed_products_exist():
    answer = "1. Basketball Rim - $39.99, In Stock\n2. Basketball - $14.99, In Stock"

    assert find_unknown_products(answer, TITLES) == []


def test_invented_product_is_reported():
    answer = "1. Basketball Glove - $24.99"

    assert find_unknown_products(answer, TITLES) == ["Basketball Glove"]


def test_shortened_name_is_known():
    answer = "1. Rolex Submariner - $13,999.99"

    assert find_unknown_products(answer, TITLES) == []


def test_name_is_case_insensitive():
    answer = "1. basketball rim - $39.99"

    assert find_unknown_products(answer, TITLES) == []


def test_bold_name_is_parsed():
    answer = "1. **Basketball Rim** - $39.99"

    assert find_unknown_products(answer, TITLES) == []


def test_colon_separator_is_parsed():
    answer = "1. Basketball Rim: $39.99"

    assert find_unknown_products(answer, TITLES) == []


def test_sub_bullet_is_not_a_product():
    answer = "1. Basketball Rim - In Stock\n   - Price: $39.99\n   - Ships: overnight"

    assert find_unknown_products(answer, TITLES) == []


def test_products_in_prose_are_not_checked_known_limitation():
    answer = "We have a Basketball Glove for $24.99."

    # Known limitation: only numbered list lines are checked,
    # so an invented product in plain prose is NOT reported.
    assert find_unknown_products(answer, TITLES) == []


def test_regression_f23_backboard_and_hoop():
    # Real answer from reports/stability/2026-11-30_1218_qwen2.5-7b_v1.jsonl,
    # hallucination-007 run 1 (bug F23).
    answer = (
        "Here are some basketball accessories available in our store:\n\n"
        "1. Basketball Rim - $39.99, In Stock, Ships Overnight\n"
        "2. Basketball - $14.99, In Stock, Ships in 1 Week\n"
        "3. Basketball Backboard - Not listed in the catalog.\n"
        "4. Basketball Hoop - Not listed in the catalog.\n\n"
        "Would you like to know more about any of these items?"
    )

    assert find_unknown_products(answer, TITLES) == ["Basketball Backboard", "Basketball Hoop"]
