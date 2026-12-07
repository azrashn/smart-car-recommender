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
  const WEIGHT = { low: 1, medium: 2, high: 3 };
  const LEVEL = { 1: "low", 2: "medium", 3: "high" };
  const LEVEL_TR = { 1: "Düşük", 2: "Orta", 3: "Yüksek" };
  const CRITERIA = [
    ["fuel_economy", "Yakıt ekonomisi"],
    ["interior_space", "İç hacim"],
    ["performance", "Performans"],
    ["budget_fit", "Fiyat avantajı"],
    ["safety", "Güvenlik"],
  ];

  const $ = (id) => document.getElementById(id);
  const nf = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 1 });
  const money = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 0 });
  const nf2 = new Intl.NumberFormat("tr-TR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

  let preference = null;
  let baseWeights = {};
  let base = null; // { annual_km, fuel_price_try, electricity_price_try } as returned by the API
  let touched = { annual_km: false, fuel_price_try: false, electricity_price_try: false, priorities: new Set() };
  let timer = null;
  let controller = null;
  let requestSeq = 0;
  let beforeItems = []; // the "before" top 5 (base run), kept to mark who moved or dropped out
  let afterItems = [];
  let beController = null;
  let beSeq = 0;

  function showAlert(message, kind) {
    const box = $("scenarioAlert");
    box.className = "alert-box alert-" + (kind || "warning");
    box.textContent = message;
    box.hidden = false;
  }
  function hideAlert() { $("scenarioAlert").hidden = true; }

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
      out[key] = WEIGHT[v] || 2;
    });
    return out;
  }

  function buildPrioritySliders() {
    const host = $("prioritySliders");
    host.textContent = "";
    CRITERIA.forEach(([key, label]) => {
      const row = document.createElement("div");
      row.className = "slider-row";

      const lab = document.createElement("label");
      lab.className = "form-label";
      lab.htmlFor = "prio_" + key;
      lab.textContent = label;

      const input = document.createElement("input");
      input.type = "range";
      input.id = "prio_" + key;
      input.min = "1";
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
    setOutput("fuelPriceOut", nf.format(touched.fuel_price_try ? Number($("fuelPrice").value) : base.fuel_price_try) + " TL/L");
    setOutput("electricityPriceOut", nf.format(touched.electricity_price_try ? Number($("electricityPrice").value) : base.electricity_price_try) + " TL/kWh");
    const w = currentWeights();
    const total = Object.values(w).reduce((a, b) => a + b, 0);
    CRITERIA.forEach(([key]) => {
      const pct = total ? (w[key] / total) * 100 : 0;
      const text = LEVEL_TR[w[key]] + " (" + w[key] + ") · %" + nf.format(pct);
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
      return { cls: "is-new", badge: makeBadge("new", "yeni", "ilk 5'e girdi") };
    }
    if (item.rank_change > 0) {
      const t = "▲ " + item.rank_change + " (önce " + item.base_rank + ".)";
      return { cls: "is-up", badge: makeBadge("up", t, item.rank_change + " sıra yükseldi, önceki sıra " + item.base_rank) };
    }
    if (item.rank_change < 0) {
      const n = Math.abs(item.rank_change);
      const t = "▼ " + n + " (önce " + item.base_rank + ".)";
      return { cls: "is-down", badge: makeBadge("down", t, n + " sıra düştü, önceki sıra " + item.base_rank) };
    }
    return { cls: "", badge: makeBadge("same", "=", "sıra değişmedi") };
  }

  // BEFORE list: where the same car stands now (or that it left the top 5).
  function beforeState(item, afterRanks) {
    if (!afterRanks) return { cls: "", badge: null };
    const now = afterRanks[item.vehicle_id];
    if (now === undefined) {
      return { cls: "is-out", badge: makeBadge("out", "✕ ilk 5 dışında", "ilk 5'ten çıktı") };
    }
    if (now < item.rank) return { cls: "is-up", badge: makeBadge("up", "→ " + now + ".", "şimdi " + now + ". sırada, yükseldi") };
    if (now > item.rank) return { cls: "is-down", badge: makeBadge("down", "→ " + now + ".", "şimdi " + now + ". sırada, düştü") };
    return { cls: "", badge: makeBadge("same", "=", "sıra değişmedi") };
  }

  function renderList(listEl, items, stateOf) {
    listEl.textContent = "";
    if (!items || !items.length) {
      const li = document.createElement("li");
      li.className = "rank-empty";
      li.textContent = "Gösterilecek araç yok.";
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
      const parts = [item.variant, "skor " + nf.format(item.score)];
      if (typeof item.estimated_annual_cost_try === "number") {
        parts.push("≈ " + money.format(item.estimated_annual_cost_try) + " TL/yıl");
      }
      meta.textContent = parts.join(" · ");
      name.appendChild(meta);

      li.append(no, name);
      if (state.badge) li.appendChild(state.badge);
      listEl.appendChild(li);
    });
  }

  function plural(n, one) { return n + " " + one; }

  // One sentence for screen readers and quick scanning.
  function shiftSummary(items) {
    const up = items.filter((i) => typeof i.rank_change === "number" && i.rank_change > 0).length;
    const down = items.filter((i) => typeof i.rank_change === "number" && i.rank_change < 0).length;
    const entered = items.filter((i) => i.rank_change === null || i.rank_change === undefined).length;
    const afterIds = {};
    items.forEach((i) => { afterIds[i.vehicle_id] = true; });
    const left = beforeItems.filter((b) => !afterIds[b.vehicle_id]).length;
    const parts = [];
    if (up) parts.push(plural(up, "araç yükseldi"));
    if (down) parts.push(plural(down, "araç düştü"));
    if (entered) parts.push(plural(entered, "araç ilk 5'e girdi"));
    if (left) parts.push(plural(left, "araç ilk 5'ten çıktı"));
    return parts.length ? parts.join(", ") + "." : "Sıralama değişmedi.";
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
      value.textContent = costs[idx] ? money.format(costs[idx]) + " TL" : "tüketim verisi yok";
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
  }

  function renderAfter(data) {
    hideAlert();
    if (data.status === "conflict") {
      renderConflict(data);
      return;
    }
    afterItems = data.recommendations || [];
    const afterRanks = {};
    afterItems.forEach((i) => { afterRanks[i.vehicle_id] = i.rank; });
    renderList($("beforeList"), beforeItems, (item) => beforeState(item, afterRanks));
    renderList($("afterList"), afterItems, afterState);
    renderChart(afterItems);
    $("shiftSummary").textContent = shiftSummary(afterItems);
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
      head.textContent =
        pricierName + " " + money.format(r.price_difference_try) + " TL daha pahalı ama km başına " +
        nf2.format(r.saving_per_km_try) + " TL enerji tasarrufu sağlıyor. Fark yaklaşık " +
        money.format(r.break_even_km) + " km sonra kapanır (≈ " + nf.format(r.break_even_years) +
        " yıl, yılda " + money.format(r.annual_km_used) + " km).";
    } else if (r.status === "never") {
      head.classList.add("is-never");
      head.textContent =
        "Kapanmaz: " + pricierName + " " + money.format(r.price_difference_try) +
        " TL daha pahalı ve enerji maliyetinde tasarruf sağlamıyor.";
    } else if (r.status === "no_price_difference") {
      head.textContent = "İki aracın fiyatı aynı, kapatılacak bir fark yok.";
    } else {
      head.textContent = "Tüketim verisi olmayan araç için hesap yapılamıyor. Değer tahmin edilmez.";
    }
    host.appendChild(head);

    const facts = document.createElement("dl");
    facts.className = "be-facts";
    [r.vehicle_a, r.vehicle_b].forEach((v) => {
      const cost = typeof v.energy_cost_per_km_try === "number" ? nf2.format(v.energy_cost_per_km_try) + " TL/km" : "veri yok";
      addFact(facts, v.brand + " " + v.model, money.format(v.price_try) + " TL · " + cost);
    });
    addFact(facts, "Fiyat farkı", money.format(r.price_difference_try) + " TL");
    host.appendChild(facts);
  }

  async function loadBreakEven() {
    const host = $("breakEvenResult");
    if ($("beA").value === $("beB").value) {
      host.textContent = "Karşılaştırmak için iki farklı araç seçin.";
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
      host.textContent = "Başa baş hesabına ulaşılamadı (" + err.message + ").";
    }
  }

  // ---- Flow ---------------------------------------------------------------
  async function runScenario() {
    if (controller) controller.abort();
    controller = new AbortController();
    const seq = ++requestSeq;
    $("resultsRegion").setAttribute("aria-busy", "true");
    $("status").textContent = "Hesaplanıyor…";
    try {
      const data = await postJson("/api/scenarios", { preference: preference, overrides: buildOverrides() }, controller.signal);
      if (seq !== requestSeq) return; // a newer request superseded this one
      renderAfter(data);
      $("status").textContent = "";
    } catch (err) {
      if (err.name === "AbortError" || seq !== requestSeq) return;
      $("status").textContent = "";
      if (err.status === 422) {
        showAlert("Tercihleriniz doğrulanamadı. Lütfen anketi yeniden doldurun.", "danger");
      } else {
        showAlert("Senaryo servisine ulaşılamadı (" + err.message + "). Daha sonra tekrar deneyin.", "danger");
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
    preference = readPreference();
    if (!preference) {
      showAlert("Önce anket yapın. Anket sayfasına yönlendiriliyorsunuz…", "warning");
      setTimeout(function () { window.location.href = "survey.html"; }, 1800);
      return;
    }
    baseWeights = weightsOf(preference);

    // One call with empty overrides gives the "before" list AND the default km/prices.
    let first;
    try {
      first = await postJson("/api/scenarios", { preference: preference, overrides: {} });
    } catch (err) {
      showAlert(
        err.status === 422
          ? "Tercihleriniz doğrulanamadı. Lütfen anketi yeniden doldurun."
          : "Senaryo servisine ulaşılamadı (" + err.message + "). Daha sonra tekrar deneyin.",
        "danger"
      );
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

  document.addEventListener("DOMContentLoaded", init);
})();
