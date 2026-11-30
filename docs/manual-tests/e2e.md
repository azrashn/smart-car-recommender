# Manual test: end-to-end flow (T55)

Flow: survey → results → compare → scenario. Automated counterpart: `tests/test_e2e_flow.py`
(API only, AI off). This list covers what a script cannot: the pages themselves.

Start: `python -m uvicorn app.main:app --reload`, open `http://localhost:8000/`.
Run the whole list twice: once with `AI_PROVIDER=none` and once with `AI_PROVIDER=gemini`
and a valid `GEMINI_API_KEY` (see README, "AI'ı açmak"). Note date, browser and result in the
test report (`docs/test-report.md`).

| # | Steps | Expected |
|---|---|---|
| 1 | Open `/`. | Home page, menu works, "Ankete başla" opens `survey.html`. |
| 2 | Fill the survey (budget 3.000.000 TL, automatic, 5 seats, fuel economy high) and submit. | `results.html` opens; up to 5 cars, each with score, strengths, weaknesses, explanation. |
| 3 | Check the list. | Scores fall from top to bottom; every car is within budget and automatic. |
| 4 | Open `results.html` directly in a new tab without a survey. | Redirect to `survey.html` with "Önce anket yapın". |
| 5 | Submit a survey that no car can satisfy (budget 50.000 TL). | Conflict message with a suggestion (for example a higher budget), no empty page. |
| 6 | From the results, go to the comparison with 2 cars, then with 3. | Table and chart show the chosen cars in the chosen order; best values are marked. |
| 7 | Try to compare 1 car or 4 cars. | A clear message, no crash. |
| 8 | Open "Scenario Lab" from the results. | "ÖNCE" list equals the results; "SONRA" starts identical with `=`. |
| 9 | Raise "Performans", lower "Yakıt ekonomisi". | Ranking and ▲/▼ markers update; summary sentence matches the lists. |
| 10 | Return to the survey, change one answer, submit again. | Results and scenario reflect the new answer (no stale data). |
| 11 | With AI on: look at the explanations. | Text is Turkish and mentions only facts about the car. With AI off: the rule-based explanation appears; no error. |
| 12 | With AI on, remove the key and reload. | App still answers (rule-based fallback); no 500 page. |
| 13 | Reload every page (F5) in the middle of the flow. | State is kept (sessionStorage) or the page redirects with a message. |
| 14 | Repeat steps 2–9 at a 375 px wide window. | No horizontal scrolling; controls usable by touch. |

Record failures as GitHub issues with the step number.
