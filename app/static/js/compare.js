/* AutoMatch - Compare page (T45): GET /api/compare, table, charts, highlights.
 * API text only via textContent; missing values show "veri yok", never 0.
 * Texts come from i18n.js; the view is redrawn on "automatch:languagechange". */
(function () {
  "use strict";

  var API_COMPARE = "/api/compare";
  var MIN_IDS = 2;
  var MAX_IDS = 3;
  var BEST_FIELDS = {
    price_try: true, annual_cost_try: true, power_hp: true,
    trunk_l: true, seats: true, euro_ncap_stars: true
  };
  var ENUMS = {
    fuel: { petrol: "Benzin", diesel: "Dizel", hybrid: "Hibrit", electric: "Elektrik" },
    body: { hatchback: "Hatchback", sedan: "Sedan", suv: "SUV", wagon: "Station wagon", mpv: "MPV" },
    transmission: { manual: "Manuel", automatic: "Otomatik" }
  };
  var views = {};
  var charts = { cost: null, price: null };
  var currentIds = null;
  var lastData = null;

  function byId(id) { return document.getElementById(id); }
  function isNumber(v) { return typeof v === "number" && isFinite(v); }
  function getLang() { return window.AutoMatchI18n.getLanguage(); }
  function getLocale() { return getLang() === "en" ? "en-US" : "tr-TR"; }

  function t(key, fallback, params) {
    var text = window.AutoMatchI18n.t(key, params);
    if (text !== key) return text;
    return String(fallback).replace(/\{(\w+)\}/g, function (match, name) {
      return params && Object.prototype.hasOwnProperty.call(params, name) ? String(params[name]) : match;
    });
  }

  function el(tag, className, text, i18nKey, params) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    if (i18nKey) node.setAttribute("data-i18n", i18nKey);
    if (params) node.setAttribute("data-i18n-params", JSON.stringify(params));
    return node;
  }

  function noData() { return el("span", "compare-no-data", t("compare.noData", "veri yok"), "compare.noData"); }

  function formatNumber(v, digits) {
    return new Intl.NumberFormat(getLocale(), { maximumFractionDigits: digits || 0 }).format(v);
  }

  function formatMoney(v, digits) {
    var maxDigits = digits || 0;
    return new Intl.NumberFormat(getLocale(), {
      style: "currency", currency: "TRY", minimumFractionDigits: maxDigits, maximumFractionDigits: maxDigits
    }).format(v);
  }

  function formatDate(iso) {
    if (typeof iso !== "string" || !iso.trim()) return "";
    var date = new Date(iso + "T00:00:00");
    return isNaN(date.getTime()) ? iso : date.toLocaleDateString(getLocale());
  }

  function parseIds(raw) {
    if (typeof raw !== "string" || !raw.trim()) return null;
    var parts = raw.split(",");
    var seen = {};
    var ids = [];
    for (var i = 0; i < parts.length; i += 1) {
      var item = parts[i].trim();
      if (!/^\d+$/.test(item)) return null;
      var value = Number(item);
      if (value < 1 || seen[value]) return null;
      seen[value] = true;
      ids.push(value);
    }
    return ids.length >= MIN_IDS && ids.length <= MAX_IDS ? ids : null;
  }

  function loadVehicleOptions(ids) {
    // TODO(T05): replace fallback with GET /api/vehicles and populate 2 required + 1 optional selects.
    var input = byId("compareIdsInput");
    if (input) input.value = ids ? ids.join(",") : "";
  }

  function showView(name) {
    Object.keys(views).forEach(function (key) { views[key].hidden = key !== name; });
  }

  async function fetchComparison(ids) {
    var response = await fetch(API_COMPARE + "?ids=" + ids.join(","), {
      headers: { Accept: "application/json" }
    });
    if (!response.ok) {
      var err = new Error("HTTP " + response.status);
      err.status = response.status;
      throw err;
    }
    return response.json();
  }

  function enumLabel(group, value) {
    if (value === null || value === undefined || value === "") return noData();
    var map = ENUMS[group];
    if (map && Object.prototype.hasOwnProperty.call(map, value)) {
      return el("span", null, map[value], "compare." + group + "." + value);
    }
    return el("span", null, value);
  }

  function safeLink(url, i18nKey, fallback) {
    if (typeof url !== "string" || !url.trim()) return null;
    try {
      var parsed = new URL(url);
      if (parsed.protocol !== "http:" && parsed.protocol !== "https:") return null;
      var link = el("a", null, t(i18nKey, fallback), i18nKey);
      link.href = parsed.href;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      return link;
    } catch (e) {
      return null;
    }
  }

  function renderPrice(v) {
    if (!isNumber(v.price_try)) return noData();
    var frag = document.createDocumentFragment();
    frag.appendChild(el("span", null, formatMoney(v.price_try)));
    if (v.price_checked_at) {
      var params = { date: formatDate(v.price_checked_at) };
      frag.appendChild(el("span", "compare-note",
        t("compare.priceNote", "Örnek fiyat, {date} tarihinde kontrol edildi", params),
        "compare.priceNote", params));
    }
    return frag;
  }

  function renderConsumption(v) {
    if (isNumber(v.consumption_kwh_100km)) return el("span", null, formatNumber(v.consumption_kwh_100km, 1) + " kWh/100 km");
    if (isNumber(v.consumption_l_100km)) return el("span", null, formatNumber(v.consumption_l_100km, 1) + " L/100 km");
    return noData();
  }

  function renderSources(v) {
    var spec = safeLink(v.spec_source_url, "compare.sources.spec", "Teknik özellikler");
    var price = safeLink(v.price_source_url, "compare.sources.price", "Fiyat listesi");
    if (!spec && !price) return noData();
    var wrap = el("div", "compare-sources");
    if (spec) wrap.appendChild(spec);
    if (price) wrap.appendChild(price);
    return wrap;
  }

  var ROWS = [
    ["year", "compare.rows.year", "Yıl", function (v) { return isNumber(v.year) ? el("span", null, String(v.year)) : noData(); }],
    ["body_type", "compare.rows.bodyType", "Kasa tipi", function (v) { return enumLabel("body", v.body_type); }],
    ["fuel_type", "compare.rows.fuelType", "Yakıt tipi", function (v) { return enumLabel("fuel", v.fuel_type); }],
    ["transmission", "compare.rows.transmission", "Vites", function (v) { return enumLabel("transmission", v.transmission); }],
    ["price_try", "compare.rows.price", "Fiyat", renderPrice],
    ["annual_cost_try", "compare.rows.annualCost", "Yıllık enerji maliyeti", function (v) { return isNumber(v.annual_cost_try) ? el("span", null, formatMoney(v.annual_cost_try)) : noData(); }],
    ["consumption", "compare.rows.consumption", "Tüketim", renderConsumption],
    ["power_hp", "compare.rows.power", "Güç (hp)", function (v) { return isNumber(v.power_hp) ? el("span", null, formatNumber(v.power_hp) + " hp") : noData(); }],
    ["seats", "compare.rows.seats", "Koltuk", function (v) { return isNumber(v.seats) ? el("span", null, formatNumber(v.seats)) : noData(); }],
    ["trunk_l", "compare.rows.trunk", "Bagaj (L)", function (v) { return isNumber(v.trunk_l) ? el("span", null, formatNumber(v.trunk_l) + " L") : noData(); }],
    ["euro_ncap_stars", "compare.rows.ncap", "Euro NCAP yıldızı", function (v) { return isNumber(v.euro_ncap_stars) ? el("span", null, formatNumber(v.euro_ncap_stars) + " / 5") : noData(); }],
    ["sources", "compare.rows.sources", "Kaynaklar", renderSources]
  ];

  // Rows are grouped under section headings; a heading is inserted before the first row of each group.
  var GROUP_STARTS = {
    year: ["compare.groups.general", "Genel"],
    price_try: ["compare.groups.price", "Fiyat ve maliyet"],
    consumption: ["compare.groups.tech", "Teknik özellikler"],
    sources: ["compare.groups.sources", "Kaynaklar"]
  };

  function markBest(cell, data, field, vehicleId) {
    var winners = BEST_FIELDS[field] && data.differences ? data.differences[field] : null;
    if (!Array.isArray(winners) || winners.indexOf(vehicleId) === -1) return;
    cell.classList.add("is-best");
    cell.append(" ", el("span", "best-badge", t("compare.best", "En iyi"), "compare.best"));
  }

  function renderTable(data) {
    var head = byId("compareHead");
    var body = byId("compareBody");
    var headerRow = el("tr");
    var featureTh = el("th", null, t("compare.table.feature", "Özellik"), "compare.table.feature");
    featureTh.scope = "col";
    headerRow.appendChild(featureTh);

    data.vehicles.forEach(function (v) {
      var th = el("th");
      th.scope = "col";
      th.append(el("strong", null, v.brand + " " + v.model));
      if (v.variant) th.append(el("span", "compare-variant", v.variant));
      headerRow.appendChild(th);
    });
    head.replaceChildren(headerRow);

    var frag = document.createDocumentFragment();
    ROWS.forEach(function (rowSpec) {
      var group = GROUP_STARTS[rowSpec[0]];
      if (group) {
        var groupRow = el("tr", "compare-group");
        var groupTh = el("th", null, t(group[0], group[1]), group[0]);
        groupTh.scope = "colgroup";
        groupTh.colSpan = data.vehicles.length + 1;
        groupRow.appendChild(groupTh);
        frag.appendChild(groupRow);
      }
      var tr = el("tr");
      var th = el("th", null, t(rowSpec[1], rowSpec[2]), rowSpec[1]);
      th.scope = "row";
      tr.appendChild(th);
      data.vehicles.forEach(function (v) {
        var td = el("td");
        td.appendChild(rowSpec[3](v));
        markBest(td, data, rowSpec[0], v.id);
        tr.appendChild(td);
      });
      frag.appendChild(tr);
    });
    body.replaceChildren(frag);
  }

  function destroyCharts() {
    ["cost", "price"].forEach(function (key) {
      if (charts[key]) { charts[key].destroy(); charts[key] = null; }
    });
  }

  function drawBar(chartKey, canvasId, missingId, field, titleKey, titleFallback, ariaKey, ariaFallback, vehicles) {
    var canvas = byId(canvasId);
    var missingList = byId(missingId);
    var labels = [];
    var values = [];
    var missingItems = [];

    canvas.setAttribute("aria-label", t(ariaKey, ariaFallback));
    vehicles.forEach(function (v) {
      var name = v.brand + " " + v.model;
      if (isNumber(v[field])) {
        labels.push(name);
        values.push(v[field]);
      } else {
        missingItems.push(name);
      }
    });

    missingList.replaceChildren();
    missingItems.forEach(function (name) {
      var params = { vehicle: name };
      missingList.appendChild(el("li", null, t("compare.charts.missing", "{vehicle}: veri yok", params), "compare.charts.missing", params));
    });
    missingList.hidden = missingItems.length === 0;
    if (!values.length) return;

    charts[chartKey] = new window.Chart(canvas, {
      type: "bar",
      data: { labels: labels, datasets: [{ data: values, backgroundColor: "#0b6670", borderRadius: 6 }] },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          title: { display: true, text: t(titleKey, titleFallback) },
          tooltip: { callbacks: { label: function (ctx) { return formatMoney(ctx.parsed.y); } } }
        },
        scales: {
          x: { title: { display: true, text: t("compare.charts.axisVehicle", "Araç") } },
          y: {
            beginAtZero: true,
            title: { display: true, text: t("compare.charts.axisTry", "TL") },
            ticks: { callback: function (v) { return formatMoney(Number(v)); } }
          }
        }
      }
    });
  }

  function renderCharts(data) {
    var section = byId("compareCharts");
    destroyCharts();
    if (typeof window.Chart !== "function") {
      section.hidden = true;
      return;
    }
    section.hidden = false;
    drawBar("cost", "costChart", "costChartMissing", "annual_cost_try",
      "compare.charts.costTitle", "Yıllık enerji maliyeti (TRY)",
      "compare.charts.costAria", "Araçların yıllık enerji maliyetini gösteren çubuk grafik", data.vehicles);
    drawBar("price", "priceChart", "priceChartMissing", "price_try",
      "compare.charts.priceTitle", "Fiyat (TRY)",
      "compare.charts.priceAria", "Araçların fiyatını gösteren çubuk grafik", data.vehicles);
  }

  function renderAssumptions(a) {
    var list = byId("assumptionsList");
    var items = [];
    if (a) {
      if (isNumber(a.annual_km)) {
        var kmParams = { km: formatNumber(a.annual_km) };
        items.push(el("li", null, t("compare.assumptions.annualKm", "Yıllık mesafe: {km} km", kmParams), "compare.assumptions.annualKm", kmParams));
      }
      [
        ["petrol_price_try", "compare.assumptions.petrol", "Benzin fiyatı: {price}/L"],
        ["diesel_price_try", "compare.assumptions.diesel", "Dizel fiyatı: {price}/L"],
        ["electricity_price_try", "compare.assumptions.electricity", "Elektrik fiyatı: {price}/kWh"]
      ].forEach(function (spec) {
        var p = { price: isNumber(a[spec[0]]) ? formatMoney(a[spec[0]], 2) : t("compare.noData", "veri yok") };
        items.push(el("li", null, t(spec[1], spec[2], p), spec[1], p));
      });
      if (a.prices_checked_at) {
        var dp = { date: formatDate(a.prices_checked_at) };
        items.push(el("li", null, t("compare.assumptions.checked", "Yakıt ve elektrik birim fiyatları örnek değerdir, {date} tarihinde kontrol edildi.", dp), "compare.assumptions.checked", dp));
      }
    }
    items.push(el("li", null, t("compare.assumptions.hybrid", "Hibrit araçların maliyeti benzin fiyatıyla hesaplanır."), "compare.assumptions.hybrid"));
    list.replaceChildren.apply(list, items);
  }

  function setErrorMessage(status) {
    var node = byId("compareErrorText");
    var isNotFound = status === 404;
    var key = isNotFound ? "compare.notFound" : "compare.error";
    var fallback = isNotFound ? "Seçilen araçlardan bazıları bulunamadı." : "Karşılaştırma alınamadı. Lütfen tekrar deneyin.";
    node.setAttribute("data-i18n", key);
    node.textContent = t(key, fallback);
  }

  function renderAll(data) {
    renderTable(data);
    renderCharts(data);
    renderAssumptions(data.assumptions);
  }

  async function load(ids) {
    currentIds = ids;
    lastData = null;
    if (!ids) {
      destroyCharts();
      showView("empty");
      return;
    }
    showView("loading");
    try {
      var data = await fetchComparison(ids);
      if (!data || !Array.isArray(data.vehicles)) throw new Error("Invalid comparison payload");
      renderAll(data);
      lastData = data;
      showView("success");
    } catch (err) {
      destroyCharts();
      console.warn("AutoMatch: comparison could not be loaded.", err);
      setErrorMessage(err && err.status);
      showView("error");
    }
  }

  function syncSubmitButton() {
    var input = byId("compareIdsInput");
    byId("compareSubmit").disabled = parseIds(input.value) === null;
  }

  function init() {
    views = {
      loading: byId("compareLoading"), error: byId("compareError"),
      empty: byId("compareEmpty"), success: byId("compareSuccess")
    };
    var input = byId("compareIdsInput");
    var form = byId("compareForm");
    input.addEventListener("input", syncSubmitButton);
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      var ids = parseIds(input.value);
      if (!ids) return;
      window.history.replaceState(null, "", "?ids=" + ids.join(","));
      load(ids);
    });
    byId("compareRetry").addEventListener("click", function () { load(currentIds); });

    var rawIds = new URLSearchParams(window.location.search).get("ids");
    var initialIds = parseIds(rawIds);
    loadVehicleOptions(initialIds);
    syncSubmitButton();
    document.addEventListener("automatch:languagechange", function () {
      if (lastData) renderAll(lastData);
    });
    window.AutoMatchI18n.ready.then(function () { load(initialIds); });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
