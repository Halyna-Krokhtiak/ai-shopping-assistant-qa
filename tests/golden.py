"""Shared helpers for tests that use the golden dataset.

Imported by test_golden_dataset.py and test_bot_golden.py, so the loading
logic lives in one place.
"""

import functools
import json
import re
from dataclasses import dataclass
from pathlib import Path

import yaml

from bot.language import detect_language

ROOT = Path(__file__).resolve().parent.parent
CASES_PATH = ROOT / "data" / "golden" / "cases.yaml"
CATALOG_PATH = ROOT / "data" / "catalog.json"


def load_cases() -> list[dict]:
    """Read cases.yaml and return the list of cases."""
    with open(CASES_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f) or []


def load_catalog_by_id() -> dict[int, dict]:
    """Read catalog.json and return {product_id: product}."""
    with open(CATALOG_PATH, encoding="utf-8") as f:
        products = json.load(f)
    return {product["id"]: product for product in products}


@functools.cache
def load_catalog_titles() -> list[str]:
    """All product titles from catalog.json."""
    return [product["title"] for product in load_catalog_by_id().values()]


def case_id(case: dict) -> str:
    """Readable test name in pytest output, e.g. test_x[price-001]."""
    return case.get("id", "<missing id>")


# A comma or space between digits, followed by exactly 3 digits: a thousands separator.
# "12,999.99" -> "12999.99", "13 999.99" -> "13999.99", but "1,5" and "3, 4" stay as they are.
THOUSANDS_SEPARATOR = re.compile(r"(?<=\d)[,\s](?=\d{3}(?!\d))")


def normalize(text: str) -> str:
    """Prepare text for substring checks: lowercase and no thousands separators."""
    return THOUSANDS_SEPARATOR.sub("", text).lower()


@dataclass(frozen=True)
class CheckResult:
    """What a golden-case check found in one bot answer."""

    missing: list[str]
    forbidden: list[str]
    unknown_products: list[str]
    wrong_language: str | None

    @property
    def passed(self) -> bool:
        """True when nothing is missing, forbidden or invented."""
        return (
            not self.missing
            and not self.forbidden
            and not self.unknown_products
            and self.wrong_language is None
        )


NUMBER = re.compile(r"\d+(\.\d+)?")


def contains(text: str, value: str) -> bool:
    """Substring check, but a number must not be part of a bigger number ("9.99" vs "29.99")."""
    if NUMBER.fullmatch(value):
        return re.search(rf"(?<![\d.]){re.escape(value)}(?!\d)", text) is not None
    return value in text


def check_answer(case: dict, answer: str) -> CheckResult:
    """Compare one bot answer with the case's must_contain / must_not_contain.

    Reports the result and never asserts: the caller decides what to do with it
    (a pytest test asserts, the stability script counts).
    """
    normalized = normalize(answer)
    missing = [
        value
        for value in case.get("must_contain") or []
        if not contains(normalized, normalize(value))
    ]
    forbidden = [
        value
        for value in case.get("must_not_contain") or []
        if contains(normalized, normalize(value))
    ]
    return CheckResult(
        missing=missing,
        forbidden=forbidden,
        unknown_products=find_unknown_products(answer, load_catalog_titles()),
        wrong_language=find_wrong_language(case.get("language"), answer),
    )


def find_wrong_language(expected: str | None, answer: str) -> str | None:
    """The detected language if it is not the expected one, else None.

    None also when there is nothing to check: the case has no language
    (language: null) or the answer has no recognisable words.
    """
    if expected is None:
        return None
    detected = detect_language(answer)
    if detected is None or detected == expected:
        return None
    return detected


# A numbered list line: "1. Name - ...", "2) **Name**: ...". Captures the name.
LIST_ITEM = re.compile(r"^\s*\d+[.)]\s*\**(.+?)\**\s*(?:[-–—]|:)\s", re.MULTILINE)


def find_unknown_products(answer: str, catalog_titles: list[str]) -> list[str]:
    """Product names from numbered list lines in the answer that are not in the catalog.

    A name is known if it is part of a catalog title (case-insensitive), so a shortened
    name like "Rolex Submariner" passes. Limitations: products mentioned in prose are not
    checked; translated names are reported as unknown; very short names ("Ball") pass.
    """
    titles = [title.lower() for title in catalog_titles]
    unknown = []
    for name in LIST_ITEM.findall(answer):
        name = name.strip()
        if not any(name.lower() in title for title in titles):
            unknown.append(name)
    return unknown
