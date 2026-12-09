"""Unit tests for tests/language.py (no LLM)."""

import pytest

from bot.language import detect_language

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


def test_short_russian_is_detected_by_words():
    # No ы/э/ъ/ё here: "да" and "вот" are Russian-only words (tie-breaker).
    assert detect_language("Да, вот") == "ru"


@pytest.mark.parametrize(
    "question",
    ["сколько стоит Rolex?", "нужна доставка Rolexа домой"],
    ids=["price-045", "shipping-046"],
)
def test_short_russian_question_is_ru(question):
    assert detect_language(question) == "ru"


# Real answer to price-045 "сколько стоит Rolex?",
# reports/2026-12-03_1235_qwen2.5-7b_v1.txt. Russian, but none of ы/э/ъ/ё.
F37_RUSSIAN_ANSWER = (
    "Rolex имеет несколько моделей в нашем каталоге:\n\n"
    "1. Rolex Cellini Date Black Dial - $8,999.99, доступен для покупки.\n"
    "2. Rolex Cellini Moonphase - $12,999.99, доступен для покупки.\n"
    "3. Rolex Datejust - $10,999.99, доступен для покупки.\n"
    "4. Rolex Submariner Watch - $13,999.99, доступен для покупки.\n\n"
    "Пожалуйста, уточните, какой именно Rolex вас интересует."
)


def test_russian_answer_without_russian_letters():
    assert detect_language(F37_RUSSIAN_ANSWER) == "ru"
