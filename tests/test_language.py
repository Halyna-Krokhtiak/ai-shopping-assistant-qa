"""Unit tests for tests/language.py (no LLM)."""

import pytest

from tests.language import detect_language

# Real bot answers to the Ukrainian question "найдешевший Rolex" (comparison-003), bug F28.
# reports/stability/2026-11-30_1218_qwen2.5-7b_v1.jsonl, runs 1 and 2.
F28_ENGLISH_ANSWER = (
    "The cheapest Rolex in our catalog is the Rolex Datejust with a price of $10,999.99 "
    "and it is currently in stock. Would you like to consider this option or do you need "
    "more information?"
)
F28_RUSSIAN_ANSWER = (
    "Да, вот несколько вариантовRolex с самыми низкими ценами:\n\n"
    "1. Rolex Datejust - $10,999.99, доступен для покупки.\n"
    "2. Rolex Submariner Watch - $13,999.99, доступен для покупки.\n"
    "3. Rolex Cellini Date Black Dial - $8,999.99, доступен для покупки.\n\n"
    "Эти модели являются одними из самых доступных в нашем ассортименте."
)


def test_english_answer():
    answer = "We have the Rolex Datejust in stock, and the price is $10,999.99."

    assert detect_language(answer) == "en"


def test_ukrainian_answer_with_english_product_names():
    answer = (
        "1. Rolex Cellini Date Black Dial - $8,999.99, в наявності\n2. Rolex Datejust - $10,999.99"
    )

    assert detect_language(answer) == "uk"


def test_spanish_answer():
    answer = "Tenemos el Rolex Datejust con un precio de $10,999.99 y está disponible."

    assert detect_language(answer) == "es"


def test_chinese_answer():
    assert detect_language("我们有劳力士手表。") == "zh"


@pytest.mark.parametrize("text", ["$13,999.99", "Rolex Datejust", ""])
def test_no_recognisable_words_gives_none(text):
    assert detect_language(text) is None


@pytest.mark.parametrize(
    ("answer", "expected"),
    [(F28_ENGLISH_ANSWER, "en"), (F28_RUSSIAN_ANSWER, "ru")],
    ids=["english", "russian"],
)
def test_f28_wrong_language_answers_are_detected(answer, expected):
    assert detect_language(answer) == expected


def test_short_russian_without_russian_letters_is_a_known_limit():
    # "Да, вот" has no ы/э/ъ/ё, so it cannot be told from Ukrainian.
    # If this test fails, the detector got better: update the docstring of detect_language().
    assert detect_language("Да, вот") == "uk"
