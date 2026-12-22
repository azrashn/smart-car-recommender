/* AutoMatch - Results page (T44): POST /api/recommendations, render success or conflict.
 * API text only via textContent; missing values show "veri yok", never 0.
 * TODO(T15): i18n.js replaces the Turkish fallbacks through data-i18n. */
(function () {
  "use strict";

  var API_RECOMMENDATIONS = "/api/recommendations";
  var STORAGE_KEY_PREFERENCE = "automatch.preference";
  var COMPARE_MIN = 2;
  var COMPARE_MAX = 3;
  var HINT = ["results.compareHint", "Karşılaştırmak için 2 veya 3 araç seçin."];
  var LIMIT = ["results.compareMax", "En fazla 3 araç seçebilirsiniz."];
  var BREAKDOWN = [
    ["fuel_economy", "results.breakdown.fuelEconomy", "Yakıt ekonomisi"],
    ["interior_space", "results.breakdown.interiorSpace", "İç hacim"],
    ["performance", "results.breakdown.performance", "Performans"],
    ["budget_fit", "results.breakdown.budgetFit", "Fiyat avantajı"],
    ["safety", "results.breakdown.safety", "Güvenlik"]
  ];
  var views = {};
  var SURVEY_REDIRECT_DELAY_MS = 1800; // same delay as Scenario Lab
  var SORTERS = {
    rank: function (a, b) { return a.rank - b.rank; },
    price: function (a, b) { return compareNullsLast(a.price_try, b.price_try) || a.rank - b.rank; },
    cost: function (a, b) { return compareNullsLast(a.cost_per_100km_try, b.cost_per_100km_try) || a.rank - b.rank; }
  };
  var allMatches = [];
  var topIds = {};

  function byId(id) { return document.getElementById(id); }
  function isNumber(value) { return typeof value === "number" && isFinite(value); }
  function hasText(value) { return typeof value === "string" && value.trim() !== ""; }

  function formatNumber(value, digits) {
    var lang = (document.documentElement.lang || "tr").slice(0, 2).toLowerCase();
    return value.toLocaleString(lang === "en" ? "en-US" : "tr-TR", { maximumFractionDigits: digits || 0 });
  }

  function el(tag, className, text, i18nKey) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    if (i18nKey) node.setAttribute("data-i18n", i18nKey);
    return node;
  }

  // Backend constraint name -> [i18n key, Turkish fallback]. Never show raw names such as "budget_max".
  var CONSTRAINT_LABELS = {
    budget_max: ["budgetMax", "Maksimum bütçe"],
    budget_min: ["budgetMin", "Minimum bütçe"],
    transmission: ["transmission", "Vites tipi"],
    fuel_types: ["fuelTypes", "Yakıt tipi"],
    fuel_type: ["fuelTypes", "Yakıt tipi"],
    body_types: ["bodyTypes", "Kasa tipi"],
    seats_min: ["seatsMin", "Minimum koltuk sayısı"]
  };

  function noData() { return el("span", "result-no-data", "veri yok", "results.noData"); }

  // Numbers first (ascending); missing values go last and never count as 0.
  function compareNullsLast(x, y) {
    var xOk = isNumber(x), yOk = isNumber(y);
    if (xOk && yOk) return x - y;
    if (xOk) return -1;
    if (yOk) return 1;
    return 0;
  }

  function readPreference() {
    var parsed = null;
    try { parsed = JSON.parse(sessionStorage.getItem(STORAGE_KEY_PREFERENCE)); } catch (e) { return null; }
    return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : null;
  }

  async function getRecommendations(preference) {
    var response = await fetch(API_RECOMMENDATIONS, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify(preference)
    });
    if (!response.ok) throw new Error("HTTP " + response.status);
    return response.json();
  }

  function showView(name) {
    Object.keys(views).forEach(function (key) { views[key].hidden = key !== name; });
  }

  function labelRow(i18nKey, fallback, valueNode, labelId) {
    var row = el("p", "result-row");
    var label = el("span", "result-label", fallback, i18nKey);
    if (labelId) label.id = labelId;
    row.append(label, " ", valueNode);
    return row;
  }

  function scoreBar(score, labelId) {
    var bar = el("div", "score-bar");
    var fill = el("div", "score-bar-fill");
    var attrs = { role: "progressbar", "aria-valuemin": "0", "aria-valuemax": "100",
      "aria-valuenow": String(score), "aria-labelledby": labelId };
    Object.keys(attrs).forEach(function (name) { bar.setAttribute(name, attrs[name]); });
    fill.style.width = Math.max(0, Math.min(100, score)) + "%";
    bar.appendChild(fill);
    return bar;
  }

  function breakdownList(breakdown) {
    var list = el("dl", "result-breakdown");
    BREAKDOWN.forEach(function (entry) {
      var value = breakdown ? breakdown[entry[0]] : null;
      var dd = el("dd", "breakdown-value");
      if (isNumber(value)) {
        var track = el("span", "breakdown-track");
        var fill = el("span", "breakdown-fill");
        fill.style.width = Math.max(0, Math.min(100, value)) + "%";
        track.appendChild(fill);
        dd.append(track, el("span", "breakdown-num", formatNumber(value, 1) + "/100"));
      } else {
        dd.append(noData());
      }
      list.append(el("dt", null, entry[2], entry[1]), dd);
    });
    return list;
  }

  function section(i18nKey, fallback, content) {
    var wrapper = el("div", "result-section");
    wrapper.append(el("h3", "result-section-title", fallback, i18nKey), content);
    return wrapper;
  }

  function textList(items) {
    var list = el("ul", "result-list");
    items.forEach(function (text) { list.appendChild(el("li", null, text)); });
    return list;
  }

  function compareToggle(vehicleId) {
    var label = el("label", "compare-toggle");
    var input = el("input", "compare-checkbox");
    input.type = "checkbox";
    input.id = "compare-" + vehicleId;
    input.value = String(vehicleId);
    input.addEventListener("change", onCompareChange);
    label.htmlFor = input.id;
    label.append(input, el("span", null, "Karşılaştır", "results.compareSelect"));
    return label;
  }

  function factBlock(i18nKey, fallback, valueNode, extra) {
    var block = el("div", "result-fact");
    block.append(el("dt", "result-fact-label", fallback, i18nKey));
    var dd = el("dd", "result-fact-value");
    dd.append(valueNode);
    if (extra) dd.append(" ", extra);
    block.appendChild(dd);
    return block;
  }

  function proCon(kind, i18nKey, fallback, items) {
    var box = el("section", "result-procon result-" + kind);
    box.append(el("h3", "result-section-title", fallback, i18nKey), textList(items));
    return box;
  }

  // "Score based on N of M criteria". Hidden when the API does not send both counts.
  function criteriaNote(item) {
    if (!isNumber(item.scored_criteria_count) || !isNumber(item.total_criteria_count)) return null;
    var scored = item.scored_criteria_count;
    var total = item.total_criteria_count;
    var partial = scored < total;
    var note = el("p", "result-criteria" + (partial ? " is-partial" : ""),
      "Puan " + total + " kriterden " + scored + " tanesiyle hesaplandı", "results.scoredCriteria");
    note.setAttribute("data-i18n-params", JSON.stringify({ scored: scored, total: total }));
    return note;
  }

  function renderCard(item) {
    var card = el("article", "card result-card" + (item.rank === 1 ? " is-top" : ""));
    var header = el("div", "result-header");
    var rank = el("span", "result-rank");
    var scoreLabelId = "score-label-" + item.vehicle_id;
    var heading = el("h2", "card-title result-title");
    var cost = isNumber(item.estimated_annual_cost_try)
      ? el("span", null, formatNumber(item.estimated_annual_cost_try) + " TL") : noData();

    heading.append(el("span", "result-name", item.brand + " " + item.model),
      el("span", "result-variant", item.variant + " \u00b7 " + item.year));
    rank.append(el("span", "visually-hidden", "Sıra", "results.rank"), "#" + item.rank);
    header.append(rank, heading, compareToggle(item.vehicle_id));

    var score = el("div", "result-score");
    var scoreText = el("p", "result-score-text");
    scoreText.append(el("span", "result-label", "Skor:", "results.score"), " ",
      el("strong", "result-score-num", formatNumber(item.score, 1)), el("span", "result-score-max", "/100"));
    scoreText.firstChild.id = scoreLabelId;
    score.append(scoreText, scoreBar(item.score, scoreLabelId));

    var facts = el("dl", "result-facts");
    facts.append(
      factBlock("results.price", "Fiyat:", el("span", "result-price", formatNumber(item.price_try) + " TL"),
        el("span", "result-tag", "örnek fiyat", "results.samplePrice")),
      factBlock("results.annualCost", "Yıllık tahmini enerji maliyeti:", cost));

    var art = el("div", "result-art");
    art.appendChild(window.AutoMatchCarArt.create(item));
    window.AutoMatchCarArt.attachPhoto(art, item);
    card.append(art, header, score);
    var note = criteriaNote(item);
    if (note) card.appendChild(note);
    card.append(facts, breakdownList(item.score_breakdown));

    var hasPros = Array.isArray(item.strengths) && item.strengths.length;
    var hasCons = Array.isArray(item.weaknesses) && item.weaknesses.length;
    if (hasPros || hasCons) {
      var split = el("div", "result-procons");
      if (hasPros) split.appendChild(proCon("pro", "results.strengths", "Güçlü yönler", item.strengths));
      if (hasCons) split.appendChild(proCon("con", "results.weaknesses", "Zayıf yönler", item.weaknesses));
      card.appendChild(split);
    }
    if (hasText(item.explanation)) {
      card.appendChild(section("results.explanation", "Açıklama", el("p", "result-text", item.explanation)));
    }
    return card;
  }

  function selectedIds() {
    return Array.prototype.map.call(document.querySelectorAll(".compare-checkbox:checked"),
      function (input) { return input.value; });
  }

  function updateCompare(message, isWarning) {
    var node = byId("compareMessage");
    var count = selectedIds().length;
    node.setAttribute("data-i18n", message[0]);
    node.textContent = message[1];
    node.classList.toggle("is-warning", isWarning);
    byId("compareButton").disabled = count < COMPARE_MIN || count > COMPARE_MAX;
  }

  function onCompareChange(event) {
    var overLimit = selectedIds().length > COMPARE_MAX;
    if (overLimit) event.target.checked = false;
    updateCompare(overLimit ? LIMIT : HINT, overLimit);
  }

  function metaItem(i18nKey, fallback, valueNode) {
    var item = el("span", "all-matches-meta-item");
    item.append(el("span", "result-label", fallback, i18nKey), " ", valueNode);
    return item;
  }

  function matchRow(match) {
    var inTop = topIds[match.vehicle_id] === true;
    var li = el("li", "all-matches-item" + (inTop ? " is-top5" : ""));
    var head = el("p", "all-matches-name");
    head.append(el("span", "all-matches-rank", "#" + match.rank),
      el("strong", null, match.brand + " " + match.model),
      el("span", "all-matches-variant", match.variant + " \u00b7 " + match.year));
    if (inTop) head.appendChild(el("span", "result-tag", "İlk 5'te", "results.allMatches.inTop5"));
    var score = isNumber(match.score) ? el("strong", null, formatNumber(match.score, 1)) : noData();
    var price = isNumber(match.price_try) ? el("span", null, formatNumber(match.price_try) + " TL") : noData();
    var cost = isNumber(match.cost_per_100km_try) ? el("span", null, formatNumber(match.cost_per_100km_try) + " TL") : noData();
    var meta = el("p", "all-matches-meta");
    meta.append(metaItem("results.score", "Skor:", score),
      metaItem("results.price", "Fiyat:", price),
      metaItem("results.cost100", "100 km maliyeti:", cost));
    li.append(head, meta);
    return li;
  }

  function renderAllMatchesList() {
    var list = byId("allMatchesList");
    var sorter = SORTERS[byId("allMatchesSort").value] || SORTERS.rank;
    list.replaceChildren();
    allMatches.slice().sort(sorter).forEach(function (match) { list.appendChild(matchRow(match)); });
  }

  // Top-5 membership is matched by vehicle_id: the list holds every version, the top 5 one per model.
  function renderAllMatches(data) {
    var block = byId("allMatches");
    allMatches = (Array.isArray(data.all_matches) ? data.all_matches : []).filter(function (match) {
      return match && isNumber(match.vehicle_id) && isNumber(match.rank);
    });
    topIds = {};
    data.recommendations.forEach(function (item) { topIds[item.vehicle_id] = true; });
    block.hidden = allMatches.length === 0;
    if (!allMatches.length) return;
    byId("allMatchesCount").textContent = "(" + formatNumber(allMatches.length) + ")";
    byId("allMatchesSort").value = "rank";
    renderAllMatchesList();
  }

  function renderSuccess(data) {
    var list = byId("resultsList");
    byId("totalMatches").textContent = isNumber(data.total_matches) ? formatNumber(data.total_matches) : "";
    list.replaceChildren();
    data.recommendations.forEach(function (item) { list.appendChild(renderCard(item)); });
    renderAllMatches(data);
    updateCompare(HINT, false);
  }

  function fillList(listId, blockId, items, renderItem) {
    var list = byId(listId);
    list.replaceChildren();
    (Array.isArray(items) ? items : []).forEach(function (item) { list.appendChild(renderItem(item)); });
    byId(blockId).hidden = list.children.length === 0;
  }

  // Constraint name (API) -> field of the stored preference that a suggestion may change.
  var BUDGET_FIELD = "budget_max_try";

  function applyBudget(value) {
    var preference = readPreference();
    if (!preference || !isNumber(value)) return;
    preference[BUDGET_FIELD] = Math.round(value);
    try { sessionStorage.setItem(STORAGE_KEY_PREFERENCE, JSON.stringify(preference)); } catch (e) { return; }
    load();
  }

  function suggestionActions(suggestion) {
    var actions = el("div", "conflict-actions");
    if (suggestion.constraint === "budget_max" && isNumber(suggestion.suggested_value)) {
      var apply = el("button", "btn btn-primary", "Bütçeyi {value} TL yap ve yeniden dene", "results.conflict.applyBudget");
      apply.type = "button";
      apply.setAttribute("data-i18n-params", JSON.stringify({ value: formatNumber(suggestion.suggested_value) }));
      apply.addEventListener("click", function () { applyBudget(suggestion.suggested_value); });
      actions.appendChild(apply);
      return actions;
    }
    // Suggestions the page cannot apply itself send people back to the survey.
    var edit = el("a", "btn btn-secondary", "Tercihleri düzenle", "results.conflict.editPreferences");
    edit.href = "survey.html";
    actions.appendChild(edit);
    return actions;
  }

  function renderConflict(data) {
    byId("conflictReason").textContent = data.reason || "";
    fillList("conflictConstraints", "conflictConstraintsBlock", data.conflicting_constraints,
      function (name) {
        var known = CONSTRAINT_LABELS[name];
        // Unknown names are shown as they are rather than hidden.
        return known ? el("li", "chip", known[1], "results.conflict.constraintNames." + known[0]) : el("li", "chip", name);
      });
    fillList("conflictSuggestions", "conflictSuggestionsBlock", data.suggestions, function (suggestion) {
      var li = el("li", "conflict-suggestion");
      var unlocks = el("p", "result-text results-muted");
      unlocks.append(el("span", null, "Açılacak ek araç sayısı:", "results.conflict.unlocks"),
        " ", el("strong", null, String(suggestion.additional_matches_unlocked)));
      li.append(el("p", "result-text conflict-message", suggestion.message), unlocks, suggestionActions(suggestion));
      return li;
    });
    byId("conflictExplanation").textContent = hasText(data.explanation) ? data.explanation : "";
    byId("conflictExplanationBlock").hidden = !hasText(data.explanation);
  }

  async function load() {
    var preference = readPreference();
    if (!preference) {
      showView("needSurvey");
      window.setTimeout(function () { window.location.replace("survey.html"); }, SURVEY_REDIRECT_DELAY_MS);
      return;
    }
    showView("loading");
    try {
      var data = await getRecommendations(preference);
      if (data && data.status === "success" && Array.isArray(data.recommendations)) {
        renderSuccess(data); showView("success");
      } else if (data && data.status === "conflict") {
        renderConflict(data); showView("conflict");
      } else {
        throw new Error("Unknown status: " + (data && data.status));
      }
    } catch (err) {
      console.warn("AutoMatch: recommendations could not be loaded.", err);
      showView("error");
    }
  }

  function init() {
    views = { loading: byId("resultsLoading"), needSurvey: byId("resultsNeedSurvey"),
      error: byId("resultsError"), success: byId("resultsSuccess"), conflict: byId("resultsConflict") };
    byId("retryButton").addEventListener("click", load);
    byId("allMatchesSort").addEventListener("change", renderAllMatchesList);
    byId("compareButton").addEventListener("click", function () {
      var ids = selectedIds();
      if (ids.length >= COMPARE_MIN && ids.length <= COMPARE_MAX) {
        window.location.href = "compare.html?ids=" + ids.join(",");
      }
    });
    load();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
