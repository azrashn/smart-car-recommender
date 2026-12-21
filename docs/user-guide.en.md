# AutoMatch User Guide

[Türkçe](user-guide.md) | **English**

AutoMatch scores cars against your budget and priorities and shows **why** it recommends each one. This guide is written for first-time users; no technical knowledge is needed. The screenshots show the Turkish interface; the English one is identical in layout (see [Switching language](#8-switching-language-tren)).

## Contents

1. [Starting the app](#1-starting-the-app)
2. [Home page](#2-home-page)
3. [Survey](#3-survey)
4. [Results](#4-results)
5. [Catalog](#5-catalog)
6. [Compare](#6-compare)
7. [Scenario Lab](#7-scenario-lab)
8. [Switching language (TR/EN)](#8-switching-language-tren)
9. [Common situations](#9-common-situations)
10. [Privacy](#10-privacy)

---

## 1. Starting the app

Installation is described in [README.en.md](../README.en.md#installation), so it is not repeated here. In short: install the dependencies, load the data (`python -m app.db.seed`), start the server (`uvicorn app.main:app`) and open <http://127.0.0.1:8000> in your browser.

The top menu is the same on every page: **Home · Survey · Results · Catalog · Compare · Scenario Lab**, with the language selector on the right.

## 2. Home page

**What it is for:** introduces the app and offers two ways in.

![Home page](img/user-guide/01-home.png)

1. **Start the survey**: opens the 5-step survey (the recommended path).
2. **Browse the catalog**: lets you explore all cars without taking the survey.

The three boxes below summarise the idea: explained recommendations, Scenario Lab and transparent data.

## 3. Survey

**What it is for:** collects your budget, usage and priorities. It has 5 steps, with a "Step 1 / 5" indicator and a progress bar. Move with **Next** and **Back**.

### Step 1: Budget

![Survey, step 1](img/user-guide/02-survey-step1-budget.png)

1. Fill in **Maximum budget (TL)**: the highest amount you do not want to exceed, e.g. `2.500.000`. If you have no upper limit, tick **I have no budget limit** instead; cars are then not filtered by price. One of the two is required (\*).
2. Optionally enter **Minimum budget (TL)**. It removes cars below that price.
3. Press **Next**.

If a value is wrong (for example the minimum is higher than the maximum), a red message appears under the field.

### Step 2: Usage profile

1. Pick one **Primary usage**: City, Highway, Mixed or Family.
2. Optionally enter your **Estimated annual distance** (1,000 – 200,000 km). It drives the annual energy cost; if you leave it empty the app uses its own default.

### Step 3: Vehicle preferences

![Survey, step 3](img/user-guide/03-survey-step3-vehicle.png)

- **Transmission**: No preference, Manual or Automatic.
- **Fuel types** and **Body types**: you can select several. If you select none, all are accepted.
- **Minimum number of seats** (2 – 9): optional.

These are **hard constraints**: cars that do not match are removed. Anything you leave unset counts as "No preference".

### Step 4: Priorities

![Survey, step 4](img/user-guide/04-survey-step4-priorities.png)

Set the importance of five criteria: **Not important, Low, Medium, High** (default Medium). A criterion marked **Not important** does not count towards the score; if you mark all five Not important, the criteria count equally.

| Criterion | Meaning |
| --- | --- |
| Fuel economy | Low consumption and energy efficiency |
| Interior space | Roomy cabin and a large boot |
| Performance | High horsepower |
| Budget fit | Staying as far below the maximum budget as possible |
| Safety | Euro NCAP safety rating |

Constraints remove cars; priorities decide the **order** of the remaining ones.

### Step 5: Confirm

![Survey, step 5](img/user-guide/05-survey-step5-summary.png)

A summary of your answers appears. To change something, press **Edit** next to that section to return to that step. When everything is right, press **See recommendations** to open the results.

> **Note:** If you stop halfway, your answers are kept temporarily in this browser tab and are deleted when you close it.

### Describing in free text

With the **Free text** tab at the top of the survey page you can also describe your preferences in your own words ("up to 1.5 million, city driving, automatic, a fuel-efficient SUV…").

![Survey, free text](img/user-guide/13-survey-free-text.png)

1. **Write:** type what you are looking for in the text box (up to 2000 characters).
2. Press **Extract preferences**. The "What we understood" card shows the values found in your text and the method used.
3. **Answer the missing questions:** questions appear for information the text lacks (e.g. budget, usage, fuel). You can pick "No preference" if you like. **The budget is required:** type the amount or add "no budget limit" to the text. The "What we understood" card shows all five priorities; a criterion you called unimportant shows as "Not important (0)".
4. **Confirm:** **Confirm and show recommendations** opens the results. To adjust every field yourself, press **Edit in form**; the values arrive filled in the 5-step form.

> **Note:** When AI is turned off or unavailable, extraction is **rule-based**; the card says "Method: Rule-based". It understands only known phrases and leaves anything unclear empty, then asks you.

## 4. Results

**What it is for:** shows the **top 5 cars** for your preferences. At the top it says how many cars match your criteria in total (this can be more than 5, and they are all in the [list](#all-matching-cars-list) below).

![Results](img/user-guide/06-results.png)

> **Note:** If you open Results without taking the survey, a "Please fill in the survey first" warning appears and after about 2 seconds you are redirected to the survey. Press **Go to the survey** if you do not want to wait.

Each card contains:

- **Rank and car name** (brand, model, variant, year).
- **Price**, with a "sample price" tag as a reminder that it is not binding.
- **Score (0–100)** with a progress bar. The score is a weighted average of five criteria; the list below it gives each criterion's 0–100 score.
- **Criteria count**: the line "Score based on 5 of 5 criteria" under the score shows how many criteria the score was calculated from. A criterion without data shows "no data" in the list and lowers the count (e.g. "3 of 5").
- **Estimated annual energy cost** (fuel or electricity).
- **Strengths** and **Weaknesses**.
- **Explanation**: a short text on why the car ranks where it does.

**To compare:** tick **Compare** on 2 or 3 cars and press **Compare selected** at the bottom. You cannot select more than 3. **Try a scenario** opens Scenario Lab.

### All matching cars list

Below the cards is **All matching cars (N)**; click it to open. It lists **every version** that fits your constraints, including those outside the top 5, one row per car: rank number, car name, score, price and cost per 100 km. Rows for cars that are in the top 5 carry an **In top 5** badge. The `#` number is the car's place in the score ranking and does not change when you re-sort.

- The **Sort by** menu offers **Recommended** (score order), **Price (low to high)** and **Cost per 100 km (low to high)**. It changes only this list; the top 5 cards above stay as they are.
- Cars without a cost per 100 km ("no data") go to the end when sorting by that cost and are never counted as 0.
- The order can differ from the top 5: the top 5 shows only the highest-scoring version of each model, while the list contains all versions of a model.
- The cost per 100 km uses the app's sample fuel and electricity prices.

### When no car matches (conflict report)

If no car fits your constraints you see a report instead of an empty list:

![Conflict report](img/user-guide/11-results-conflict.png)

- **Reason**: a short description.
- **Blocking constraints**: which constraints emptied the result (here, maximum budget).
- **How to widen your search**: what to loosen and how many more cars that would open (e.g. raising the budget to 1,460,000 TL unlocks 1 more car).
- **Edit preferences**: reopens the survey.

> The screenshot shows the Turkish interface; the English labels are "No cars match your criteria", "Blocking constraints", "How to widen your search" and "Edit preferences".

## 5. Catalog

**What it is for:** browse and filter all cars without taking the survey, and see where each car's data comes from.

![Catalog](img/user-guide/07-catalog.png)

1. Use the filters on the left: **Brand, Fuel type, Body type, Transmission** and **Price range**. Press **Apply**; **Clear** resets everything.
2. Results show 12 cars per page; use **Previous / Next** at the bottom.
3. Press **Details and sources** on a card.

![Vehicle details](img/user-guide/08-catalog-detail.png)

The detail window shows technical values, **the date the price was checked** and **links to the technical and price sources**. Close it with **Close** or the `Esc` key.

Tip: your filters are kept in the address bar, so you can share the exact view by copying the link. While a detail window is open, the `id=` value in the address is the car's ID, which the Compare page uses.

## 6. Compare

**What it is for:** puts 2 or 3 cars side by side.

![Compare](img/user-guide/09-compare.png)

**Two ways to choose cars:**

- Tick them on the Results page and press **Compare selected** (easiest).
- Type their IDs into **Vehicle IDs** on the Compare page, separated by commas (e.g. `2,6,10`), and press **Compare**. The button stays disabled until 2 or 3 valid IDs are entered.

The page shows:

- **Table**: year, body, fuel, transmission, price, annual energy cost, consumption, power, seats, boot, Euro NCAP and source links. The best value in each row gets a green **Best** badge.
- **Charts**: two bar charts for annual energy cost and price. They are drawn by a component loaded from the internet; without internet the values are still in the table.
- **Assumptions**: which annual km and petrol, diesel and electricity prices the cost uses. Hybrid cars are costed at the petrol price.

**How is the cost calculated?** `annual km ÷ 100 × consumption per 100 km × unit price`. It covers fuel/electricity only; insurance, tax, maintenance and resale value are not included.

## 7. Scenario Lab

**What it is for:** answers "what if my annual km or my priorities change?". The ranking is recalculated as you move the sliders.

![Scenario Lab](img/user-guide/10-scenario.png)

> Scenario Lab uses the preferences from your survey. If you open it without taking the survey, you are redirected to the survey with a "Please complete the survey first" message.

1. Under **Assumptions**, adjust **Annual km**, **Petrol price** and **Electricity price**. These only change the **annual cost estimate**.
2. Under **Priority weights**, set each of the five criteria to Not important (0), Low (1), Medium (2) or High (3). A criterion set to Not important has a 0% share; if all five are, the shares are equal. The percentage beside it is that criterion's share of the total. **These change the ranking.**
3. Under **Ranking: before / after**, the left list is the starting point (BEFORE) and the right one the new result (AFTER). Badges say what happened using both symbol and text: ▲ moved up, ▼ moved down, "=" unchanged, "new" entered the top 5, "✕" left the top 5. The sentence above summarises it (e.g. "1 moved up, 1 moved down.").
4. **Reset** returns everything to the starting values.
5. At the bottom is the **Break-even km** card: pick two cars to see after how many km the pricier one pays back its price difference through lower energy costs. If it never does, the card says so ("No break-even").

## 8. Switching language (TR/EN)

Choose Türkçe or English in the **language selector** at the right of the menu. The page is translated without reloading, and your choice is remembered in this browser.

![English home page](img/user-guide/12-home-en.png)

When a page opens you may briefly see Turkish text; this is known behaviour. Only the interface is translated; car names and official source links stay the same.

## 9. Common situations

**No cars were found.**
Your constraints are too tight together. Read the [conflict report](#when-no-car-matches-conflict-report): it names the blocking constraint and what you would unlock by loosening it. The most common cause is a low maximum budget. Use **Edit preferences** to redo the survey.

**What does "no data" mean?**
The manufacturer's source does not publish that value. AutoMatch does **not guess** it and never shows 0 instead. A car without consumption data also shows "no data" for annual cost, and the break-even calculation in Scenario Lab cannot be done for it.

**Are the prices current?**
No, **prices are samples**. They come from the manufacturer's official Turkish price list, and the **check date** is shown on the cards, in the catalog details and in Compare. Always confirm the current price with the seller before buying. Fuel and electricity unit prices are also sample values.

**What happens when AI is off?**
Nothing breaks. Filtering, scoring and cost calculation never use AI and follow the same rules, so the ranking does not depend on it. With AI off, the "Explanation" texts are generated from a fixed template ("… ranks 1st with a score of …"). Only if AI is enabled in the settings (see the README, "Enabling AI") does it write the explanation text.

**Results or Scenario Lab sent me back to the survey.**
Your preferences live in this browser tab. In a new tab, or after closing it, you need to fill in the survey again. The Results page shows a "Please fill in the survey first" warning first; use **Go to the survey** to continue at once.

**I see "Recommendations could not be loaded" or "The catalog could not be loaded".**
The server cannot be reached. Check that it is running and press **Try again**.

## 10. Privacy

AutoMatch **does not ask for personal data**: no name, email, phone, ID or account. The survey only asks about budget, usage and car preferences. Your preferences stay in the browser tab's memory and your language choice is stored in the browser. If AI is enabled, only your preferences and the calculated results are used to write the explanation.
