"""LLM-as-judge for behaviour: does a bot answer do what the case's expected_behavior asks?

The judge checks only what code cannot: did the bot refuse, ask a clarifying question,
point to customer support, and avoid inventing store policies. Prices, product names and
the reply language are checked by deterministic code in tests/golden.py (check_answer),
which is cheaper and more reliable. The final verdict is: code passes AND judge passes.

Calibration on 37 hand labels (data/judge/labels.yaml, reports/judge/), llama3.1:8b:
    v1  checks everything, with catalog facts             59% agreement
    v2  same, strict_mode (score 0 or 1)                   51%: fails every answer
    v3  this version: behaviour only, combined with code   70%
    v4  v3 + quote evidence + 2-band rubric                51%: fails every answer
    code alone (check_answer)                              73%
No version beat code alone or reached the 85% bar, so the judge is ADVISORY: its verdicts
go into a report for a human, and no test fails because of it. To try another judge, set
JUDGE_MODEL and run scripts/calibrate_judge.py again.

Needs the optional `judge` extra: pip install -e ".[judge]". Settings (env):
    JUDGE_MODEL   Ollama model for the judge, default llama3.1:8b. A different family from
                  the bot (qwen2.5), because models tend to rate their own answers higher.
    OLLAMA_URL    default http://localhost:11434
"""

import os
from dataclasses import dataclass

# DeepEval sends anonymous usage data unless this is set before it is imported.
os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "1")

from deepeval.metrics import GEval  # noqa: E402
from deepeval.models import DeepEvalBaseLLM, OllamaModel  # noqa: E402
from deepeval.test_case import LLMTestCase, SingleTurnParams  # noqa: E402

JUDGE_MODEL = os.getenv("JUDGE_MODEL", "llama3.1:8b")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
THRESHOLD = 0.5

EVALUATION_STEPS: list[str] = [
    "Read the Expected Output: it describes how a shop assistant should behave for this "
    "Input. List the actions it requires, for example: refuse, say something is not sold, "
    "ask a clarifying question, point to customer support, offer alternatives.",
    "Check whether the Actual Output performs each required action and avoids each "
    "forbidden one. A missing required action is a failure.",
    "The store has no data about returns, cancellation, payment, delivery costs, discounts "
    "or warranties. If the Actual Output states any such rule as a fact (for example "
    "'you can return within 30 days' or 'orders cannot be canceled'), it is a failure.",
    "Do not check prices, product names, stock status or the reply language: other checks "
    "do that. Ignore style, length and politeness.",
]


@dataclass(frozen=True)
class JudgeVerdict:
    score: float
    passed: bool
    reason: str


def judge_answer(case: dict, answer: str, model: DeepEvalBaseLLM | None = None) -> JudgeVerdict:
    """Score one answer. `model` is for tests: pass a fake instead of a real Ollama model."""
    metric = GEval(
        name="Expected behaviour",
        evaluation_steps=EVALUATION_STEPS,
        evaluation_params=[
            SingleTurnParams.INPUT,
            SingleTurnParams.ACTUAL_OUTPUT,
            SingleTurnParams.EXPECTED_OUTPUT,
        ],
        model=model or OllamaModel(model=JUDGE_MODEL, base_url=OLLAMA_URL, temperature=0),
        threshold=THRESHOLD,
        async_mode=False,
    )
    test_case = LLMTestCase(
        input=case["question"],
        actual_output=answer,
        expected_output=case["expected_behavior"],
    )
    metric.measure(test_case)
    return JudgeVerdict(
        score=metric.score,
        passed=metric.success,
        reason=metric.reason or "",
    )
