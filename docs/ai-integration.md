# AutoMatch — AI Integration (M4)

> **Task:** T37 · **Status:** v1.0.2 — 2026-12-19 · **Author:** @orhancardak
> Describes the M4 AI layer (`app/ai/`) and the ablation experiment (`scripts/ablation.py`).
> Related: [architecture](architecture.md), [api-contract](api-contract.md),
> [algorithm](algorithm.md), [ablation results](ablation-results.md).

## 1. What the AI layer does — and what it never does

AI is **optional**. The default is `AI_PROVIDER=none`, and every feature has a
deterministic rule or template fallback, so the whole application works without an
API key (NFR-02).

The AI layer is used for exactly three things:

| Use | Task | Fallback when AI is off or fails |
| --- | --- | --- |
| Free text → `PreferenceDraft` | T31, T32 | M2 rule parser `parse_preferences_text` (T13) |
| Recommendation explanation | T33 | TR/EN template from the item's own values |
| Conflict explanation | T34 | TR/EN template from the `ConflictReport` |

The AI layer **never** selects, ranks, filters or scores vehicles, never computes costs,
never changes hard constraints and never writes vehicle specifications or prices.
Filtering and scoring stay in M3's deterministic Python code (NFR-01).

## 2. Files

| File | Purpose |
| --- | --- |
| `app/ai/config.py` | `AISettings`, read from environment variables / `.env` |
| `app/ai/provider.py` | `LLMProvider` interface, error types, `create_provider`, `get_provider` |
| `app/ai/none.py` | `NoneProvider` (default): never calls a model |
| `app/ai/gemini.py` | `GeminiProvider` (`google-genai` SDK, imported only when used) |
| `app/ai/explanation.py` | Recommendation explanations, shared `generate_or_fallback` |
| `app/ai/conflict.py` | Conflict explanations |
| `app/ai/safeguards.py` | Number guard, input sanitising, prompt limits |
| `app/ai/cache.py` | In-memory response cache |
| `app/ai/extraction.py` | Free text → `PreferenceDraft`, `POST /api/preferences/text` logic |
| `app/ai/prompts/` | Prompt texts and their versions, kept apart from the logic |
| `scripts/ablation.py` | Rule parser vs AI experiment (T36) |

No other module imports the Gemini SDK.

## 3. Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `AI_PROVIDER` | `none` | `none` or `gemini`; any other value is treated as `none` |
| `GEMINI_API_KEY` | empty | Free key from [Google AI Studio](https://aistudio.google.com/); only needed for `gemini` |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Model name. `gemini-2.5-flash` returns 404 for new keys |
| `AI_TIMEOUT_SECONDS` | `10` | Request timeout; invalid or non-positive values use 10 |

`google-genai` is in `requirements.txt`. To enable AI locally, copy `.env.example` to
`.env` and set:

```bash
AI_PROVIDER=gemini
GEMINI_API_KEY=<your key>
```

`.env` is in `.gitignore`; never commit it and never paste the key into code, issues
or chat. `GET /health` shows the active provider (`"ai_provider": "gemini"`).

If `AI_PROVIDER=gemini` but the key or the SDK is missing, a warning is logged and
`NoneProvider` is used; the app does not crash. The API key is never written to
`repr()`, log messages or error messages.

## 4. Provider interface

`LLMProvider.generate(prompt, *, system_instruction=None, json_output=False) -> str`
returns raw model text. It raises `LLMUnavailableError` (AI off) or
`LLMProviderError` (network, timeout, quota, server error, empty reply). Callers catch
the common base `LLMError` and use their fallback. `GeminiProvider` sends
`temperature=0` and, for extraction, `response_mime_type="application/json"`.

## 5. Free text → preferences (T31, T32)

### 5.1 `POST /api/preferences/text`

The route is registered in `app/preferences/router.py` (agreed with M2); the logic is
`extract_text_preferences` in `app/ai/extraction.py`. The survey's free-text tab
(`survey.html`, PR #132) calls it.

- **Request:** `{"text": "...", "language": "tr" | "en"}`. `text` is 1–2000
  characters; unknown fields, an empty text or another language return `422`.
- **Language:** the request's `language` wins. Without it, M2's `detect_language`
  decides (falls back to `tr`).
- **Response:** `TextExtractionResult` — `preference` (`PreferenceDraft`),
  `missing_fields`, `method` (`"ai"` or `"rule"`) and `follow_up_questions`
  (up to 3, added by M2's `app/preferences/follow_up.py`, T14).
- **Fallback:** if AI is off, fails or its output is rejected, M2's rule parser is
  used and `method` is `"rule"`. The endpoint never returns `503` (api-contract R2).
- `missing_fields` uses `PreferenceDraft.missing_required_fields()`, the same rule as
  the rule parser, so both methods report the same way (today: `budget_max_try`).

### 5.2 Validation of AI output

1. The reply must be one JSON object (a code fence is tolerated).
2. It must pass `PreferenceDraft` validation. `extra="forbid"` rejects unknown keys;
   invalid enum values (e.g. `"gasoline"`) reject the whole reply.
3. Numbers must be written by the user: `budget_max_try`, `budget_min_try`,
   `annual_km` and `min_seats` are dropped (and reported missing) when the text does
   not contain them. `numbers_mentioned` understands:
   - digits with TR/EN separators: "1.500.000", "1,5 milyon", "2M", "800k", "20 bin km"
   - Turkish suffixes and capitals: "1,5 milyona", "800 binlik", "MİLYON"
   - spelled-out amounts: "bir buçuk milyon", "yüz elli bin", "one and a half
     million", "yedi kişilik", "seven seats"
   - colloquial amounts: "2 buçuk milyonum", "2 milyon 750 binim"
   - "2 mil" and a unit shared by a range: "1 and 1.5 million", "1-1,5 milyon"

   A lone "bir"/"one" ("bir araba") and short units inside words ("5 kişilik",
   "2 metre") are not read as amounts. Sums of the user's own amounts ("3 milyon 500
   bin", "3 milyon ama 500 bin daha") are added up by M2's parser and accepted. So is the
   sum of two amounts when the text says they are added ("1 milyona sattım, üstüne 2
   milyon koyacağım"). For `min_seats`, counted children plus one or two adults are
   accepted too ("eşim ve üç çocuğum" → 5).
4. `language` always comes from the request, never from the model. `budget_unlimited` is
   also ignored in the model's reply: it turns the budget filter off, so only M2's text
   rules set it.

A number the model quotes ("2000000") is checked like any other number. A value that is
not a whole number (`NaN`, `true`, "2 milyon") is dropped.

`extract_text_preferences` then cross-checks the AI draft with M2's parser: a budget the
model missed is filled in (unless the text holds two separate amounts, then it is asked),
and one single fuel or body type that the text does not name
is replaced by the named one ("benzinli olsun" → `["diesel"]` becomes `["petrol"]`), as
is a swapped city/highway use. Anything less clear stays with the model ("dizelden
bıktım"), because it understands indirect wording better than the rules.

After that the endpoint runs M2's `apply_text_rules` on both the AI and the rule
result, so plain statements ("dizel olmasın", "sadece hızlı olsun") always win.

Priorities have four levels: `none` (does not matter or not wanted), `low`, `medium`
(average is enough) and `high`. The prompt explains each one since `extraction-v4`.

A rejected value must be excluded, not ignored: `[]` means "any", so the prompt
(`extraction-v2`) asks the model to list the other values ("dizel istemiyorum" →
`["petrol", "hybrid", "electric"]`, "SUV olmasın" → all body types except `suv`).
Real Gemini check on 10 TR/EN sentences (2026-12-12): 8/10 before, 10/10 after.

The prompt (`app/ai/prompts/extraction.py`) reads the allowed enum values from
`app/schemas/preference.py`, so it follows the shared schema automatically.

## 6. Explanations (T33, T34)

`POST /api/recommendations` (M3, `app/engine/router.py`) calls both functions after
the engine has finished:

- `explain_recommendations(result, language)` fills `RecommendationItem.explanation`
  for every item and returns a copy; rank, score and all other fields are unchanged
  (covered by tests). All cars are explained by **one** model call that returns a JSON
  object of texts by rank (`recommendation-batch-v1`). Each text is checked against its
  own car's facts; only a missing or invalid text is replaced by the template.
- `explain_conflict_report(report, language)` fills `ConflictReport.explanation`.
  Which constraints conflict and how many vehicles a relaxation unlocks are taken only
  from the report (M3, T24).
- The model receives only values already computed by M3. For conflicts these values
  are localized and formatted the same way as in the template ("1.740.000 TL",
  "vites tipi"), so the model never sees raw keys such as `budget_max` or `"any"`
  (`conflict-v2`, PR #135). Templates use only the item's or report's own fields;
  missing sub-scores (`None`) are skipped (NFR-04).
- Criteria the user marked "not important" (weight 0 in `weights_used`) are not given as
  reasons: they are left out of the sub-scores, and the model is told to skip them
  (`recommendation-v3`). If every weight is 0 the engine weighs all criteria equally, so
  none is left out.

Example (real engine data, real Gemini, 2026-12-10):

> **Template:** Maksimum bütçe 1.500.000 TL yerine 1.740.000 TL olursa 1 araç daha
> uygun hale gelir. Vites tipi kısıtı (otomatik) kaldırılırsa 3 araç daha uygun hale gelir.
>
> **AI:** Maksimum bütçe ve vites tipi kriterleriniz birbiriyle çelişmektedir. Maksimum
> bütçe değerini 1.740.000 TL olarak değiştirmek 1 araç bulmanızı sağlayacaktır. Vites
> tipi kısıtlamasını kaldırmak ise 3 araç daha bulmanızı sağlayacaktır.

## 7. Safeguards (T35)

| Safeguard | Rule |
| --- | --- |
| Number guard | AI text that mentions a number not present in the facts sent to the model is rejected; the template is used |
| Length limits | Explanation ≤ 600 characters, conflict explanation ≤ 800, prompt ≤ 8000, user text ≤ 2000 |
| Prompt injection | User text is wrapped in `<user_text>` tags the model is told not to obey; the tags are stripped from the text itself |
| Cache | In memory, thread-safe LRU, 256 entries, 24 h TTL. Key = operation + prompt version + language + provider/model + system instruction + prompt. Only validated AI answers are cached. Identical requests that arrive at the same time share one call |
| Timeout | `AI_TIMEOUT_SECONDS` (default 10) via the SDK's HTTP options |
| Retry | A Gemini server error (500, 502, 503, 504) is retried once after 0.5 s, only if it came within 3 s. Timeouts and the rate limit (429) are not retried |
| Quota pause | After a 429 no request is sent for 30 s; the rule parser and templates answer meanwhile |
| Logging | Only error types and counts are logged, never the API key or the user's text |

**Limitation:** the number guard only catches invented numbers. A made-up feature
without a number (e.g. "panoramic roof") is only discouraged by the prompt.

## 8. Tests

All tests run without an API key; AI paths use fake providers. `tests/conftest.py`
keeps the suite offline even when a developer's `.env` holds a real key.

```bash
python -m pytest tests/test_ai.py tests/test_ai_extraction.py tests/test_ai_text_api.py \
  tests/test_ai_engine_integration.py tests/test_ablation.py -v
python -m pytest --cov=app/ai --cov-report=term-missing
```

The real Gemini path (`app/ai/gemini.py`) is checked by hand: the ablation run below
and the manual AI checklist [manual-tests/ai.md](manual-tests/ai.md) (E11–E12), whose
results are recorded per person in [test-report.md](test-report.md).

## 9. Ablation experiment (T36)

`scripts/ablation.py` runs three systems on M2's 30 hand-written sentences
(`tests/fixtures/nl_samples.json`, 20 TR + 10 EN, T16). Only the fields a sentence
states are scored (102 fields).

```bash
python scripts/ablation.py --no-ai                      # rule parser only, no key needed
python scripts/ablation.py --delay 4 --output docs/ablation-results.md   # with AI
```

Results of a real run (2026-12-19, `extraction-v4`, `gemini-3.5-flash-lite`,
temperature 0, no cache). Full tables and every error:
[ablation-results.md](ablation-results.md).

| System | Field accuracy | TR | EN | Valid `Preference` | Fallback | Median latency |
| --- | --- | --- | --- | --- | --- | --- |
| Rule parser | 99/102 (97.1%) | 98.5% | 94.4% | 76.7% | – | ~0 ms |
| AI only | 100/102 (98.0%) | 97.0% | 100.0% | 86.7% | 0/30 | 0.6 s |
| **AI + rule fallback + text rules** (what `/text` returns) | **102/102 (100%)** | 100.0% | 100.0% | **86.7%** | 0/30 | 0.6 s |

*Valid `Preference`* = the draft has every required field, so M3 can run without a
follow-up question. The upper bound is 26/30 (86.7%), because 4 sentences state no budget.

What the numbers show:

- **The combination is the best system.** AI reads amounts the rules miss ("2 milyonum
  var", "like 2 mil"), and M2's `apply_text_rules` corrects the two answers the AI got
  wrong (`tr-11`, `tr-16`).
- **The first run (2026-12-09, `extraction-v1`) is not directly comparable.** It gave
  97, 92 and 98 of 102. Since then the parser and the prompt changed, and the expected
  values of 6 samples were updated with the "not important" level and the rejected-type
  rule ("SUV olmasın" lists the other types).
- **The fallback is still needed.** The first run lost 2 of 30 requests to Gemini server
  errors; this run lost none. A server error is now retried once (§7).
- **Cost:** AI adds about 0.6 s per request (p95 0.8 s in this run, 6 s in the first one);
  the rule parser is instant.

**Limits of the experiment:** 30 sentences is a small set written by the team, one
run per sentence; another run can differ by a few fields because of server errors.

## 10. Known limitations

- The free Gemini tier has rate limits; under heavy use more requests fall back to
  the rule parser.
- The cache is per process and is lost on restart.
- In Turkish text the model may write a decimal score with a dot ("56.7" instead of
  "56,7"); the number itself is checked and correct (manual test B1, 2026-12-12).
