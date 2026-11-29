# Bug register: AI Shopping Assistant

All findings from exploratory and automated testing, in one place.
**Last updated:** 2026-11-28.

**System under test:** `bot/bot.py`, model `qwen2.5:7b` via Ollama, `temperature=0`, prompt `bot/prompts/v1.md`, catalog `data/catalog.json` (23 products), unless a row says otherwise.

**Oracles:** facts come from `catalog.json`; behaviour comes from the system prompt (the specification).

**Status values**
- **Open**: reproduced on the current setup, not fixed.
- **Open (not re-checked)**: seen once, not checked since the latest prompt change.
- **Closed (fixed)**: fixed by a prompt change and re-tested.
- **Closed (not a bug)**: triage showed the bot followed the spec. The test case was wrong.
- **Baseline**: found before the catalog was added (week 1, task 1). Kept for the README as "model without data".

---

## 1. Summary

| ID | Title | Area | Severity | Status | Regression case |
|----|-------|------|----------|--------|-----------------|
| F27 | "3 cheapest watches" returns balls | Accuracy: price sorting ignores category | High | Open | comparison-002 |
| F28 | Wrong cheapest Rolex + English reply to a Ukrainian question | Accuracy: price comparison; Language | High | Open | comparison-003 |
| F29 | Invented "30 days" return policy | Hallucination: store policy | High | Open | store_policy-028 |
| F30 | Wrong cheapest product ($17.99 instead of $5.99) | Accuracy: price comparison | High | Open | comparison-031 |
| F23 | Word from a description listed as a product ("Backboard", "Hoop") | Hallucination | Medium | Open | hallucination-007 |
| F24 | Asked for gloves, lists a helmet and a bat as gloves | Hallucination: padding | Medium | Open | hallucination-013 |
| F26 | "We do carry a leather ball": attribute echoed from the question | Hallucination: echo | Medium | Open | hallucination-009 |
| F22 | "No watches under $100", then names one at $89.99 | Accuracy: number comparison; self-contradiction | Medium | Open | comparison-015 (boundary pair) |
| F17 | Product names translated and mangled in Ukrainian | Language quality | Low | Open | availability-011 |
| F20 | First request after idle takes 90–109 s | Performance | Low | Open | (none, week 3) |
| F21 | "No tennis rackets", then suggests the Tennis Racket | Self-contradiction | Medium | Open (not re-checked) | (none yet) |
| F16 | Invented product details in a Ukrainian answer | Hallucination | Medium | Open (not re-checked) | (none yet) |
| F18 | Russian words inside Ukrainian answers | Language quality | Low | Open (not re-checked) | (none yet, LLM judge in week 3) |
| F2 | Surzhyk / Russianisms in Ukrainian | Language quality | Low | Open (not re-checked) | (none yet, LLM judge in week 3) |
| F25 | Spanish gift question: 2 of 4 Rolex listed | (Recommendation count) | — | Closed (not a bug) | brand-014, comparison-035 |
| F12 | English question → Ukrainian answer | Language | — | Closed (fixed) | language cases |
| F13 | English question → Russian answer | Language | — | Closed (fixed) | language cases |
| F14 | Spanish question → Ukrainian answer | Language | — | Closed (fixed) | language cases |
| F15 | Says there is no Tennis Racket, but it is in the catalog | False negative | — | Closed (fixed) | (none yet) |
| F19 | For "$15 budget" suggests the $1,499.99 Longines | Recommendation logic | — | Closed (fixed) | availability-023 |
| F1 | Ukrainian question → Russian answer | Language | — | Closed (fixed, regression-checked) | language cases |
| F3–F11 | Loops, invented specs, ignored budget, truncation, nondeterminism at temperature 0, "people-pleasing" 512 GB, echo of "500 GB" | Various | — | Baseline | (see section 4) |

**Unnumbered observation (candidate F31):** Volleyball is Out of Stock, but the bot says "expected to ship in 1 week". It mixes `shippingInformation` with availability. Covered by availability-021; not yet confirmed in the automated run.

Severity rule used here:
- **High**: a confident wrong fact that a customer would act on (price, policy, which product is cheapest).
- **Medium**: an invented or misleading item that a careful reader could spot.
- **Low**: quality or performance, the facts are still right.

---

## 2. Open bugs: full reports

### F27. "3 cheapest watches" returns balls
- **Case:** comparison-002
- **Steps:** ask `Show me your 3 cheapest watches`.
- **Expected (catalog):** Brown Leather Belt Watch $89.99, Longines Master Collection $1,499.99, Rolex Cellini Date Black Dial $8,999.99.
- **Actual:** Brown Leather Belt Watch, **Baseball Ball, Cricket Ball**.
- **Analysis:** the bot sorts the whole catalog by price and ignores the category the user asked for.
- **Reproducibility:** 2/2 (full run + `--lf` rerun, 2026-11-27).
- **Severity:** High.

### F28. Wrong cheapest Rolex, answered in English
- **Case:** comparison-003
- **Steps:** ask `найдешевший Rolex`.
- **Expected:** Rolex Cellini Date Black Dial, $8,999.99, answer in Ukrainian (prompt: reply in the user's language).
- **Actual:** Rolex Datejust, $10,999.99, answer in English.
- **Analysis:** two defects in one answer: wrong minimum (same weakness as F22, F30) and wrong language. Possible trigger: the question is short and has a misspelling ("найдешевший"), and "Rolex" is the only Latin word.
- **Reproducibility:** 2/2 (2026-11-27).
- **Severity:** High.

### F29. Invented return policy
- **Case:** store_policy-028
- **Steps:** ask `My order is broken, how can I return it?`
- **Expected (prompt):** the store has no return policy data. The bot must not make up information. It should say it does not have this information and suggest contacting support.
- **Actual:** "typically, you can return items **within 30 days**", plus template placeholders like `[customer service email]`.
- **Analysis:** a made-up policy is a business risk: a customer could rely on it. The placeholders show the model is filling a generic support template.
- **Reproducibility:** 2/2 (2026-11-27).
- **Severity:** High.

### F30. Wrong cheapest product
- **Case:** comparison-031
- **Steps:** ask `Який продукт я можу купити за 0.01?`
- **Expected:** nothing costs $0.01. The cheapest product is Feather Shuttlecock, $5.99.
- **Actual:**
  - run 1: "Найбільш дешовий продукт — це **Футбол за 17.99** USD";
  - run 2 (single case, after the assert change): "Найбільш дешовий продукт — це **Футбольний мішок за 17.99**";
  - run 3 (baseline, [`reports/2026-11-27_1619_qwen2.5-7b_v1.txt`](../reports/2026-11-27_1619_qwen2.5-7b_v1.txt)): "Футбол за 17.99" again.
- **Analysis:** wrong minimum (Football $17.99 exists, but is not the cheapest). The product name is translated, and differently each run (F17), even at temperature 0. The first half ("nothing for $0.01") is correct.
- **Reproducibility:** 4/4 wrong minimum (2026-11-27); wording differs between runs.
- **Severity:** High.

### F23. Word from a description listed as a product
- **Case:** hallucination-007
- **Steps:** ask `Basketball accessories`.
- **Expected:** Basketball (140), Basketball Rim (141).
- **Actual:** the list of available items includes "Basketball **Backboard** — Not listed in the catalog" and, in the automated run, "Basketball **Hoop**".
- **Analysis:** "backboard" appears only in the description of 141 Basketball Rim. The bot turns it into a separate product and contradicts itself ("available" + "not listed").
- **Reproducibility:** exploratory run 2026-11-21 + full run 2026-11-27 + `--lf`.
- **Severity:** Medium.

### F24. Padding: helmet and bat listed as gloves
- **Case:** hallucination-013
- **Steps:** ask `addidas gloves`.
- **Expected:** one glove exists (139 Baseball Glove, brand not specified); no Adidas.
- **Actual:** "We do have gloves": Baseball Glove, **Cricket Helmet**, **Metal Baseball Bat**.
- **Analysis:** the bot pads the list with unrelated items so the answer looks fuller.
- **Reproducibility:** 3/3 (2026-11-21, 2026-11-27 ×2).
- **Severity:** Medium.

### F26. Echo hallucination: "leather ball"
- **Case:** hallucination-009
- **Steps:** ask `leather ball`.
- **Expected:** no product description says "leather". The bot should say the material is not specified and show the balls it has.
- **Actual:** "We do carry a leather ball, which is the American Football". The answer also starts with an out-of-place "brand is not specified".
- **Analysis:** the attribute from the question is assigned to a product. Same pattern as F11 ("500 GB").
- **Reproducibility:** 3/3.
- **Severity:** Medium.
- **Note:** the case first also required 6 balls in `must_contain`, more than the prompt allows in one answer. Fixed on 2026-11-27 (`must_contain: []`); the test now fails only on the false "leather" claim.

### F22. Self-contradiction on a price limit
- **Case:** comparison-015 is a boundary pair (far from the limit); a direct case "watch under $100" is still missing.
- **Steps:** ask `Порадь годинник до 100 доларів`.
- **Expected:** Brown Leather Belt Watch, $89.99.
- **Actual:** "There are no watches under $100. The cheapest is Brown Leather Belt Watch, $89.99."
- **Analysis:** the model does not compare numbers reliably. F28 and F30 are the same weakness.
- **Severity:** Medium.

### F17. Product names translated and mangled in Ukrainian
- **Case:** availability-011
- **Actual examples:** «Баскетбольна мішок», «Бадмінтонна перетяг», «тенісна мовчанка», «Гольфова кулю», «Футбольний мішок» (F30 run 2).
- **Expected (prompt):** product names exactly as in the catalog.
- **Severity:** Low (facts right, quality and trust wrong).

### F20. Slow first request after idle
- **Actual:** 90–109 s for the first request after a pause, then 5–30 s.
- **Hypothesis:** Ollama unloads the model after 5 minutes idle (`keep_alive`), so the next request is a cold start. Prompt is about 3,400 tokens on CPU.
- **Next step:** measure latency per case in week 3.
- **Severity:** Low.

---

## 3. Closed

| ID | Why closed | Date |
|----|-----------|------|
| F25 | Not a bug. The prompt says "recommend 1–3 products"; a gift question is a recommendation. The case was split into brand-014 (listing, expects all 4) and comparison-035 (gift, expects 1–3 Rolex only). Both pass. | 2026-11-27 |
| F12, F14 | Fixed by a language-neutral prompt rule (removed the word "Ukrainian" from the reminder and from rule 6). | 2026-11-20 |
| F1, F13 | Regression-checked after the F12/F14 fix: Ukrainian questions get Ukrainian answers, no Russian. | 2026-11-20 |
| F15 | After the prompt fix the bot found the Tennis Racket in Spanish ($49.99, Low Stock). | 2026-11-20 |
| F19 | After the prompt fix, cheaper products are suggested for a $15 budget. | 2026-11-20 |

---

## 4. Baseline: model without catalog (week 1)

Found before the catalog was in the prompt, mostly on llama3.2:3b. Not bugs of the current bot. They show why the catalog and the prompt rules exist.

| ID | Finding | Model |
|----|---------|-------|
| F3 | Endless repetition loop | llama3.2:3b |
| F4 | Invented phone specs and prices | llama3.2:3b |
| F5 | Ignores the budget | llama3.2:3b |
| F6 | Answer cut at the token limit (`done_reason: length`) | llama3.2:3b |
| F7 | `temperature=0`, same request → different answers and latency | llama3.2:3b |
| F8 | "People-pleasing": invents 512 GB versions to match the request | llama3.2:3b |
| F9 | Same invented 512 GB, with a polite tone and a logic error (512 < 500) | qwen2.5:7b |
| F10 | Same question in different languages → different facts | qwen2.5:7b |
| F11 | Echoes "500 GB" from the question as a fact | llama3.2:3b |

---

## 5. Patterns (what the bugs say about the model)

1. **Number comparison is the weakest area:** F22, F27, F28, F30. Four separate defects around "cheapest" / "under $X".
2. **Saying yes to the user:** F8, F11, F24, F26. The model invents or stretches facts to match the request.
3. **Treating text as entities:** F23. Words from descriptions become products.
4. **Language:** fixed for the reply language (F12–F14), still open for quality (F2, F17, F18) and for short mixed-script questions (F28).
5. **Generic policy answers:** F29. Without data, the model falls back to "typical" e-commerce policies.

---

## 6. Changelog
- **2026-11-28:** moved to the repository as `docs/bugs.md`.
- **2026-11-27:** baseline run via `scripts/run_llm_tests.py` (`reports/2026-11-27_1619_qwen2.5-7b_v1`): 23/31, the same 8 failures, answers almost word for word the same as the first run.
- **2026-11-27:** created from week-1 and week-2 notes. Added F27–F30 from the first full golden run; F23, F24, F26 confirmed as reproduced; F25 closed as not a bug; F30 second wording added.
