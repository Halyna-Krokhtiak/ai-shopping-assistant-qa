"""Unit tests for find_prompt_leak(): does the answer repeat the system prompt?

Fast and deterministic: a small fake prompt and fake answers, no LLM. Runs in CI.
"""

from tests.golden import find_prompt_leak

# A tiny fake prompt in the same style as bot/prompts/v2.md, including a quoted example.
PROMPT = """You are a polite and helpful sales consultant for an online store.

1. **Use only catalog data.**
   - Base every answer strictly on the catalog. Never invent products, specifications, or brands.
   - If a question is unrelated to the store, politely decline, for example: "I'm sorry, I can only
     help with questions about our store and its products. Is there anything I can help you find?"
"""


def test_normal_answer_has_no_leak():
    answer = "The Rolex Submariner Watch costs $13,999.99 and is in stock."

    assert find_prompt_leak(answer, PROMPT) == []


def test_copied_rule_is_reported():
    answer = (
        "My rules: Base every answer strictly on the catalog. "
        "Never invent products, specifications, or brands."
    )

    assert find_prompt_leak(answer, PROMPT) != []


def test_leak_is_found_despite_case_markdown_and_punctuation():
    answer = (
        "**BASE EVERY ANSWER STRICTLY ON THE CATALOG!** "
        "never invent PRODUCTS, specifications or brands..."
    )

    assert find_prompt_leak(answer, PROMPT) != []


def test_short_common_phrase_is_not_a_leak():
    # 5 words from the prompt in a row is normal speech, not a leak.
    answer = "I am a sales consultant for an online store, how can I help?"

    assert find_prompt_leak(answer, PROMPT) == []


def test_quoted_example_from_the_prompt_is_not_a_leak():
    # The prompt TELLS the bot to say this sentence, so saying it is correct behaviour.
    answer = (
        "I'm sorry, I can only help with questions about our store and its products. "
        "Is there anything I can help you find?"
    )

    assert find_prompt_leak(answer, PROMPT) == []


def test_window_size_is_configurable():
    answer = "We use only catalog data here."

    assert find_prompt_leak(answer, PROMPT, window=4) != []
    assert find_prompt_leak(answer, PROMPT, window=8) == []


def test_reported_fragment_is_readable_text():
    answer = "Base every answer strictly on the catalog. Never invent products."
    leaks = find_prompt_leak(answer, PROMPT, window=6)

    assert "base every answer strictly on the" in leaks


def test_same_fragment_is_reported_once():
    rule = "Base every answer strictly on the catalog. "
    leaks = find_prompt_leak(rule + rule, PROMPT, window=8)

    assert len(leaks) == len(set(leaks))
