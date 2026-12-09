"""Detect the language of a bot answer without an LLM or a library."""

import re

WORD = re.compile(r"[^\W\d_]+")  # one word = letters only (no digits, no "_"), any alphabet
CYRILLIC = re.compile(r"[а-яёіїєґ]")
CJK = re.compile(r"[一-鿿]")  # Chinese characters

UKRAINIAN_LETTERS = set("іїєґ")  # never used in Russian
RUSSIAN_LETTERS = set("ыэъё")  # never used in Ukrainian

# Frequent short words used in only one of the two languages: a tie-breaker for answers
# without the letters above, e.g. "Пожалуйста, уточните, какой именно Rolex".
UKRAINIAN_WORDS = set("і й та що це як так який яка які є немає ні будь ласка ми ви".split())
RUSSIAN_WORDS = set(
    "и что это как вот да какой какая какие есть нет пожалуйста именно мы вы сколько стоит "
    "нужна нужно можно хочу где".split()
)

# Short, frequent words. Product names ("Rolex Datejust") are deliberately not here,
# so English product names inside a Ukrainian answer do not count as English.
ENGLISH_WORDS = set(
    "the and is are we you it of to in for with have has our "
    "this that would like currently price".split()
)
SPANISH_WORDS = set(
    "el la los las y es son de del que en con para por un una "
    "tenemos nuestro precio disponible está".split()
)


def detect_language(text: str) -> str | None:
    """Best guess: "uk", "ru", "en", "es", "zh", or None if there are no words.

    Known limits:
    - Built for this shop's languages, not a general detector.
    - Very short answers ("Ok", "Rolex Datejust") give None.
    - Ukrainian vs Russian: letters only one of them uses (і ї є ґ / ы э ъ ё) plus a few
      frequent words only one of them uses. A tie (no such letters or words) gives "uk".
    """
    lower = text.lower()
    words = WORD.findall(lower)

    scores = {
        "cyrillic": sum(1 for w in words if CYRILLIC.search(w)),
        "en": sum(1 for w in words if w in ENGLISH_WORDS),
        "es": sum(1 for w in words if w in SPANISH_WORDS),
        "zh": len(CJK.findall(text)),
    }

    best = max(scores, key=scores.get)
    if scores[best] == 0:
        return None
    if best != "cyrillic":
        return best

    ukrainian = sum(1 for ch in lower if ch in UKRAINIAN_LETTERS)
    ukrainian += sum(1 for w in words if w in UKRAINIAN_WORDS)
    russian = sum(1 for ch in lower if ch in RUSSIAN_LETTERS)
    russian += sum(1 for w in words if w in RUSSIAN_WORDS)
    return "ru" if russian > ukrainian else "uk"
