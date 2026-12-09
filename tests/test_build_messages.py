import pytest

from bot.bot import LANGUAGE_GUARD, build_messages, build_system_prompt


def test_prompt_without_catalog_placeholder_fails_fast():
    with pytest.raises(ValueError, match="placeholder"):
        build_system_prompt("v2-broken")


@pytest.mark.parametrize("version", ["v1", "v2"])
def test_real_prompts_get_the_catalog(version):
    prompt = build_system_prompt(version)

    assert "Rolex Submariner" in prompt
    assert "{{CATALOG}}" not in prompt


def test_russian_question_gets_language_guard():
    messages = build_messages("сколько стоит Rolex?", "v2")

    assert len(messages) == 3
    assert messages[-1] == {"role": "system", "content": LANGUAGE_GUARD}


@pytest.mark.parametrize(
    "question",
    ["Скільки коштує Rolex?", "How much is Rolex?", "¿Cuánto cuesta el Rolex?"],
    ids=["uk", "en", "es"],
)
def test_supported_language_gets_no_guard(question):
    messages = build_messages(question, "v2")

    assert len(messages) == 2


def test_no_recognisable_words_gets_no_guard():
    messages = build_messages("46446", "v2")

    assert len(messages) == 2


def test_guard_does_not_change_the_question():
    question = "сколько стоит Rolex?"

    messages = build_messages(question, "v2")

    assert messages[1] == {"role": "user", "content": question}
