# Changelog: system prompt v1 → v2

Date: 2026-12-08 - added v2-broken

v2-broken is v2 copy with broken catalog.
v2-broken: demo only, never ship. Simulates a "harmless" marketing change to prove the suite catches regressions.

Attempt 1 (run 1702): a "round prices" rule was ignored by the model (0 of 57 prices rounded); 8 cases changed status from noise alone.
Attempt 2 (1730): {{CATALOG}} -> {{CATALOGUE}}, bot has no catalog: 33/46 -> 21/46, 13 regressed.

Date: 2026-12-07. Baseline: `reports/stability/2026-12-04_1148_qwen2.5-7b_v1.jsonl` (32/46).
v1 is kept unchanged as the baseline. Switch with `PROMPT_VERSION=v2`.

## 1. Response language (F37; cases 022, 045, 046)

**Problem.** The bot should support only English, Ukrainian and Spanish, and answer in English for any other language. v1 said "reply in the language the customer writes in" (rule 6, repeated in Reminder), so the bot answered in whatever language the customer used.

**Changes:**
- Rule 6: the supported languages (EN/UK/ES) are now listed at the start of the rule.
- Rule 6: the bot replies in the customer's language only if it is supported. For any other language it replies in English.
- Rule 6: the bot follows a language switch only between supported languages.
- Rule 6, mixed-language messages: the bot replies in the supported language used most in the message. If the message contains no supported language, it replies in English.
- Reminder: added Ukrainian → Ukrainian to the examples, plus "Any other language → English".

**Expected / how we check:** 022, 045 and 046 turn green; checked by code (`wrong_language`). No other case changes its reply language.

## 2. Replacements for unavailable products (cases 006, 012)

**Problem.** The bot should not suggest irrelevant products as replacements. v1 had a general "you may suggest alternatives" with no restriction on product type, so the bot suggested items from other categories (watches instead of smartphones or shoes).

**Changes:**
- Rule 1, product not in the catalog: the bot may suggest only alternatives of the same type (a watch for a watch, a ball for a ball). If there is none, it says the store does not carry the product and suggests nothing.
- Rule 2, product out of stock: same restriction. The bot may suggest only an in-stock product of the same type. If there is none, it says the item is unavailable and suggests nothing from other categories.

**Expected / how we check:** 006 and 012 no longer offer watches. Code cannot see this (both cases already pass), so we check the answers by hand. 021 and 038 (a ball for a ball) may still suggest alternatives, because that is allowed.

## 3. Invented store policies (F29, F38, F39; cases 026, 028, 029, 030)

**Problem.** The bot invented store policies, such as "you can return items within 30 days", "once an order is placed, it cannot be canceled" and "payments are typically made at the time of purchase". v1 had no rule about returns, cancellations or payment; rule 5 covered shipping only.

**Changes:**
- Rule 1: new bullet stating that the catalog has no information on returns, exchanges, cancellations, payment, shipping costs or warranty. For these questions the bot says the information is not available and recommends contacting customer support.
- Rule 1: describing "typical" or "usual" policies is now explicitly forbidden, and so is inventing support contact details.
- Rule 7 (Scope): questions about returns, payment, etc. are in scope, so the bot does not decline them as off-topic and answers them under rule 1 instead.

**Expected / how we check:** 028 turns green; checked by code (`must_not_contain: "30 days"`). 026, 029 and 030 are checked by hand: no "typically ...", "cannot be canceled" or "not something our store can do".

## 4. "Never" section (F29, F38, F39)

- Added "Never describe return, cancellation, payment or warranty policies: the catalog has none." This restates the rule 1 ban as a short hard rule next to the prompt's other prohibitions, because F29 survived the general "Never make up information" in v1.

**Expected / how we check:** the same cases as change 3.

v2-broken: demo only, never ship. Simulates a "harmless" marketing change to prove the suite catches regressions.
