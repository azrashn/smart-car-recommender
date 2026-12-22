# M3 Recommendation Engine — Hard Constraint Filters

> **Module:** M3 — Recommendation Engine (`app/engine/`)  
> **Author:** @karya-karya  
> **Related tasks:** T21 (hard filters), T22 (weighted scoring), T23 (strengths/weaknesses), T24 (conflict detection), T25 (API), T27 (thresholds & worked example)

---

## 1. Overview

The filter layer is the first stage of the recommendation pipeline. It eliminates vehicles that **absolutely cannot** satisfy the user's requirements, before any scoring takes place.

All filter functions are **pure**: they receive input data and return a filtered list. They do not read from or write to a database, make network calls, or rely on global state.

---

## 2. Filter Functions

Filters are implemented in `app/engine/filters.py`.

### 2.1 Budget Filter — `filter_by_budget`

```
Keeps: vehicle.price_try <= budget_max
```

| Parameter | Type | Description |
|---|---|---|
| `vehicles` | list | Candidate vehicle list |
| `budget_max` | int | Maximum purchase price in TRY |

If `budget_max` is `None` or ≤ 0, the filter is skipped (all vehicles pass).

**Minimum budget — `filter_by_budget_min`.** The optional lower end of the range
(`budget_min_try` in the preference) is a hard filter too:

```
Keeps: vehicle.price_try >= budget_min
```

If `budget_min` is `None` or ≤ 0 the filter is skipped. A car priced exactly at the minimum
stays. `evaluate_hard_filters` counts the cars it removes under `budget_min`. When the minimum
alone leaves no car, the conflict report names `budget_min` and suggests the highest price
that still unlocks cars.

### 2.2 Transmission Filter — `filter_by_transmission`

```
Keeps: vehicle.transmission == transmission
```

| Parameter | Type | Accepted values |
|---|---|---|
| `transmission` | str | `"manual"`, `"automatic"` |

If `transmission` is `None`, empty, or `"any"`, the filter is skipped.

### 2.3 Fuel Type Filter — `filter_by_fuel_type`

```
Keeps: vehicle.fuel_type ∈ fuel_types
```

| Parameter | Type | Accepted values |
|---|---|---|
| `fuel_types` | str or list | `"petrol"`, `"diesel"`, `"hybrid"`, `"electric"` |

Accepts both a single string (`"electric"`) and a list (`["petrol", "hybrid"]`).

### 2.4 Seat Filter — `filter_by_seats`

```
Keeps: vehicle.seats >= seats_min
```

| Parameter | Type | Description |
|---|---|---|
| `seats_min` | int | Minimum required seat count |

If `seats_min` is `None` or ≤ 0, the filter is skipped.

### 2.5 Body Type Filter — `filter_by_body_type`

```
Keeps: vehicle.body_type ∈ body_types
```

| Parameter | Type | Accepted values |
|---|---|---|
| `body_types` | str or list | `"hatchback"`, `"sedan"`, `"suv"`, `"wagon"`, `"mpv"` |

---

## 3. Combined Filter — `apply_hard_filters`

Applies all active filters **sequentially** in this order:

```
Input: all vehicles
  → budget filter
  → transmission filter
  → fuel type filter
  → seats filter
  → body type filter
Output: vehicles satisfying all constraints
```

**Usage example:**

```python
from app.engine.filters import apply_hard_filters

criteria = {
    "budget_max": 2_000_000,
    "transmission": "automatic",
    "fuel_types": ["petrol", "hybrid"],
    "seats_min": 5,
    "body_types": "suv",
}

results = apply_hard_filters(vehicles, criteria)
```

---

## 4. Diagnostic Evaluation — `evaluate_hard_filters`

Returns both the final matched list and a per-filter elimination count:

```python
matched, eliminated = evaluate_hard_filters(vehicles, criteria)
# Example output:
# eliminated = {"budget_max": 8, "transmission": 4, "fuel_types": 2}
```

This is used by **T24 Conflict Detection** to determine which constraint is most restrictive and suggest targeted relaxations to the user.

---

## 5. Conflict Detection Logic (T24)

If `len(matched) == 0`, the engine:
1. Identify which constraints individually produce `0` results.
2. For each blocking constraint, calculate how many vehicles are unlocked by relaxing it by a minimum step.
3. Return a `ConflictReport` with ranked `RelaxationSuggestion` objects (defined in `app/schemas/recommendation.py`).


---

## 6. Weighted Scoring Engine (T22)

Once candidate vehicles pass all hard filters, they are ranked using a multi-criteria weighted scoring formula:

$$\text{score} = 100 \times \frac{\sum_i w_i \cdot s_i}{\sum_i w_i}$$

Where:
- $s_i \in [0.0, 1.0]$: Normalized score for criterion $i$.
- $w_i \in \{1, 2, 3\}$: User priority weight (`low=1`, `medium=2`, `high=3`).

### 6.1 Evaluation Criteria

| Criterion | Source Field | Direction | Normalization |
|---|---|---|---|
| **Fuel Economy** | `consumption_l_100km` / `consumption_kwh_100km` | Lower is better | $\frac{\max - x}{\max - \min}$ (Electric converted via $1\text{ L} \approx 8.9\text{ kWh}$) |
| **Budget Fit** | `price_try` | Lower is better | $\frac{\max - x}{\max - \min}$ (More affordable gives higher score) |
| **Interior Space** | `trunk_l` + `seats * 50` | Higher is better | $\frac{x - \min}{\max - \min}$ |
| **Performance** | `power_hp` | Higher is better | $\frac{x - \min}{\max - \min}$ |
| **Safety** | `euro_ncap_stars` | Higher is better | $\frac{\text{stars}}{5.0}$ |

### 6.2 Missing Data Handling (NFR-04)

If a criterion's data is missing (e.g., Euro NCAP stars or trunk capacity is `None`):
1. Its sub-score in `ScoreBreakdown` stays **`None`** (never guessed or shown as `0.0` / `50.0` in the UI).
2. In the **weighted total score**, missing criteria receive a neutral score of **`50.0`** so vehicles with missing specs cannot gain an unfair advantage over fully documented cars.
3. Each item exposes `scored_criteria_count` and `total_criteria_count` (e.g. `3 / 5`) for transparency.
4. Unknown values are **excluded from bound computation** (`compute_catalogue_bounds`). For example, a vehicle with an empty `trunk_l` is not counted as `0 L` when computing the `interior_space` min/max.

### 6.3 Normalization Bounds Come From the Full Catalogue

Min-max bounds are computed from the **entire catalogue**, not from the filtered candidate list. Otherwise a vehicle's score would change depending on the user's filters (e.g. if only one vehicle survives, every sub-score becomes 100).

```python
from app.engine.scoring import compute_catalogue_bounds, score_and_rank_vehicles

bounds = compute_catalogue_bounds(all_vehicles)          # once, full catalogue
ranked = score_and_rank_vehicles(filtered, weights, custom_bounds=bounds)
# or: score_and_rank_vehicles(filtered, weights, catalogue=all_vehicles)
```

If neither `custom_bounds` nor `catalogue` is given, `vehicles` itself is treated as the full catalogue.

For `power` (`power_hp`), the upper bound in `compute_catalogue_bounds` is capped at Tukey's extreme-outlier fence ($Q_3 + 3 \times \text{IQR}$ when $n \ge 4$ and $\text{IQR} > 0$). This keeps an extreme outlier (e.g. a 530 HP flagship) at `100.0` without compressing mainstream high-power cars (e.g. 218 HP) below the weakness threshold.

For `budget_fit` (`price_try`), `generate_recommendations` scales the upper price bound using `min(p_max, 2 * budget_max_try - p_min)` (when `budget_max_try` is set), so a vehicle right at the user's budget limit receives a neutral `50.0` instead of `0.0` while budget priority remains meaningful.

### 6.4 Weights Validation

Weights must be integers in `{0, 1, 2, 3}`. Weight `0` ("Önemsiz / Ignore") excludes that criterion from the total score; if all criteria are `0`, they fall back to equal weighting (`1`). Any other value (negative, `> 3`, floats, booleans, strings) raises `ValueError`. Unspecified criteria default to `2` (medium).

### 6.5 Electric Consumption Conversion (Design Decision — pending team approval)

> [!IMPORTANT]
> This is a design decision and needs explicit team approval before merge.

To compare electric and combustion vehicles on a single **Fuel Economy** axis, electric consumption is converted into a petrol-litre equivalent by **energy content**:

$$\text{L}_{eq}/100\text{km} = \frac{\text{kWh}/100\text{km}}{8.9}$$

**Rationale:** 1 L of petrol contains ≈ 8.9 kWh of chemical energy (≈ 32 MJ/L lower heating value). The conversion therefore compares how much *energy* each vehicle consumes per 100 km, using only data present in the catalogue (`consumption_kwh_100km`, `consumption_l_100km`) with no price or tariff assumptions.

**Consequence:** Because electric drivetrains are ~3× more energy-efficient than combustion engines, EVs land at ≈ 1.7–2.2 L_eq/100km while the best hybrids are ≈ 4.5 L/100km. EVs will therefore almost always receive a Fuel Economy sub-score close to 100 (normalized ≈ 1.0). This is intentional under energy-efficiency semantics.

**Alternatives considered (not implemented):**
- *Cost-based equivalence* (TRY/100km using fuel and electricity prices) — closer to what users feel, but depends on volatile prices; the cost module (`app/cost/`) already covers running cost separately.
- *Separate normalization per powertrain* — avoids EV dominance but makes cross-powertrain scores incomparable.

---

## 7. Recommendation Generation & API Integration (T25)

The recommendation pipeline runs end-to-end via `POST /api/recommendations`:

1. **Input Parsing:** Receives `Preference` data (budget, transmission, fuel types, body types, seat requirement, and priorities).
2. **Hard Filtering:** Runs `evaluate_hard_filters` (`app/engine/filters.py`) using `preference.hard_filter_criteria()`.
3. **Empty Match Handling (Conflict):** If 0 vehicles pass:
   - Computes which criteria eliminated vehicles.
   - Evaluates targeted relaxations (e.g. minimum budget needed for the cheapest vehicle matching other criteria, relaxing fuel type, transmission, body type, or seats).
   - Returns a structured `ConflictReport` with actionable `RelaxationSuggestion` items.
4. **Weighted Scoring & Ranking:** If vehicles match:
   - Normalizes and calculates weighted scores (`app/engine/scoring.py`) using full catalogue bounds (`compute_catalogue_bounds`), with `budget_fit` upper bound set to `min(p_max, 2 * budget_max_try - p_min)`.
   - Sorts candidate vehicles in descending score order; ties break deterministically by lower `price_try`, then lower equivalent consumption, then smaller `id`.
   - Builds `all_matches` (all matching vehicles with `score`, `cost_per_100km_try`, `estimated_annual_cost_try`, and `scored_criteria_count`) for expandable lists and UI sort controls.
   - Selects top 5 `recommendations` with **model diversity**: at most one highest-scoring variant per `(brand, model)`.
   - Extracts deterministic `strengths` and `weaknesses` tags.
   - Adds template explanation (fallback for when AI is disabled).
   - Computes `estimated_annual_cost_try` and `cost_per_100km_try` via `app.cost.calculator.annual_cost_for_vehicle` (using `annual_km` or `15,000 km` default; `None` if consumption is missing or invalid).
   - Returns a `RecommendationResult` containing up to 5 diverse `RecommendationItem` objects plus `all_matches`.

---

## 8. Thresholds & Deterministic Tagging (T23 / T27)

Thresholds implemented in `app/engine/service.py` (`_extract_strengths_and_weaknesses`). Criteria with weight `0` ("Önemsiz") are omitted from `strengths` and `weaknesses` (unless all weights are `0`, which falls back to equal weighting):

| Criterion / Parameter | Strength (`strengths`) | Weakness (`weaknesses`) | Behaviour |
|---|---|---|---|
| **Fuel Economy** (`fuel_economy`) | `sub_score >= 80.0` | `sub_score <= 40.0` | Emits localized fuel/energy efficiency label (`tr` / `en`) |
| **Interior Space** (`interior_space`) | `sub_score >= 80.0` | `sub_score <= 40.0` | Emits localized boot & passenger room label (`tr` / `en`) |
| **Performance** (`performance`) | `sub_score >= 80.0` | `sub_score <= 40.0` | Emits localized engine performance label (`tr` / `en`) |
| **Budget Fit** (`budget_fit`) | `sub_score >= 80.0` | `sub_score <= 35.0` | Emits localized price advantage / budget limit label (`tr` / `en`) |
| **Safety** (`safety`) | `sub_score >= 90.0` | `sub_score <= 60.0` | Evaluates normalized `safety` sub-score (`5★ = 100.0`, `≤ 3★ = ≤ 60.0`) |
| **Fallback strength** | `strengths` is empty | — | `"Balanced overall features"` / `"Dengeli genel özellikler"` |
| **Default annual distance** | `15,000 km` | — | Used when `preference.annual_km` is not provided |
| **Top-N cutoff** | `5` | — | At most 5 ranked recommendations returned |

---

## 9. Worked Example — Hand-Calculated Score (T27)

> [!NOTE]
> **Catalogue snapshot (29 Nov 2026, 20 vehicles):** The bounds below come from the 20-vehicle `data/vehicles.csv` snapshot as of 29 Nov 2026. As new vehicles are added to the catalogue, live bounds will shift; the exact arithmetic below is locked against the scoring engine with fixed snapshot bounds in `tests/test_scoring.py` (`test_worked_example_from_algorithm_doc`).

Using the 20-vehicle catalogue snapshot (29 Nov 2026), `compute_catalogue_bounds` produces:

- `consumption`: $\min = 1.69$, $\max = 6.30$ (equivalent L/100 km)
- `price`: $\min = 1{,}390{,}000$, $\max = 4{,}077{,}000$ TRY
- `power`: $\min = 90.0$, $\max = 530.0$ HP
- `space`: $\min = 554.0$, $\max = 1025.0$ (`trunk_l + seats * 50`)

**Target Vehicle (`id=22`):** Skoda Octavia Elite 1.5 TSI mHEV 150 PS DSG
- `price_try = 2,780,000 TRY`
- `consumption_l_100km = 5.2 L/100 km`
- `power_hp = 150 HP`
- `trunk_l = 600 L`, `seats = 5` $\rightarrow \text{space} = 600 + (5 \times 50) = 850.0$
- `euro_ncap_stars = 5`

**User Weights:**
`fuel_economy = 3`, `budget_fit = 3`, `interior_space = 2`, `performance = 1`, `safety = 2` (Total weight = $3 + 3 + 2 + 1 + 2 = 11$)

### Step 1: Sub-Scores (0–100, rounded to 1 decimal place)

1. **Fuel Economy:**
   $$\frac{6.30 - 5.20}{6.30 - 1.69} \times 100 = \frac{1.10}{4.61} \times 100 = 23.861\dots \rightarrow \mathbf{23.9}$$

2. **Budget Fit:**
   $$\frac{4{,}077{,}000 - 2{,}780{,}000}{4{,}077{,}000 - 1{,}390{,}000} \times 100 = \frac{1{,}297{,}000}{2{,}687{,}000} \times 100 = 48.269\dots \rightarrow \mathbf{48.3}$$

3. **Interior Space:**
   $$\frac{850.0 - 554.0}{1025.0 - 554.0} \times 100 = \frac{296.0}{471.0} \times 100 = 62.845\dots \rightarrow \mathbf{62.8}$$

4. **Performance:**
   $$\frac{150.0 - 90.0}{530.0 - 90.0} \times 100 = \frac{60.0}{440.0} \times 100 = 13.636\dots \rightarrow \mathbf{13.6}$$

5. **Safety:**
   $$\frac{5}{5} \times 100 = \mathbf{100.0}$$

### Step 2: Weighted Total Score

$$\text{score} = \frac{(3 \times 23.9) + (3 \times 48.3) + (2 \times 62.8) + (1 \times 13.6) + (2 \times 100.0)}{11}$$

$$\text{score} = \frac{71.7 + 144.9 + 125.6 + 13.6 + 200.0}{11} = \frac{555.8}{11} = 50.527\dots \rightarrow \mathbf{50.5}$$

For these fixed snapshot bounds and weights, `score_and_rank_vehicles(...)` produces the exact same sub-scores (`23.9`, `48.3`, `62.8`, `13.6`, `100.0`) and final score (`50.5`).

