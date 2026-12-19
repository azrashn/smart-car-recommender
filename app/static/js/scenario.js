/* Scenario Lab (T51, T52, T53): sliders -> POST /api/scenarios (debounced) -> before/after ranking,
 * rank shifts (arrows + colour + summary) and cost chart; break-even km for two recommended cars.
 *
 * - Defaults for km and prices come from the API (a call with empty overrides), so the
 *   numbers live in one place (app/scenarios/service.py).
 * - Only controls the user actually moved are sent as overrides; the survey's own values
 *   are never silently rounded or replaced.
 * - All API data is written with textContent (never innerHTML). */
(function () {
  "use strict";

  const STORAGE_KEY_PREFERENCE = "automatch.preference";
  const DEBOUNCE_MS = 150; // keeps "slider change -> updated list" under the 300 ms criterion
  // "none" (Önemsiz) has weight 0: the criterion does not count (all 0 → equal weights in M3).
  const WEIGHT = { none: 0, low: 1, medium: 2, high: 3 };
  const LEVEL = { 0: "none", 1: "low", 2: "medium", 3: "high" };
  // [API key, i18n key under scenario.criteria.*]
  const CRITERIA = [
    ["fuel_economy", "fuelEconomy"],
    ["interior_space", "interiorSpace"],
    ["performance", "performance"],
    ["budget_fit", "budgetFit"],
    ["safety", "safety"],
  ];

  const $ = (id) => document.getElementById(id);
  // Texts and number formats come from i18n.js (T15); they follow the selected language.
  const i18n = window.AutoMatchI18n;
  const t = (key, params) => i18n.t(key, params);
  const nf = (v) => i18n.formatNumber(v, 1);
  const money = { format: (v) => i18n.formatNumber(v, 0) };
  const nf2 = {
    format: (v) => new Intl.NumberFormat(i18n.getLanguage() === "en" ? "en-US" : "tr-TR",
      { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(v),
  };

  let preference = null;
  let baseWeights = {};
  let base = null; // { annual_km, fuel_price_try, electricity_price_try } as returned by the API
  let touched = { annual_km: false, fuel_price_try: false, electricity_price_try: false, priorities: new Set() };
  let timer = null;
  let controller = null;
  let requestSeq = 0;
  let beforeItems = []; // the "before" top 5 (base run), kept to mark who moved or dropped out
  let afterItems = [];
  let lastBreakEven = null; // last break-even result, re-rendered when the language changes
  let alertSpec = null; // { key, params, kind } of the alert on screen (null: server text or hidden)
  let conflictShown = false; // the current alert is a conflict report written by the server
  let beController = null;
  let beSeq = 0;

  function showAlert(message, kind, retry) {
    const box = $("scenarioAlert");
    box.className = "alert-box alert-" + (kind || "warning");
    box.textContent = message;
    if (retry) {
      const actions = document.createElement("div");
      actions.className = "alert-actions";
      const button = document.createElement("button");
      button.type = "button";
      button.className = "btn btn-secondary";
      button.textContent = t("scenario.error.retry");
      button.addEventListener("click", function () {
        hideAlert();
        retry();
      });
      actions.appendChild(button);
      box.appendChild(actions);
    }
    box.hidden = false;
  }
  // Alert from a translation key; remembered so it can be redrawn after a language change.
  // `retry` (optional) adds a "Try again" button that calls it.
  function showAlertKey(key, params, kind, retry) {
    alertSpec = { key: key, params: params, kind: kind, retry: retry };
    conflictShown = false;
    showAlert(t(key, params), kind, retry);
  }
  function hideAlert() {
    alertSpec = null;
    conflictShown = false;
    $("scenarioAlert").hidden = true;
  }
  // The server explains conflicts in preference.language, so requests carry the UI language.
  function requestPreference() {
    return Object.assign({}, preference, { language: i18n.getLanguage() });
  }

  function readPreference() {
    try {
      const raw = sessionStorage.getItem(STORAGE_KEY_PREFERENCE);
      return raw ? JSON.parse(raw) : null;
    } catch (e) {
      return null;
    }
  }

  // ---- Controls -----------------------------------------------------------
  function weightsOf(pref) {
    const out = {};
    CRITERIA.forEach(([key]) => {
      const v = pref && pref.priorities && pref.priorities[key];
      // "in" check, not "||": weight 0 is a real value and must not fall back to medium.
      out[key] = v in WEIGHT ? WEIGHT[v] : 2;
    });
    return out;
  }

  function buildPrioritySliders() {
    const host = $("prioritySliders");
    host.textContent = "";
    CRITERIA.forEach(([key, labelKey]) => {
      const row = document.createElement("div");
      row.className = "slider-row";

      const lab = document.createElement("label");
      lab.className = "form-label";
      lab.htmlFor = "prio_" + key;
      lab.setAttribute("data-i18n", "scenario.criteria." + labelKey);
      lab.textContent = t("scenario.criteria." + labelKey);

      const input = document.createElement("input");
      input.type = "range";
      input.id = "prio_" + key;
      input.min = "0";
      input.max = "3";
      input.step = "1";
      input.dataset.key = key;
      input.value = String(baseWeights[key]);
      input.addEventListener("input", function () {
        touched.priorities.add(key);
        onChange();
      });

      const out = document.createElement("output");
      out.id = "prio_out_" + key;
      out.htmlFor = input.id;

      row.append(lab, input, out);
      host.appendChild(row);
    });
  }

  function currentWeights() {
    const w = {};
    CRITERIA.forEach(([key]) => { w[key] = Number($("prio_" + key).value); });
    return w;
  }

  // Shown value: the survey's exact value until the user moves the slider.
  function shownKm() { return touched.annual_km ? Number($("annualKm").value) : base.annual_km; }

  function setOutput(id, text) {
    $(id).textContent = text;
    const input = $(id.replace(/Out$/, ""));
    if (input) input.setAttribute("aria-valuetext", text);
  }

  function updateOutputs() {
    setOutput("annualKmOut", money.format(shownKm()) + " km");
    setOutput("fuelPriceOut", nf(touched.fuel_price_try ? Number($("fuelPrice").value) : base.fuel_price_try) + " TL/L");
    setOutput("electricityPriceOut", nf(touched.electricity_price_try ? Number($("electricityPrice").value) : base.electricity_price_try) + " TL/kWh");
    const w = currentWeights();
    const total = Object.values(w).reduce((a, b) => a + b, 0);
    CRITERIA.forEach(([key]) => {
      // All criteria "none": the engine falls back to equal weights, so show equal shares.
      const pct = total ? (w[key] / total) * 100 : 100 / CRITERIA.length;
      const text = t("scenario.priorityValue", { level: t("scenario.level." + LEVEL[w[key]]), n: w[key], pct: nf(pct) });
      $("prio_out_" + key).textContent = text;
      $("prio_" + key).setAttribute("aria-valuetext", text);
    });
  }

  function resetControls() {
    touched = { annual_km: false, fuel_price_try: false, electricity_price_try: false, priorities: new Set() };
    $("annualKm").value = String(base.annual_km);
    $("fuelPrice").value = String(base.fuel_price_try);
    $("electricityPrice").value = String(base.electricity_price_try);
    CRITERIA.forEach(([key]) => { $("prio_" + key).value = String(baseWeights[key]); });
    updateOutputs();
  }

  // ---- API ----------------------------------------------------------------
  function buildOverrides() {
    const o = {};
    if (touched.annual_km) o.annual_km = Number($("annualKm").value);
    if (touched.fuel_price_try) o.fuel_price_try = Number($("fuelPrice").value);
    if (touched.electricity_price_try) o.electricity_price_try = Number($("electricityPrice").value);
    if (touched.priorities.size) {
      o.priorities = {};
      touched.priorities.forEach((key) => { o.priorities[key] = LEVEL[Number($("prio_" + key).value)]; });
    }
    return o;
  }

  async function postJson(url, body, signal) {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: signal,
    });
    if (!res.ok) {
      const err = new Error("HTTP " + res.status);
      err.status = res.status;
      throw err;
    }
    return res.json();
  }

  // ---- Rendering ----------------------------------------------------------
  function makeBadge(kind, text, label) {
    const b = document.createElement("span");
    b.className = "badge badge-" + kind;
    b.textContent = text;
    if (label) b.setAttribute("aria-label", label);
    return b;
  }

  // AFTER list: how far the car moved compared with the base run.
  function afterState(item) {
    if (item.rank_change === null || item.rank_change === undefined) {
      return { cls: "is-new", badge: makeBadge("new", t("scenario.badge.new"), t("scenario.badge.newLabel")) };
    }
    if (item.rank_change > 0) {
      const p = { n: item.rank_change, base: item.base_rank };
      return { cls: "is-up", badge: makeBadge("up", t("scenario.badge.up", p), t("scenario.badge.upLabel", p)) };
    }
    if (item.rank_change < 0) {
      const p = { n: Math.abs(item.rank_change), base: item.base_rank };
      return { cls: "is-down", badge: makeBadge("down", t("scenario.badge.down", p), t("scenario.badge.downLabel", p)) };
    }
    return { cls: "", badge: makeBadge("same", t("scenario.badge.same"), t("scenario.badge.sameLabel")) };
  }

  // BEFORE list: where the same car stands now (or that it left the top 5).
  function beforeState(item, afterRanks) {
    if (!afterRanks) return { cls: "", badge: null };
    const now = afterRanks[item.vehicle_id];
    if (now === undefined) {
      return { cls: "is-out", badge: makeBadge("out", t("scenario.badge.out"), t("scenario.badge.outLabel")) };
    }
    if (now < item.rank) return { cls: "is-up", badge: makeBadge("up", t("scenario.badge.nowUp", { now: now }), t("scenario.badge.nowUpLabel", { now: now })) };
    if (now > item.rank) return { cls: "is-down", badge: makeBadge("down", t("scenario.badge.nowDown", { now: now }), t("scenario.badge.nowDownLabel", { now: now })) };
    return { cls: "", badge: makeBadge("same", t("scenario.badge.same"), t("scenario.badge.sameLabel")) };
  }

  function renderList(listEl, items, stateOf) {
    listEl.textContent = "";
    if (!items || !items.length) {
      const li = document.createElement("li");
      li.className = "rank-empty";
      li.textContent = t("scenario.list.empty");
      listEl.appendChild(li);
      return;
    }
    items.forEach((item) => {
      const li = document.createElement("li");
      li.className = "rank-item";
      const state = stateOf ? stateOf(item) : { cls: "", badge: null };
      if (state.cls) li.classList.add(state.cls);

      const no = document.createElement("span");
      no.className = "rank-no";
      no.textContent = item.rank + ".";

      const name = document.createElement("span");
      name.className = "rank-name";
      name.textContent = item.brand + " " + item.model;
      const meta = document.createElement("span");
      meta.className = "rank-meta";
      const parts = [item.variant, t("scenario.list.score", { score: nf(item.score) })];
      if (typeof item.estimated_annual_cost_try === "number") {
        parts.push(t("scenario.list.costPerYear", { cost: money.format(item.estimated_annual_cost_try) }));
      }
      meta.textContent = parts.join(" · ");
      name.appendChild(meta);

      li.append(no, name);
      if (state.badge) li.appendChild(state.badge);
      listEl.appendChild(li);
    });
  }

  // One sentence for screen readers and quick scanning.
  function shiftSummary(items) {
    const up = items.filter((i) => typeof i.rank_change === "number" && i.rank_change > 0).length;
    const down = items.filter((i) => typeof i.rank_change === "number" && i.rank_change < 0).length;
    const entered = items.filter((i) => i.rank_change === null || i.rank_change === undefined).length;
    const afterIds = {};
    items.forEach((i) => { afterIds[i.vehicle_id] = true; });
    const left = beforeItems.filter((b) => !afterIds[b.vehicle_id]).length;
    const parts = [];
    if (up) parts.push(t("scenario.summary.up", { n: up }));
    if (down) parts.push(t("scenario.summary.down", { n: down }));
    if (entered) parts.push(t("scenario.summary.entered", { n: entered }));
    if (left) parts.push(t("scenario.summary.left", { n: left }));
    return parts.length ? parts.join(", ") + "." : t("scenario.summary.unchanged");
  }

  function renderChart(items) {
    const host = $("costChart");
    host.textContent = "";
    const costs = (items || []).map((i) => (typeof i.estimated_annual_cost_try === "number" ? i.estimated_annual_cost_try : 0));
    const max = Math.max.apply(null, costs.concat([1]));
    (items || []).forEach((item, idx) => {
      const row = document.createElement("div");
      row.className = "cost-row";
      const name = document.createElement("span");
      name.className = "cost-name";
      name.textContent = item.rank + ". " + item.brand + " " + item.model;
      const track = document.createElement("div");
      track.className = "cost-track";
      const bar = document.createElement("div");
      bar.className = "cost-bar";
      bar.style.width = (costs[idx] / max) * 100 + "%";
      track.appendChild(bar);
      const value = document.createElement("span");
      value.className = "cost-value";
      value.textContent = costs[idx] ? money.format(costs[idx]) + " TL" : t("scenario.chart.noData");
      row.append(name, track, value);
      host.appendChild(row);
    });
    $("costChartCard").hidden = !(items && items.length);
  }

  function renderConflict(report) {
    afterItems = [];
    renderList($("beforeList"), beforeItems, null);
    renderList($("afterList"), [], null);
    renderChart([]);
    $("shiftSummary").textContent = "";
    updateBreakEvenPickers();
    const msgs = (report.suggestions || []).map((s) => s.message).filter(Boolean);
    showAlert([report.reason].concat(msgs).filter(Boolean).join(" "), "warning");
    alertSpec = null;
    conflictShown = true; // text comes from the server; it is fetched again on a language change
  }

  // Lists, chart and summary from the stored state (also used after a language change).
  function renderView() {
    const afterRanks = {};
    afterItems.forEach((i) => { afterRanks[i.vehicle_id] = i.rank; });
    renderList($("beforeList"), beforeItems, (item) => beforeState(item, afterRanks));
    renderList($("afterList"), afterItems, afterState);
    renderChart(afterItems);
    $("shiftSummary").textContent = shiftSummary(afterItems);
  }

  function renderAfter(data) {
    hideAlert();
    if (data.status === "conflict") {
      renderConflict(data);
      return;
    }
    afterItems = data.recommendations || [];
    renderView();
    updateBreakEvenPickers();
  }

  // ---- Break-even km (T53) -------------------------------------------------
  function vehicleLabel(item) { return item.rank + ". " + item.brand + " " + item.model + " (" + item.variant + ")"; }

  function updateBreakEvenPickers() {
    const card = $("breakEvenCard");
    const a = $("beA");
    const b = $("beB");
    if (afterItems.length < 2) {
      card.hidden = true;
      return;
    }
    const keepA = a.value;
    const keepB = b.value;
    [a, b].forEach((sel) => {
      sel.textContent = "";
      afterItems.forEach((item) => {
        const opt = document.createElement("option");
        opt.value = String(item.vehicle_id);
        opt.textContent = vehicleLabel(item);
        sel.appendChild(opt);
      });
    });
    const ids = afterItems.map((i) => String(i.vehicle_id));
    a.value = ids.indexOf(keepA) >= 0 ? keepA : ids[0];
    b.value = ids.indexOf(keepB) >= 0 && keepB !== a.value ? keepB : ids.find((id) => id !== a.value);
    card.hidden = false;
    loadBreakEven();
  }

  function breakEvenQuery() {
    const q = new URLSearchParams();
    q.set("vehicle_a", $("beA").value);
    q.set("vehicle_b", $("beB").value);
    const o = buildOverrides();
    if (o.annual_km !== undefined) q.set("annual_km", String(o.annual_km));
    if (o.fuel_price_try !== undefined) q.set("fuel_price_try", String(o.fuel_price_try));
    if (o.electricity_price_try !== undefined) q.set("electricity_price_try", String(o.electricity_price_try));
    return q.toString();
  }

  function addFact(list, term, value) {
    const dt = document.createElement("dt");
    dt.textContent = term;
    const dd = document.createElement("dd");
    dd.textContent = value;
    list.append(dt, dd);
  }

  function renderBreakEven(r) {
    lastBreakEven = r;
    const host = $("breakEvenResult");
    host.textContent = "";
    const head = document.createElement("p");
    head.className = "be-headline";
    const byId = {};
    byId[r.vehicle_a.id] = r.vehicle_a;
    byId[r.vehicle_b.id] = r.vehicle_b;
    const pricier = byId[r.pricier_vehicle_id];
    const pricierName = pricier ? pricier.brand + " " + pricier.model : "";

    if (r.status === "ok") {
      head.textContent = t("scenario.breakEven.ok", {
        pricier: pricierName,
        diff: money.format(r.price_difference_try),
        saving: nf2.format(r.saving_per_km_try),
        km: money.format(r.break_even_km),
        years: nf(r.break_even_years),
        annual: money.format(r.annual_km_used),
      });
    } else if (r.status === "never") {
      head.classList.add("is-never");
      head.textContent = t("scenario.breakEven.never", {
        pricier: pricierName,
        diff: money.format(r.price_difference_try),
      });
    } else if (r.status === "no_price_difference") {
      head.textContent = t("scenario.breakEven.samePrice");
    } else {
      head.textContent = t("scenario.breakEven.noData");
    }
    host.appendChild(head);

    const facts = document.createElement("dl");
    facts.className = "be-facts";
    [r.vehicle_a, r.vehicle_b].forEach((v) => {
      const cost = typeof v.energy_cost_per_km_try === "number" ? nf2.format(v.energy_cost_per_km_try) + " TL/km" : t("scenario.breakEven.factNoData");
      addFact(facts, v.brand + " " + v.model, money.format(v.price_try) + " TL · " + cost);
    });
    addFact(facts, t("scenario.breakEven.priceDifference"), money.format(r.price_difference_try) + " TL");
    host.appendChild(facts);
  }

  async function loadBreakEven() {
    const host = $("breakEvenResult");
    if ($("beA").value === $("beB").value) {
      lastBreakEven = null;
      host.textContent = t("scenario.breakEven.pickTwo");
      return;
    }
    if (beController) beController.abort();
    beController = new AbortController();
    const seq = ++beSeq;
    try {
      const res = await fetch("/api/scenarios/break-even?" + breakEvenQuery(), { signal: beController.signal });
      if (!res.ok) throw Object.assign(new Error("HTTP " + res.status), { status: res.status });
      const data = await res.json();
      if (seq !== beSeq) return;
      renderBreakEven(data);
    } catch (err) {
      if (err.name === "AbortError" || seq !== beSeq) return;
      lastBreakEven = null;
      host.textContent = t("scenario.error.breakEvenUnreachable", { message: err.message });
    }
  }

  // ---- Flow ---------------------------------------------------------------
  async function runScenario() {
    if (controller) controller.abort();
    controller = new AbortController();
    const seq = ++requestSeq;
    $("resultsRegion").setAttribute("aria-busy", "true");
    $("status").textContent = t("scenario.status.calculating");
    try {
      const data = await postJson("/api/scenarios", { preference: requestPreference(), overrides: buildOverrides() }, controller.signal);
      if (seq !== requestSeq) return; // a newer request superseded this one
      renderAfter(data);
      $("status").textContent = "";
    } catch (err) {
      if (err.name === "AbortError" || seq !== requestSeq) return;
      $("status").textContent = "";
      if (err.status === 422) {
        showAlertKey("scenario.error.invalidPreference", null, "danger");
      } else {
        showAlertKey("scenario.error.unreachable", null, "danger", runScenario);
      }
    } finally {
      if (seq === requestSeq) $("resultsRegion").setAttribute("aria-busy", "false");
    }
  }

  function onChange() {
    updateOutputs();
    clearTimeout(timer);
    timer = setTimeout(runScenario, DEBOUNCE_MS);
  }

  async function init() {
    await i18n.ready; // t() needs the dictionary before the first render
    preference = readPreference();
    if (!preference) {
      showAlertKey("scenario.error.needSurvey", null, "warning");
      setTimeout(function () { window.location.href = "survey.html"; }, 1800);
      return;
    }
    baseWeights = weightsOf(preference);

    // One call with empty overrides gives the "before" list AND the default km/prices.
    let first;
    try {
      first = await postJson("/api/scenarios", { preference: requestPreference(), overrides: {} });
    } catch (err) {
      if (err.status === 422) {
        showAlertKey("scenario.error.invalidPreference", null, "danger");
      } else {
        showAlertKey("scenario.error.unreachable", null, "danger", init);
      }
      return;
    }

    if (first.status === "conflict") {
      // No vehicle matches the survey answers, so there is nothing to re-rank.
      // Defaults are not available in this response; show the reasons and stop.
      renderConflict(first);
      return;
    }
    base = {
      annual_km: first.annual_km_used,
      fuel_price_try: first.fuel_price_try_used,
      electricity_price_try: first.electricity_price_try_used,
    };
    beforeItems = first.recommendations;

    buildPrioritySliders();
    $("annualKm").addEventListener("input", function () { touched.annual_km = true; onChange(); });
    $("fuelPrice").addEventListener("input", function () { touched.fuel_price_try = true; onChange(); });
    $("electricityPrice").addEventListener("input", function () { touched.electricity_price_try = true; onChange(); });
    $("btnReset").addEventListener("click", function () {
      resetControls();
      clearTimeout(timer);
      runScenario();
    });
    $("beA").addEventListener("change", loadBreakEven);
    $("beB").addEventListener("change", loadBreakEven);
    $("scenarioApp").hidden = false;
    resetControls();
    renderAfter(first);
  }

  // Language change: redraw everything JS wrote itself (data-i18n texts are handled by i18n.js).
  async function onLanguageChange() {
    if (base) {
      updateOutputs();
      renderView();
      if (lastBreakEven) renderBreakEven(lastBreakEven);
    }
    if (alertSpec) {
      showAlert(t(alertSpec.key, alertSpec.params), alertSpec.kind, alertSpec.retry);
    } else if (conflictShown && preference) {
      // The conflict text is written by the server in the requested language: ask again.
      try {
        const data = await postJson("/api/scenarios", { preference: requestPreference(), overrides: buildOverrides() });
        if (data.status === "conflict") renderConflict(data);
      } catch (err) { /* keep the text on screen */ }
    }
  }

  document.addEventListener("automatch:languagechange", onLanguageChange);
  init();
})();
