# M5 Cost Model - Annual Energy Cost

> **Module:** M5 - Cost / Compare (`app/cost/`, `app/compare/`)
> **Author:** @SudeKarakoc1
> **Related tasks:** T40 (cost module), T41 (cost tests), T42 (compare API), T46 (this document)
> **Requirements:** FR-11, NFR-01, NFR-04, NFR-07

---

## 1. Overview

The cost model estimates the **annual energy cost** of a vehicle: fuel for petrol, diesel and hybrid
cars, electricity for electric cars. Nothing else is included.

The functions in `app/cost/calculator.py` are **pure and deterministic**: no database, no file or
network access, no global state, no rounding. The same input always gives the same output (NFR-01).
No LLM is involved in any number (NFR-01).

**Out of scope:** maintenance, insurance, MTV (annual vehicle tax), depreciation, parking, tolls and
charging-session fees. Reliable data for these is not available (see the project plan, section 1).

---

## 2. Formula

```
annual_cost = annual_km / 100 * consumption_per_100km * unit_price
```

| Vehicle | `consumption_per_100km` | `unit_price` | Result |
|---|---|---|---|
| petrol | `consumption_l_100km` (L/100 km) | `petrol_per_l` (TRY/L) | TRY per year |
| diesel | `consumption_l_100km` (L/100 km) | `diesel_per_l` (TRY/L) | TRY per year |
| hybrid | `consumption_l_100km` (L/100 km) | `petrol_per_l` (TRY/L) | TRY per year |
| electric | `consumption_kwh_100km` (kWh/100 km) | `electricity_per_kwh` (TRY/kWh) | TRY per year |

Units are never converted. An electric car uses **only** the kWh column and every other car uses
**only** the litre column. The unused column is not read at all, so an empty or invalid value there
cannot cause an error.

---

## 3. Public Functions

All functions are in `app/cost/calculator.py`.

| Function | Purpose |
|---|---|
| `EnergyPrices(petrol_per_l, diesel_per_l, electricity_per_kwh)` | Frozen dataclass holding the three prices. Validates them when created. |
| `annual_energy_cost(annual_km, consumption_per_100km, unit_price)` | The core formula. Returns `float`, or `None` if consumption is missing. |
| `unit_price_for(fuel_type, prices)` | Picks the price that matches the fuel type. |
| `annual_cost_for_vehicle(fuel_type, annual_km, consumption_l_100km, consumption_kwh_100km, prices)` | Picks the right consumption column and price for one catalogue vehicle, then applies the formula. |

`fuel_type` accepts a plain string or an enum (the `.value` attribute is used). Accepted values are
`petrol`, `diesel`, `hybrid` and `electric`. They are **lower case and case-sensitive**, matching
`docs/api-contract.md`. Anything else raises `ValueError("unsupported fuel_type: ...")`.

---

## 4. Hybrids

A hybrid is calculated like a petrol car: `consumption_l_100km` and `petrol_per_l`. The kWh value is
ignored. This fits self-charging hybrids such as the Toyota Corolla 1.8 Hybrid.

**Limitation:** plug-in hybrids are not modelled. If one were added to the catalogue, the electricity
part of its energy use would not be counted, and the result would be too low.

Plug-in hybrids are out of scope for the MVP according to `docs/data-dictionary.md`, so the catalogue
should only contain hybrids that report a single L/100 km value. This section therefore describes the
intended behaviour, not a gap that needs a fix.

---

## 5. Missing Data and Edge Cases

Missing data is never estimated (NFR-04). The UI shows "no data", never `0`.

| Case | Result |
|---|---|
| `consumption_per_100km` is `None` | `None` |
| `annual_km = 0` with consumption present | `0.0` |
| `annual_km = 0` with consumption missing | `None` (missing data wins over `0`) |
| Electric car with only `consumption_l_100km` filled | `None` (no fallback to the other column) |
| Petrol/diesel/hybrid car with only `consumption_kwh_100km` filled | `None` |
| Unit price `0` | `0.0` (a free price is valid) |

---

## 6. Validation

| Input | Rule | Error |
|---|---|---|
| `annual_km` | finite number, `>= 0` | `ValueError` naming `annual_km` |
| `unit_price` and every price in `EnergyPrices` | finite number, `>= 0` | `ValueError` naming the field |
| `consumption_per_100km` | `None`, or a finite number `> 0` | `ValueError` naming `consumption_per_100km` |
| `fuel_type` | one of the four values above | `ValueError("unsupported fuel_type")` |

Notes:

- `nan`, `inf` and `-inf` are rejected everywhere.
- Consumption `0` is **not** treated as missing. Only `None` means missing, and `0` raises an error.
- `annual_km` and `unit_price` are checked **before** the missing-consumption check, so an invalid
  km value raises even when consumption is `None`.
- The calculator has no upper limit and does not check that the result is finite. Upper limits are
  enforced by the API layer (see section 9).

---

## 7. Default Assumptions

Defaults live in `app/cost/defaults.py`. This file is the single source: Compare, recommendations
and Scenario Lab all import from it.

| Name | Value | Meaning |
|---|---|---|
| `DEFAULT_ANNUAL_KM` | 15,000 | Used when the user gives no yearly distance |
| `DEFAULT_ENERGY_PRICES.petrol_per_l` | 74.90 TRY/L | Petrol, also used for hybrids |
| `DEFAULT_ENERGY_PRICES.diesel_per_l` | 85.90 TRY/L | Diesel |
| `DEFAULT_ENERGY_PRICES.electricity_per_kwh` | 9.95 TRY/kWh | Public AC charging |
| `PRICES_CHECKED_AT` | 2026-12-15 | Date the prices were checked |

**These are example values only.** Energy prices change within days, so the UI shows them as
"example price, checked on `<date>`".

**Sources**

- **Petrol and diesel:** Istanbul (European side) pump prices on 2026-12-15, taken from news reports and Petrol Ofisi lists.
  Prices vary by distributor and city.
- **Electricity:** Trugo public **AC** charging. This is neither a home tariff nor DC fast charging
  (Trugo DC is about 14.98 TRY/kWh). Public AC was chosen because not every user can charge at home.
  The value comes from secondary sources and was **not verified on Trugo's own tariff page**.

**Home charging is cheaper.** A secondary source puts residential electricity at roughly 3-4 TRY/kWh,
about a third of the public AC price. An electric car's cost for a user who charges at home is
therefore clearly lower than the default shows. The user can change the electricity price in
Compare and in Scenario Lab (FR-12).

**Diesel in Scenario Lab.** Scenario Lab has one fuel-price slider, which sets the petrol price. The
diesel price is not a separate input: `build_prices` in `app/scenarios/service.py` scales it by the
default diesel/petrol ratio (85.90 / 74.90), so diesel moves together with petrol. With the slider
untouched, diesel is exactly the default 85.90 TRY/L and matches Compare. The electricity slider is
independent. In Compare, the three prices are separate query parameters.

---

## 8. Rounding and Presentation

The calculator **does not round**. Rounding happens only at the presentation layer.

| Endpoint | Output |
|---|---|
| `GET /api/compare` | `annual_cost_try`, rounded half up to a whole TRY (`_round_half_up` in `app/compare/service.py`) |
| `POST /api/recommendations` | `estimated_annual_cost_try`, rounded to 2 decimals |
| `POST /api/scenarios` | `estimated_annual_cost_try`, rounded to 2 decimals |

See section 11 for the inconsistency between these formats.

---

## 9. Where the Cost Is Used

| Consumer | Module | Annual km | Prices |
|---|---|---|---|
| `GET /api/compare` | M5 (`app/compare/`) | query parameter, `0`-`1,000,000`, default 15,000 | query parameters `0`-`10,000`, defaults from `app/cost/defaults.py`; applied with `dataclasses.replace` |
| `POST /api/recommendations` | M3 (`app/engine/service.py`) | `Preference.annual_km`, `1,000`-`200,000` | defaults from `app/cost/defaults.py` |
| `POST /api/scenarios` | M6 (`app/scenarios/`) | override or `Preference.annual_km`, `1,000`-`200,000` | `build_prices`: defaults from `app/cost/defaults.py`; petrol override; diesel is scaled by the default diesel/petrol ratio (section 7) |
| `GET /api/scenarios/break-even` | M6 (`app/scenarios/`) | query parameter, `1,000`-`200,000`, default 15,000 | `fuel_price_try` and `electricity_price_try` (`> 0`, `<= 1,000`) go through `build_prices`, same rules as Scenario Lab (section 7) |

A value outside an allowed range gives `422` (FastAPI default format). The compare endpoint accepts
`annual_km = 0` and returns a cost of `0`. The preference and scenario endpoints require at least
1,000 km.

---

## 10. Worked Examples

All results use `annual_cost = annual_km / 100 * consumption * price`.

**Petrol car (documented example):** 12,000 km, 5.2 L/100 km, 50 TRY/L.
`12,000 / 100 * 5.2 * 50 = 31,200` TRY.

**Electric car:** 12,000 km, 16 kWh/100 km, 5 TRY/kWh.
`12,000 / 100 * 16 * 5 = 9,600` TRY.

**Hybrid with default prices:** Toyota Corolla 1.8 Hybrid Dream, 15,000 km, 4.5 L/100 km, 74.90 TRY/L.
`15,000 / 100 * 4.5 * 74.90 = 50,557.5` TRY (50,558 in Compare).

**Petrol car with default prices:** Hyundai i20, 15,000 km, 6.3 L/100 km, 74.90 TRY/L.
`15,000 / 100 * 6.3 * 74.90 = 70,780.5` TRY (70,781 in Compare).

**Diesel car with default prices:** Opel Astra 1.5 130 HP Diesel AT8 Edition, 15,000 km,
4.9 L/100 km, 85.90 TRY/L.
`15,000 / 100 * 4.9 * 85.90 = 63,136.5` TRY (63,137 in Compare). Compare, recommendations and Scenario Lab show this same
value.

**Electric car with default prices:** 15,000 km, 16 kWh/100 km, 9.95 TRY/kWh.
`15,000 / 100 * 16 * 9.95 = 23,880` TRY.

**Missing data:** a vehicle with no consumption value gives `None`, shown as "no data". It is never
shown as `0`, even when `annual_km` is `0`.

---

## 11. Known Issues

Status on 7 December 2026. Remove an item here when it is fixed.

**Resolved**

- **Duplicated default prices** (fixed in #111 for `app/engine/service.py` and in #112 for
  `app/scenarios/service.py`). Both modules now import `DEFAULT_ANNUAL_KM` and the default prices
  from `app/cost/defaults.py`, so Compare, recommendations and Scenario Lab use the same values
  (74.90 / 85.90 / 9.95) and show the same yearly cost for the same car.
- **`or` fallback for annual km** (fixed in #111 and #112). Both modules now use an `is None` check,
  so `0` is no longer replaced by 15,000. This was not reachable before, because the schema requires
  at least 1,000 km.

**Open**

1. **Inconsistent rounding.** Compare returns whole TRY, recommendations and scenarios return two
   decimals (section 8).

2. **Inconsistent km limits.** Compare accepts `0`-`1,000,000` km, preferences and scenarios accept
   `1,000`-`200,000` km (section 9).

3. **Hidden errors in recommendations.** `app/engine/service.py` catches `ValueError` from the cost
   function and shows no cost, so invalid catalogue data looks the same as missing data.

---

## 12. Tests

`tests/test_cost.py` covers `app/cost/` and uses only pure function calls:

- known inputs (documented examples, a real catalogue row)
- boundary values (0 km, 1 km, very large km, zero price)
- missing data and the wrong unit column (NFR-04)
- invalid input (negative, `nan`, `inf`, zero consumption, unsupported or wrong-case fuel type)
- price selection, including str-based and plain enums
- determinism, linearity in km, no rounding, no mutation of the prices object
- the default values in `defaults.py`

Run it with:

```
python -m pytest tests/test_cost.py --cov=app/cost --cov-report=term-missing
```

The target is at least 70 % coverage for the cost module (NFR-07).