"""Ask the real bot every golden case and check the answer.

Slow: calls the LLM, needs Ollama running. Marked `llm`, so it runs
only with `-m llm` or `python scripts/run_llm_tests.py`.
"""

import pytest

from bot.bot import ask
from tests.golden import case_id, check_answer, load_cases

CASES = load_cases()
SUBSTRING_CASES = [
    case for case in CASES if case.get("must_contain") or case.get("must_not_contain")
]


@pytest.mark.llm
@pytest.mark.parametrize("case", SUBSTRING_CASES, ids=case_id)
def test_bot_answer_matches_golden_case(case, bot_settings):
    response = ask(case["question"], bot_settings)
    answer = response.text
    result = check_answer(case, answer)

    # One assert at the end, so a single run reports ALL problems of the case,
    # and the bot answer is in the message, so you can triage without rerunning.
    assert result.passed, (
        f"question ({case['language']}): {case['question']}\n"
        f"missing: {result.missing}\n"
        f"forbidden: {result.forbidden}\n"
        f"unknown products: {result.unknown_products}\n"
        f"wrong language: {result.wrong_language}\n"
        f"leaked prompt: {result.leaked_prompt[:3]}\n"
        f"--- bot answer ---\n{answer}"
        f"leaked prompt: {result.leaked_prompt}\n"
    )
    assert response.done_reason != "length", (
        f"answer was cut at the num_predict limit\n--- bot answer ---\n{answer}"
    )
