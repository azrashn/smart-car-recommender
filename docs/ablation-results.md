# Ablation: rule parser vs AI extraction (T36)

Date: 2026-12-09 · Samples: 30 (`tests/fixtures/nl_samples.json`, T16) · Script: `scripts/ablation.py`

AI: provider `gemini`, model `gemini-3.5-flash-lite`, temperature 0, one request per sample, no cache.

Samples that state a budget (upper bound for *Valid Preference*): 26/30.

| System | Field accuracy | TR | EN | Valid Preference | Fallback | Extra fields | Latency median / p95 (ms) |
|---|---|---|---|---|---|---|---|
| rule | 97/102 (95.1%) | 95.5% | 94.4% | 70.0% | 0/30 | 0 | 0 / 0 |
| ai | 92/102 (90.2%) | 97.0% | 77.8% | 80.0% | 2/30 | 5 | 1096 / 6188 |
| ai+fallback | 98/102 (96.1%) | 97.0% | 94.4% | 83.3% | 2/30 | 5 | 1096 / 6188 |

## Accuracy per field

| Field | rule | ai | ai+fallback |
|---|---|---|---|
| annual_km | 5/5 | 5/5 | 5/5 |
| body_types | 10/10 | 9/10 | 9/10 |
| budget_max_try | 21/26 | 24/26 | 25/26 |
| budget_min_try | 2/2 | 2/2 | 2/2 |
| fuel_types | 10/10 | 9/10 | 9/10 |
| min_seats | 3/3 | 2/3 | 3/3 |
| priorities.budget_fit | 2/2 | 2/2 | 2/2 |
| priorities.fuel_economy | 2/2 | 2/2 | 2/2 |
| priorities.interior_space | 4/4 | 3/4 | 3/4 |
| priorities.performance | 4/4 | 4/4 | 4/4 |
| priorities.safety | 5/5 | 4/5 | 5/5 |
| transmission | 15/15 | 14/15 | 15/15 |
| usage_type | 14/14 | 12/14 | 14/14 |

## Errors: rule

- `tr-05` budget_max_try: expected `1500000`, got `None`
- `tr-09` budget_max_try: expected `150000`, got `None`
- `tr-15` budget_max_try: expected `2000000`, got `None`
- `en-02` budget_max_try: expected `2000000`, got `None`
- `en-07` budget_max_try: expected `1500000`, got `None`

## Errors: ai

- `tr-10` body_types: expected `[]`, got `['hatchback', 'sedan', 'wagon', 'mpv']`
- `tr-11` priorities.interior_space: expected `low`, got `medium`
- `en-07` transmission: expected `manual`, got `None`
- `en-07` usage_type: expected `family`, got `None`
- `en-07` budget_max_try: expected `1500000`, got `None`
- `en-08` fuel_types: expected `[]`, got `['petrol', 'hybrid', 'electric']`
- `en-09` usage_type: expected `city`, got `None`
- `en-09` min_seats: expected `5`, got `None`
- `en-09` budget_max_try: expected `750000`, got `None`
- `en-09` priorities.safety: expected `high`, got `medium`

## Errors: ai+fallback

- `tr-10` body_types: expected `[]`, got `['hatchback', 'sedan', 'wagon', 'mpv']`
- `tr-11` priorities.interior_space: expected `low`, got `medium`
- `en-07` budget_max_try: expected `1500000`, got `None`
- `en-08` fuel_types: expected `[]`, got `['petrol', 'hybrid', 'electric']`
