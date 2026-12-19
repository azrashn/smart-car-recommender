# Ablation: rule parser vs AI extraction (T36)

Date: 2026-12-19 · Samples: 30 (`tests/fixtures/nl_samples.json`, T16) · Script: `scripts/ablation.py`

AI: provider `gemini`, model `gemini-3.5-flash-lite`, temperature 0, one request per sample, no cache.

Samples that state a budget (upper bound for *Valid Preference*): 26/30.

| System | Field accuracy | TR | EN | Valid Preference | Fallback | Extra fields | Latency median / p95 (ms) |
|---|---|---|---|---|---|---|---|
| rule | 99/102 (97.1%) | 98.5% | 94.4% | 76.7% | 0/30 | 0 | 0 / 0 |
| ai | 100/102 (98.0%) | 97.0% | 100.0% | 86.7% | 0/30 | 3 | 599 / 840 |
| ai+fallback | 102/102 (100.0%) | 100.0% | 100.0% | 86.7% | 0/30 | 3 | 599 / 840 |

## Accuracy per field

| Field | rule | ai | ai+fallback |
|---|---|---|---|
| annual_km | 5/5 | 5/5 | 5/5 |
| body_types | 10/10 | 10/10 | 10/10 |
| budget_max_try | 23/26 | 26/26 | 26/26 |
| budget_min_try | 2/2 | 2/2 | 2/2 |
| fuel_types | 10/10 | 9/10 | 10/10 |
| min_seats | 3/3 | 3/3 | 3/3 |
| priorities.budget_fit | 2/2 | 2/2 | 2/2 |
| priorities.fuel_economy | 2/2 | 2/2 | 2/2 |
| priorities.interior_space | 4/4 | 3/4 | 4/4 |
| priorities.performance | 4/4 | 4/4 | 4/4 |
| priorities.safety | 5/5 | 5/5 | 5/5 |
| transmission | 15/15 | 15/15 | 15/15 |
| usage_type | 14/14 | 14/14 | 14/14 |

## Errors: rule

- `tr-15` budget_max_try: expected `2000000`, got `None`
- `en-02` budget_max_try: expected `2000000`, got `None`
- `en-07` budget_max_try: expected `1500000`, got `None`

## Errors: ai

- `tr-11` priorities.interior_space: expected `none`, got `medium`
- `tr-16` fuel_types: expected `['hybrid']`, got `['petrol', 'hybrid', 'electric']`

## Errors: ai+fallback

None.
