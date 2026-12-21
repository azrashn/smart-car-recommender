# AutoMatch — Smart Car Recommender

[Türkçe](README.md) | **English**

> An AI-assisted, explainable and scenario-based vehicle recommendation and decision support web platform.
> SENG 461 term project.

![CI](https://github.com/azrashn/smart-car-recommender/actions/workflows/ci.yml/badge.svg)

---

## Contents

1. [Purpose](#purpose)
2. [Scope](#scope)
3. [Features](#features)
4. [Architecture](#architecture)
5. [Tech stack](#tech-stack)
6. [Installation](#installation)
7. [Usage](#usage)
8. [API](#api)
9. [Testing](#testing)
10. [Data sources](#data-sources)
11. [Project structure](#project-structure)
12. [Development process](#development-process)
13. [Team](#team)
14. [License](#license)

---

## Purpose

Buying a car means weighing budget, fuel consumption, usage, space and safety at the same time. AutoMatch collects the user's needs through a survey or free text, then **scores and explains** matching vehicles. It also shows **how the ranking changes** when annual mileage or priorities change.

**Problem:** Someone buying a new car in Turkey has to collect price, consumption, boot space and safety data from different manufacturer sites and compare them by hand. When their preferences conflict (e.g. a low budget and an electric SUV), they cannot see why nothing matches. AutoMatch gathers this data in one sourced catalog and states the reason behind every recommendation.

**Target users:** Individual buyers who buy a car for the first time or rarely, are not comfortable with technical terms and want to see the reasoning behind their decision.

## Scope

**In scope:**

- A catalog of 202 new-car variants (84 models from 24 brands), each with a source link and check date
- Preference input via survey and free text (TR/EN)
- Rule-based filtering and weighted scoring (0–100)
- Recommendation explanations and explanations of conflicting preferences
- Side-by-side comparison of 2–3 vehicles with annual fuel/energy cost
- Scenario Lab: instant re-ranking when mileage, fuel price or priorities change
- Results show the top 5 recommendations and, below them, all matching cars (sortable by price and cost per 100 km)
- Vehicle photos: taken from manufacturers' press sites; source and credit are in `app/static/img/cars/manifest.json`; cars without a photo get a drawn illustration. The usage terms of the photos have not been verified individually; this is an educational project.

**Deliberately out of scope:** user accounts, live listing scraping, used-car price prediction, maintenance/insurance costs, brand preference, LPG/CNG/PHEV vehicles, deployment.

## Features

| Feature | Description | Screenshot |
| --- | --- | --- |
| Vehicle catalog | `catalog.html` lists every vehicle with brand, fuel, body, transmission and price-range filters and pagination. Each vehicle's details show links to the technical-data and price sources and the price check date; values the source does not publish are shown as "no data". Filters are kept in the URL (`?fuel_type=electric&id=10`). | <img src="docs/img/catalog.png" alt="Catalog page filtered to electric vehicles" width="260"> |
| Needs analysis | The `survey.html` survey collects budget, usage, transmission, fuel, body type, seats and priorities (`POST /api/preferences/form`). Free text is turned into preferences by `POST /api/preferences/text` (rule-based Turkish/English parser, Gemini when AI is on); the response suggests up to 3 follow-up questions for fields left empty. Every page works in TR/EN (`js/i18n.js`, [docs/i18n.md](docs/i18n.md)). | |
| Recommendation engine | Hard constraint filtering (budget, transmission, fuel type, seats, body type), 0–100 weighted scoring, strengths/weaknesses detection, and constraint relaxation suggestions. `app/engine/filters.py` is a pure Python module with no database dependency. | |
| AI explanations | Gemini only extracts preferences from text and explains results and conflicts; it never changes the ranking. Numbers not in the catalog are rejected (`app/ai/safeguards.py`), user text is fenced in the prompt and responses are cached (`app/ai/cache.py`). With `AI_PROVIDER=none`, template-based fallbacks are used. | |
| Comparison and cost | `results.html` shows the top 5 recommendations with score, strengths and weaknesses. `compare.html` compares 2–3 vehicles side by side (`GET /api/compare`). Annual fuel/energy cost comes from `app/cost/calculator.py`, with all assumptions in one place (`app/cost/defaults.py`, [docs/cost-model.md](docs/cost-model.md)). | |
| Scenario Lab | `scenario.html`: when annual mileage, fuel/electricity price or priorities change, the ranking is recomputed and each vehicle's rank change (▲/▼/=) is shown (`POST /api/scenarios`). For two vehicles it computes after how many km the pricier one pays back (`GET /api/scenarios/break-even`). | |

## Architecture

A single FastAPI app serves both the JSON API and static pages. Filtering, scoring and cost calculation are deterministic Python functions. The LLM only extracts preferences from text and explains computed results; **the system works fully with AI turned off.**

```
Browser (HTML/CSS/JS) ──HTTP──▶ FastAPI
                                  ├── catalog   (M1) ──▶ SQLite ◀── data/vehicles.csv
                                  ├── preferences (M2)
                                  ├── engine    (M3)
                                  ├── ai        (M4) ──▶ Gemini API (optional)
                                  ├── cost / compare (M5)
                                  └── scenarios (M6)
```

Details: [docs/architecture.md](docs/architecture.md)

## Tech stack

| Layer | Technology |
| --- | --- |
| Backend | Python 3.11+, FastAPI, Uvicorn, Pydantic |
| Database | SQLite, SQLAlchemy 2 |
| Frontend | HTML, CSS, JavaScript, Chart.js |
| AI | Google Gemini API (optional), rule-based fallback |
| Testing and quality | pytest, pytest-cov, ruff, GitHub Actions |

## Installation

**Requirements:** Python 3.11+ and Git.

```bash
git clone https://github.com/azrashn/smart-car-recommender.git
cd smart-car-recommender

python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env

python -m app.db.seed       # data/vehicles.csv → automatch.db
uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000> — API docs: <http://127.0.0.1:8000/docs>

On success, `python -m app.db.seed` prints `Seeded 202 vehicles from …/data/vehicles.csv into sqlite:///…/automatch.db`. To check the setup, <http://127.0.0.1:8000/health> should return `{"status":"ok", …, "ai_provider":"none"}`.

> **Note (`app.db.seed`):** Validates `data/vehicles.csv` against `app.schemas.vehicle.Vehicle` before seeding the `vehicles` table (`app/db/models.py`). Fails fast without writing if the header is invalid, duplicate IDs exist, required source/date fields are empty, or enum values are invalid; safe to re-run idempotently. The app also reloads the catalog from the CSV on every start; if the CSV is invalid, the previous catalog is kept and the error is logged.

**Common problems:**

- `python` not found / older than 3.11: use `python3` on macOS/Linux or `py -3.11` on Windows.
- `ModuleNotFoundError: No module named 'app'`: run the commands from the project root (`smart-car-recommender/`) with the virtual environment activated.
- Port 8000 is busy: `uvicorn app.main:app --reload --port 8001`.

### Enabling AI (optional)

1. Get an API key from [Google AI Studio](https://aistudio.google.com/).
2. Set the following in `.env`:

```env
AI_PROVIDER=gemini
GEMINI_API_KEY=your-key
```

With `AI_PROVIDER=none` (default), rule-based and template fallbacks are used.

## Usage

📖 Step-by-step user guide (with screenshots): [docs/user-guide.en.md](docs/user-guide.en.md) · [Türkçe](docs/user-guide.md)

1. **Home:** choose "Start the survey" to enter preferences or "Browse the catalog" to see every vehicle. Switch the language (Türkçe/English) from the selector at the top right.
2. **Survey:** enter your budget, usage and priorities. Instead of filling in the form, you can also describe the car you want in your own words on the "Free text" tab, for example *"I want an automatic SUV under 2 million TL"* (Turkish text works too). You are asked for the missing information, and after you confirm you are taken to the results page. To try the API directly: `POST /api/preferences/text` (<http://127.0.0.1:8000/docs>).
3. **Results:** the top 5 vehicles with score, strengths, weaknesses and an explanation. If nothing matches, the page shows which preferences conflict and what could be relaxed.
4. **Compare:** select up to 3 vehicles and compare them side by side.
5. **Scenario Lab:** change annual mileage, fuel price and priorities and watch the ranking update.
6. **Catalog:** filter the vehicles; the detail view shows the technical and price sources and the price check date.

Step-by-step demo: [docs/demo-script.md](docs/demo-script.md) · Page flow: [docs/ui-flow.md](docs/ui-flow.md)

## API

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/api/vehicles` | Vehicle list and filters |
| GET | `/api/vehicles/{id}` | Vehicle detail |
| POST | `/api/preferences/form` | Preferences from the survey |
| POST | `/api/preferences/text` | Preferences from free text |
| POST | `/api/recommendations` | Recommendations or conflict report |
| GET | `/api/compare?ids=1,2,3` | Comparison |
| POST | `/api/scenarios` | Scenario-based re-ranking |
| GET | `/api/scenarios/break-even` | Break-even (km and years) for two vehicles |
| GET | `/health` | App status and AI provider |

Contract: [docs/api-contract.md](docs/api-contract.md)

## Testing

```bash
pip install -r requirements-dev.txt
pytest --cov=app
ruff check .
```

### End-to-end tests

`tests/test_e2e_flow.py` runs the survey → recommendations → comparison → scenario flow
against the real app and the real catalog (AI off). It checks properties instead of vehicle
names (ranking, budget and transmission fit, consistency between steps), so it does not break
when the catalog grows. Manual checklist for the pages: [docs/manual-tests/e2e.md](docs/manual-tests/e2e.md).

```bash
pytest tests/test_e2e_flow.py -v
```

### Catalog and seed tests

`tests/test_db_seed.py` covers the CSV → SQLite load (idempotent; missing sources, invalid
enums, duplicate ids and a wrong header are rejected). `tests/test_catalog_api.py` covers
`GET /api/vehicles` and `GET /api/vehicles/{id}`: single filters and filter combinations
(case-insensitive brand, inclusive price bounds), paging, 422/404 errors, the detail matching
its CSV row, and the catalog reload on startup. Expected results are computed from the CSV
on every run, so adding vehicles does not break them; the tests use a temporary database and
never touch `automatch.db`.

```bash
pytest tests/test_db_seed.py tests/test_catalog_api.py -v
```

### Cost tests

The annual energy cost (`app/cost/calculator.py`) is computed as
`annual_cost = annual_km / 100 * consumption_per_100km * unit_price`
(L/100 km and TRY/L for combustion and hybrid vehicles, kWh/100 km and TRY/kWh for electric).
The tests live in `tests/test_cost.py`. They check the documented example (12,000 km,
5.2 L/100 km, 50 TRY/L → 31,200 TRY) and a real catalog row (Corolla 1.8 Hybrid Dream).
Edge cases covered:

- 0, 1, 100 and 10,000,000 km; zero price
- missing or wrong-unit consumption → `None`, never estimated (NFR-04)
- negative, `nan` and `inf` inputs, zero consumption → `ValueError`
- unsupported or upper-case `fuel_type` → `ValueError`
- determinism, linearity in km, no rounding, inputs left unchanged

```bash
pytest tests/test_cost.py -v
pytest --cov=app/cost --cov-report=term-missing --cov-fail-under=70
```

Results summary and manual test table: [docs/test-report.md](docs/test-report.md). 3–5 minute demo flow: [docs/demo-script.md](docs/demo-script.md).

### AI ablation experiment (T36)

`scripts/ablation.py` compares the rule-based parser with Gemini on 30 TR/EN sentences (`tests/fixtures/nl_samples.json`). Result of a real Gemini run (2026-12-09, `gemini-3.5-flash-lite`):

| System | Field accuracy | Valid preference | Median latency |
| --- | --- | --- | --- |
| Rule-based | 97/102 (95.1%) | 70.0% | ~0 ms |
| AI only | 92/102 (90.2%) | 80.0% | 1.1 s |
| **AI + rule fallback** (what `/text` returns) | **98/102 (96.1%)** | **83.3%** | 1.1 s |

AI reads wording the rules miss ("bir buçuk milyon", "yüz elli bin"); for the 2 requests AI could not answer, the rule-based fallback took over. Without a key: `python scripts/ablation.py --no-ai`. Details: [docs/ablation-results.md](docs/ablation-results.md), [docs/ai-integration.md](docs/ai-integration.md).

## Data sources

The catalog has 202 vehicle variants (`data/vehicles.csv`). Specifications and prices come from the manufacturers' official Turkish websites; each row has links to its technical and price sources and the price check date (`price_checked_at`). Sources and decisions per vehicle: [data/SOURCES.md](data/SOURCES.md)

Data rules ([docs/data-dictionary.md](docs/data-dictionary.md)):

- Consumption is the WLTP combined value; when a range is given, the upper value is used.
- Prices are turnkey **list prices** without campaigns (TRY). They may change after the check date.
- Boot space is recorded only as a VDA figure; Euro NCAP only when a rating is still valid.
- **NFR-04:** A value the source does not publish is never estimated; the field stays empty. The UI shows it as "no data", and scoring and cost ignore it.
- PHEV, LPG and CNG are out of MVP scope.

To add a vehicle: append the row to `data/vehicles.csv` with the next `id`, list its sources in `data/SOURCES.md` and run `pytest tests/test_vehicle_csv.py tests/test_vehicle_schema.py`.


## Project structure

```
app/        application code (one folder per module)
data/       vehicle data (CSV) and source list
docs/       architecture, API, algorithm, testing and user docs
scripts/    helper scripts (ablation.py: rule-based vs AI comparison, T36)
tests/      pytest tests and fixtures
```

## Development process

- Tasks: [GitHub Issues](https://github.com/azrashn/smart-car-recommender/issues) and the [Projects board](https://github.com/azrashn/smart-car-recommender/projects)
- Branch and commit rules: [CONTRIBUTING.md](CONTRIBUTING.md)
- Releases: [Releases](https://github.com/azrashn/smart-car-recommender/releases)

## Team

| Member | GitHub | Module | Responsibility |
| --- | --- | --- | --- |
| Belis Özçelik | [@Belisozcelik](https://github.com/Belisozcelik) | M1 | Vehicle data and catalog |
| Fatih Oğuz Kaya | [@fatihoguzkaya](https://github.com/fatihoguzkaya) | M2 | Preference input and i18n |
| Karya Demirciler | [@karya-karya](https://github.com/karya-karya) | M3 | Recommendation engine |
| Orhan Çardak | [@orhancardak](https://github.com/orhancardak) | M4 | AI layer |
| Sude Karakoç | [@SudeKarakoc1](https://github.com/SudeKarakoc1) | M5 | Comparison, cost and results UI |
| Esma Azra Şahin | [@azrashn](https://github.com/azrashn) | M6 | Scenario Lab, testing and CI |

## License

<!-- Team decision: MIT or "educational use only" -->
This project was developed for educational purposes as part of the SENG 461 course.
