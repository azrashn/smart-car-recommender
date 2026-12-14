/* AutoMatch - Catalogue page (T06): GET /api/vehicles (filters + paging) and
 * GET /api/vehicles/{id} (detail with sources and price check date).
 * API text only via textContent; missing values show "veri yok", never 0 (NFR-04).
 * Filters live in the URL (?fuel_type=...&page=2&id=7), so a view can be shared.
 * Texts carry data-i18n keys; i18n.js (loaded before this file) translates them,
 * also for cards drawn later. Numbers and dates follow <html lang>, so the list
 * and an open detail are redrawn on "automatch:languagechange" (docs/i18n.md). */
(function () {
  "use strict";

  var API_VEHICLES = "/api/vehicles";
  var PAGE_SIZE = 12;
  var BRAND_SCAN_LIMIT = 100; // API maximum; the catalogue is far smaller.
  var FILTERS = ["brand", "fuel_type", "body_type", "transmission", "min_price", "max_price"];
  var BRAND_MAX_LENGTH = 50; // same limit as GET /api/vehicles?brand=

  var LABELS = {
    fuel_type: {
      petrol: ["catalog.fuel.petrol", "Benzin"], diesel: ["catalog.fuel.diesel", "Dizel"],
      hybrid: ["catalog.fuel.hybrid", "Hibrit"], electric: ["catalog.fuel.electric", "Elektrik"]
    },
    body_type: {
      hatchback: ["catalog.body.hatchback", "Hatchback"], sedan: ["catalog.body.sedan", "Sedan"],
      suv: ["catalog.body.suv", "SUV"], wagon: ["catalog.body.wagon", "Station wagon"],
      mpv: ["catalog.body.mpv", "MPV"]
    },
    transmission: {
      manual: ["catalog.transmission.manual", "Manuel"],
      automatic: ["catalog.transmission.automatic", "Otomatik"]
    }
  };

  var state = { filters: {}, page: 1, total: 0 };
  var lastFocus = null;
  var detailId = null; // vehicle shown in the dialog, redrawn on a language change

  // ---------------------------------------------------------------- helpers
  function byId(id) { return document.getElementById(id); }
  function isNumber(value) { return typeof value === "number" && isFinite(value); }
  function hasText(value) { return typeof value === "string" && value.trim() !== ""; }
  // Digits only: no sign, no decimal point, no exponent ("1e3"), as the API expects.
  function isWholeNumber(value) { return typeof value === "string" && /^[0-9]+$/.test(value.trim()); }

  function locale() {
    var lang = (document.documentElement.lang || "tr").slice(0, 2).toLowerCase();
    return lang === "en" ? "en-US" : "tr-TR";
  }

  function formatNumber(value, digits) {
    return value.toLocaleString(locale(), { maximumFractionDigits: digits || 0 });
  }

  // "2026-11-19" -> local date without a timezone shift.
  function formatDate(isoDate) {
    var parts = hasText(isoDate) ? isoDate.split("-").map(Number) : [];
    if (parts.length !== 3 || parts.some(function (n) { return !isFinite(n); })) return null;
    return new Date(parts[0], parts[1] - 1, parts[2]).toLocaleDateString(locale(), {
      day: "numeric", month: "long", year: "numeric"
    });
  }

  function el(tag, className, text, i18nKey) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    if (i18nKey) node.setAttribute("data-i18n", i18nKey);
    return node;
  }

  function noData() { return el("span", "catalog-no-data", "veri yok", "catalog.noData"); }

  function label(field, value) {
    var entry = LABELS[field] && LABELS[field][value];
    return entry ? el("span", null, entry[1], entry[0]) : el("span", null, value);
  }

  function withUnit(value, unit, digits) {
    return isNumber(value) ? el("span", null, formatNumber(value, digits) + " " + unit) : noData();
  }

  function price(value) {
    return isNumber(value) ? el("span", null, formatNumber(value) + " TL") : noData();
  }

  // Electric cars use kWh/100 km, everything else L/100 km.
  function consumption(vehicle) {
    if (vehicle.fuel_type === "electric") return withUnit(vehicle.consumption_kwh_100km, "kWh/100 km", 1);
    return withUnit(vehicle.consumption_l_100km, "L/100 km", 1);
  }

  function ncap(stars) {
    if (!isNumber(stars)) return noData();
    return el("span", null, stars + " / 5", null);
  }

  function safeUrl(value) {
    if (!hasText(value)) return null;
    try {
      var url = new URL(value);
      return url.protocol === "https:" || url.protocol === "http:" ? url.href : null;
    } catch (e) { return null; }
  }

  function vehicleTitle(vehicle) { return vehicle.brand + " " + vehicle.model; }

  function specList(rows) {
    var list = el("dl", "catalog-specs");
    rows.forEach(function (row) {
      list.append(el("dt", null, row[1], row[0]));
      var value = el("dd");
      value.appendChild(row[2]);
      list.appendChild(value);
    });
    return list;
  }

  // ------------------------------------------------------------------ API
  async function getJson(url) {
    var response = await fetch(url, { headers: { Accept: "application/json" } });
    if (!response.ok) {
      var error = new Error("HTTP " + response.status);
      error.status = response.status;
      throw error;
    }
    return response.json();
  }

  function listUrl(filters, page) {
    var params = new URLSearchParams();
    FILTERS.forEach(function (name) { if (hasText(filters[name])) params.set(name, filters[name]); });
    params.set("limit", String(PAGE_SIZE));
    params.set("offset", String((page - 1) * PAGE_SIZE));
    return API_VEHICLES + "?" + params.toString();
  }

  // ------------------------------------------------------------- URL state
  // Drops URL values the API would reject with 422, so a broken link still shows the list.
  function cleanFilters(raw) {
    var filters = {};
    ["fuel_type", "body_type", "transmission"].forEach(function (name) {
      if (hasText(raw[name]) && Object.prototype.hasOwnProperty.call(LABELS[name], raw[name])) filters[name] = raw[name];
    });
    if (hasText(raw.brand) && raw.brand.trim().length <= BRAND_MAX_LENGTH) filters.brand = raw.brand.trim();
    if (isWholeNumber(raw.min_price)) filters.min_price = String(Number(raw.min_price));
    if (isWholeNumber(raw.max_price) && Number(raw.max_price) >= 1) filters.max_price = String(Number(raw.max_price));
    if (filters.min_price && filters.max_price && Number(filters.min_price) > Number(filters.max_price)) {
      delete filters.min_price;
      delete filters.max_price;
    }
    return filters;
  }

  function readUrlState() {
    var params = new URLSearchParams(window.location.search);
    var raw = {};
    FILTERS.forEach(function (name) { if (hasText(params.get(name))) raw[name] = params.get(name); });
    var filters = cleanFilters(raw);
    var page = parseInt(params.get("page"), 10);
    var id = parseInt(params.get("id"), 10);
    return { filters: filters, page: page >= 1 ? page : 1, id: id >= 1 ? id : null };
  }

  function writeUrlState(vehicleId) {
    var params = new URLSearchParams();
    FILTERS.forEach(function (name) { if (hasText(state.filters[name])) params.set(name, state.filters[name]); });
    if (state.page > 1) params.set("page", String(state.page));
    if (vehicleId) params.set("id", String(vehicleId));
    var query = params.toString();
    window.history.replaceState(null, "", window.location.pathname + (query ? "?" + query : ""));
  }

  // ---------------------------------------------------------------- filters
  function formFilters() {
    var form = byId("filterForm");
    var filters = {};
    FILTERS.forEach(function (name) {
      var value = form.elements[name].value.trim();
      if (value !== "") filters[name] = value;
    });
    return filters;
  }

  function fillForm(filters) {
    var form = byId("filterForm");
    FILTERS.forEach(function (name) { form.elements[name].value = filters[name] || ""; });
  }

  var PRICE_ERRORS = {
    invalid: ["catalog.filters.priceInvalid", "Fiyat pozitif bir tam sayı olmalıdır."],
    range: ["catalog.filters.priceError", "En az fiyat, en çok fiyattan büyük olamaz."]
  };

  // Returns null when the price filters can be sent, otherwise a PRICE_ERRORS key.
  function priceProblem(filters) {
    var min = filters.min_price;
    var max = filters.max_price;
    if (hasText(min) && !isWholeNumber(min)) return "invalid";
    if (hasText(max) && (!isWholeNumber(max) || Number(max) < 1)) return "invalid";
    if (hasText(min) && hasText(max) && Number(min) > Number(max)) return "range";
    return null;
  }

  function priceRangeValid(filters) {
    var problem = priceProblem(filters);
    var message = byId("priceError");
    if (problem) {
      // Text and key change together; i18n.js sees the data-i18n change and translates it.
      message.textContent = PRICE_ERRORS[problem][1];
      message.setAttribute("data-i18n", PRICE_ERRORS[problem][0]);
    }
    message.hidden = !problem;
    byId("filterMinPrice").classList.toggle("has-error", Boolean(problem));
    byId("filterMaxPrice").classList.toggle("has-error", Boolean(problem));
    return !problem;
  }

  async function loadBrands(selected) {
    var select = byId("filterBrand");
    try {
      var data = await getJson(API_VEHICLES + "?limit=" + BRAND_SCAN_LIMIT);
      var brands = Array.from(new Set(data.items.map(function (v) { return v.brand; })))
        .filter(hasText)
        .sort(function (a, b) { return a.localeCompare(b, locale()); });
      brands.forEach(function (brand) {
        var option = el("option", null, brand);
        option.value = brand;
        select.appendChild(option);
      });
    } catch (e) {
      // Brand list is a convenience; the other filters still work without it.
    }
    select.value = brandOption(select, selected);
  }

  // Keeps the dropdown in step with an active brand filter from the URL.
  // The API matches brands case-insensitively, so "?brand=toyota" selects "Toyota";
  // an unknown brand gets its own option, so the user sees it and can clear it.
  function brandOption(select, selected) {
    if (!hasText(selected)) return "";
    var wanted = selected.toLowerCase();
    var match = Array.from(select.options).find(function (option) {
      return option.value !== "" && option.value.toLowerCase() === wanted;
    });
    if (match) {
      state.filters.brand = match.value;
      return match.value;
    }
    var extra = el("option", null, selected);
    extra.value = selected;
    select.appendChild(extra);
    return selected;
  }

  // -------------------------------------------------------------- list view
  function setStatus(text, i18nKey) {
    var status = byId("catalogStatus");
    status.textContent = text;
    if (i18nKey) status.setAttribute("data-i18n", i18nKey); else status.removeAttribute("data-i18n");
  }

  function vehicleCard(vehicle) {
    var item = el("li");
    var card = el("article", "card catalog-card");
    var titleId = "vehicle-" + vehicle.id + "-title";
    var title = el("h2", "catalog-card-title", vehicleTitle(vehicle));
    title.id = titleId;
    card.setAttribute("aria-labelledby", titleId);

    var tags = el("ul", "catalog-tags");
    ["body_type", "fuel_type", "transmission"].forEach(function (field) {
      var tag = el("li", "catalog-tag");
      tag.appendChild(label(field, vehicle[field]));
      tags.appendChild(tag);
    });

    var priceLabel = el("p", "catalog-price-label");
    priceLabel.append(el("span", null, "örnek fiyat", "catalog.samplePrice"));
    var checked = formatDate(vehicle.price_checked_at);
    if (checked) priceLabel.append(" · ", el("span", null, "kontrol:", "catalog.checkedShort"), " " + checked);

    var priceValue = el("p", "catalog-price-value");
    priceValue.appendChild(price(vehicle.price_try));

    var specs = specList([
      ["catalog.spec.consumption", "Tüketim (WLTP)", consumption(vehicle)],
      ["catalog.spec.seats", "Koltuk", isNumber(vehicle.seats) ? el("span", null, vehicle.seats) : noData()],
      ["catalog.spec.power", "Güç", withUnit(vehicle.power_hp, "HP")]
    ]);
    specs.classList.add("catalog-card-specs");

    var button = el("button", "btn btn-secondary", "Detaylar ve kaynaklar", "catalog.detail.open");
    button.type = "button";
    button.setAttribute("aria-describedby", titleId);
    button.addEventListener("click", function () { openDetail(vehicle.id, button); });

    card.append(silhouette(vehicle), title,
      el("p", "catalog-card-variant", vehicle.variant + " · " + vehicle.year),
      tags, priceValue, priceLabel, specs, button);
    item.appendChild(card);
    return item;
  }

  // Simple local silhouettes per body type (no photos, no external requests). Decorative only.
  var SIL_ROOFS = {
    hatchback: "M14 60 L18 48 L42 44 L58 24 L100 24 L118 42 L142 46 L150 60 Z",
    sedan: "M10 60 L16 48 L46 44 L66 26 L108 26 L126 44 L150 48 L152 60 Z",
    suv: "M10 60 L12 40 L36 38 L50 18 L112 18 L132 38 L152 42 L154 60 Z",
    wagon: "M10 60 L14 48 L40 44 L58 24 L124 24 L144 44 L154 48 L154 60 Z",
    mpv: "M10 60 L12 44 L36 40 L48 16 L120 16 L136 40 L154 46 L154 60 Z"
  };

  // Optional licensed photos: img/cars/manifest.json maps "brand-model" -> {file, credit}.
  // Without a manifest entry the SVG silhouette is shown, and no image request is made.
  var imageManifest = {};
  var manifestReady = fetch("img/cars/manifest.json", { headers: { Accept: "application/json" } })
    .then(function (response) { return response.ok ? response.json() : null; })
    .then(function (data) { if (data && data.images && typeof data.images === "object") imageManifest = data.images; })
    .catch(function () {});

  function modelSlug(vehicle) {
    return (vehicle.brand + " " + vehicle.model).toLowerCase().replace(/\u0131/g, "i")
      .normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
  }

  function vehiclePhoto(vehicle) {
    var entry = imageManifest[modelSlug(vehicle)];
    return entry && typeof entry.file === "string" && /^[\w.-]+$/.test(entry.file) ? entry : null;
  }

  function silhouette(vehicle) {
    var bodyType = vehicle.body_type;
    var ns = "http://www.w3.org/2000/svg";
    var wrap = el("div", "catalog-silhouette");
    var photo = vehiclePhoto(vehicle);
    if (photo) {
      var img = document.createElement("img");
      img.className = "catalog-photo";
      img.src = "img/cars/" + photo.file;
      img.alt = ""; // decorative: the card heading already names the car
      img.loading = "lazy";
      img.addEventListener("error", function () { img.remove(); wrap.classList.remove("has-photo"); wrap.setAttribute("aria-hidden", "true"); });
      wrap.classList.add("has-photo");
      wrap.appendChild(img);
      if (hasText(photo.credit)) wrap.title = photo.credit;
    } else {
      wrap.setAttribute("aria-hidden", "true");
    }
    var svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", "0 0 164 74");
    svg.setAttribute("focusable", "false");
    var body = document.createElementNS(ns, "path");
    body.setAttribute("d", SIL_ROOFS[bodyType] || SIL_ROOFS.hatchback);
    svg.appendChild(body);
    [[42, 60], [124, 60]].forEach(function (pos) {
      var wheel = document.createElementNS(ns, "circle");
      wheel.setAttribute("class", "sil-wheel");
      wheel.setAttribute("cx", pos[0]);
      wheel.setAttribute("cy", pos[1]);
      wheel.setAttribute("r", "11");
      svg.appendChild(wheel);
    });
    wrap.appendChild(svg);
    return wrap;
  }

  function renderPager() {
    var pages = Math.max(1, Math.ceil(state.total / PAGE_SIZE));
    byId("catalogPager").hidden = pages <= 1;
    byId("prevButton").disabled = state.page <= 1;
    byId("nextButton").disabled = state.page >= pages;
    byId("pageInfo").textContent = state.page + " / " + pages;
  }

  async function loadList() {
    var list = byId("catalogList");
    byId("catalogError").hidden = true;
    byId("catalogEmpty").hidden = true;
    setStatus("Araçlar yükleniyor...", "catalog.loading");

    await manifestReady;
    try {
      var data = await getJson(listUrl(state.filters, state.page));
      state.total = isNumber(data.total) ? data.total : 0;

      // A page beyond the end (e.g. after narrowing filters) falls back to page 1.
      if (data.items.length === 0 && state.total > 0 && state.page > 1) {
        state.page = 1;
        writeUrlState(null);
        return loadList();
      }

      list.replaceChildren.apply(list, data.items.map(vehicleCard));
      byId("catalogStatus").removeAttribute("data-i18n");
      byId("catalogStatus").replaceChildren(
        el("strong", null, state.total), " ", el("span", null, "araç bulundu", "catalog.found"));
      byId("catalogEmpty").hidden = state.total !== 0;
      renderPager();
    } catch (e) {
      list.replaceChildren();
      byId("catalogPager").hidden = true;
      setStatus("", null);
      byId("catalogError").hidden = false;
    }
  }

  function applyFilters(filters) {
    if (!priceRangeValid(filters)) return;
    state.filters = filters;
    state.page = 1;
    writeUrlState(null);
    loadList();
  }

  function resetFilters() {
    fillForm({});
    applyFilters({});
  }

  // ------------------------------------------------------------ detail view
  function sourceLink(url, i18nKey, fallback) {
    var item = el("li");
    item.append(el("span", null, fallback, i18nKey), " ");
    var href = safeUrl(url);
    if (!href) {
      item.appendChild(noData());
      return item;
    }
    var link = el("a", null, new URL(href).hostname);
    link.href = href;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    item.appendChild(link);
    return item;
  }

  function detailBody(vehicle) {
    var fragment = document.createDocumentFragment();
    var isElectric = vehicle.fuel_type === "electric";

    fragment.appendChild(el("p", "catalog-card-variant", vehicle.variant + " · " + vehicle.year));
    fragment.appendChild(specList([
      ["catalog.spec.price", "Fiyat (örnek)", price(vehicle.price_try)],
      ["catalog.spec.bodyType", "Kasa tipi", label("body_type", vehicle.body_type)],
      ["catalog.spec.fuelType", "Yakıt", label("fuel_type", vehicle.fuel_type)],
      ["catalog.spec.transmission", "Vites", label("transmission", vehicle.transmission)],
      ["catalog.spec.consumption", "Tüketim (WLTP)", consumption(vehicle)],
      isElectric ? ["catalog.spec.range", "Menzil (WLTP)", withUnit(vehicle.range_km, "km")] : null,
      ["catalog.spec.power", "Güç", withUnit(vehicle.power_hp, "HP")],
      ["catalog.spec.seats", "Koltuk", isNumber(vehicle.seats) ? el("span", null, vehicle.seats) : noData()],
      ["catalog.spec.trunk", "Bagaj", withUnit(vehicle.trunk_l, "L")],
      ["catalog.spec.ncap", "Euro NCAP", ncap(vehicle.euro_ncap_stars)]
    ].filter(Boolean)));

    var sources = el("section", "catalog-dialog-section");
    var sourcesTitleId = "dialogSourcesTitle";
    var sourcesTitle = el("h3", null, "Kaynak ve tarih", "catalog.detail.sources");
    sourcesTitle.id = sourcesTitleId;
    sources.setAttribute("aria-labelledby", sourcesTitleId);

    var checked = formatDate(vehicle.price_checked_at);
    var checkedRow = el("p", "catalog-muted");
    checkedRow.append(el("span", null, "Fiyatın kontrol edildiği tarih:", "catalog.detail.checkedAt"), " ");
    checkedRow.appendChild(checked ? el("strong", null, checked) : noData());

    var list = el("ul", "catalog-source-list");
    list.append(
      sourceLink(vehicle.spec_source_url, "catalog.detail.specSource", "Teknik veriler:"),
      sourceLink(vehicle.price_source_url, "catalog.detail.priceSource", "Fiyat:")
    );
    sources.append(sourcesTitle, checkedRow, list,
      el("p", "catalog-note", "Boş değerler kaynakta yayımlanmadığı için tahmin edilmedi.", "catalog.detail.missingNote"));
    fragment.appendChild(sources);
    return fragment;
  }

  function showDialog() {
    var dialog = byId("vehicleDialog");
    if (dialog.open) return;
    if (typeof dialog.showModal === "function") dialog.showModal(); else dialog.setAttribute("open", "");
  }

  async function openDetail(vehicleId, trigger) {
    lastFocus = trigger || document.activeElement;
    showDialog();
    writeUrlState(vehicleId);
    await renderDetail(vehicleId);
    byId("dialogClose").focus();
  }

  async function renderDetail(vehicleId) {
    detailId = vehicleId;
    byId("dialogTitle").textContent = "";
    byId("dialogBody").replaceChildren();
    byId("dialogStatus").textContent = "Yükleniyor...";
    byId("dialogStatus").setAttribute("data-i18n", "catalog.detail.loading");

    try {
      var vehicle = await getJson(API_VEHICLES + "/" + encodeURIComponent(vehicleId));
      byId("dialogTitle").textContent = vehicleTitle(vehicle);
      byId("dialogStatus").textContent = "";
      byId("dialogStatus").removeAttribute("data-i18n");
      byId("dialogBody").appendChild(detailBody(vehicle));
    } catch (e) {
      var notFound = e.status === 404;
      byId("dialogStatus").textContent = notFound ? "Araç bulunamadı." : "Araç bilgisi alınamadı.";
      byId("dialogStatus").setAttribute("data-i18n", notFound ? "catalog.detail.notFound" : "catalog.detail.error");
    }
  }

  function closeDetail() {
    var dialog = byId("vehicleDialog");
    if (dialog.open) {
      if (typeof dialog.close === "function") dialog.close(); else dialog.removeAttribute("open");
    }
  }

  // ------------------------------------------------------------------- init
  function bindEvents() {
    byId("filterForm").addEventListener("submit", function (event) {
      event.preventDefault();
      applyFilters(formFilters());
    });
    byId("resetButton").addEventListener("click", resetFilters);
    byId("emptyResetButton").addEventListener("click", resetFilters);
    byId("retryButton").addEventListener("click", loadList);
    byId("prevButton").addEventListener("click", function () { state.page -= 1; writeUrlState(null); loadList(); });
    byId("nextButton").addEventListener("click", function () { state.page += 1; writeUrlState(null); loadList(); });

    var dialog = byId("vehicleDialog");
    byId("dialogClose").addEventListener("click", closeDetail);
    // Clicking the backdrop (outside the dialog box) closes it.
    dialog.addEventListener("click", function (event) { if (event.target === dialog) closeDetail(); });
    // "close" also fires on Escape; restore URL and focus in one place.
    dialog.addEventListener("close", function () {
      detailId = null;
      writeUrlState(null);
      if (lastFocus && typeof lastFocus.focus === "function") lastFocus.focus();
    });

    // Labels switch through data-i18n; prices, dates and units are redrawn here.
    document.addEventListener("automatch:languagechange", function () {
      loadList();
      if (detailId && dialog.open) renderDetail(detailId);
    });
  }

  async function init() {
    var initial = readUrlState();
    state.filters = initial.filters;
    state.page = initial.page;
    fillForm(initial.filters);
    bindEvents();
    await loadBrands(initial.filters.brand);
    loadList();
    if (initial.id) openDetail(initial.id, null);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
