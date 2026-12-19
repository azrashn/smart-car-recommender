/**
 * AutoMatch - Multi-Step Survey Form Script (T11)
 *
 * Implements a 5-step wizard form collecting vehicle preferences
 * conforming strictly to the app.schemas.preference.Preference schema.
 *
 * Steps:
 * 1. Budget (budget_max_try, budget_min_try)
 * 2. Usage profile (usage_type, annual_km)
 * 3. Vehicle constraints (transmission, fuel_types, body_types, min_seats)
 * 4. Priority weights (fuel_economy, interior_space, performance, budget_fit, safety)
 * 5. Summary review and submission
 */

(function () {
  "use strict";

  // Storage keys
  const STORAGE_KEY_PREFERENCE = "automatch.preference";
  const STORAGE_KEY_DRAFT = "automatch.survey_draft";
  const STORAGE_KEY_TAB = "automatch.survey_tab";

  // Texts come from i18n.js (tr.json / en.json). Until its JSON is loaded
  // (i18nReady) the Turkish fallback text in survey.html stays on screen.
  const i18n = window.AutoMatchI18n;
  let i18nReady = !i18n;

  function t(key, params) {
    return i18n ? i18n.t(key, params) : key;
  }

  function fmtNum(num, digits) {
    return i18n ? i18n.formatNumber(num, digits) : String(num);
  }

  // State object
  const state = {
    currentStep: 1,
    totalSteps: 5,
    priorities: {
      fuel_economy: "medium",
      interior_space: "medium",
      performance: "medium",
      budget_fit: "medium",
      safety: "medium",
    },
  };

  // DOM Elements
  const form = document.getElementById("surveyForm");
  const stepIndicator = document.getElementById("stepIndicator");
  const stepHeading = document.getElementById("stepHeading");
  const progressFill = document.getElementById("progressFill");
  const progressBar = document.getElementById("progressBar");
  const btnPrev = document.getElementById("btnPrev");
  const btnNext = document.getElementById("btnNext");
  const btnSubmit = document.getElementById("btnSubmit");
  const surveyAlert = document.getElementById("surveyAlert");
  const alertMessage = document.getElementById("alertMessage");
  const alertActions = document.getElementById("alertActions");

  // Step elements
  const stepPanes = {
    1: document.getElementById("step1"),
    2: document.getElementById("step2"),
    3: document.getElementById("step3"),
    4: document.getElementById("step4"),
    5: document.getElementById("step5"),
  };

  // Form Inputs
  const inputBudgetMax = document.getElementById("budgetMax");
  const inputBudgetMin = document.getElementById("budgetMin");
  const inputBudgetUnlimited = document.getElementById("budgetUnlimited");
  const inputAnnualKm = document.getElementById("annualKm");
  const inputMinSeats = document.getElementById("minSeats");
  const previewBudgetMax = document.getElementById("budgetMaxPreview");
  const previewBudgetMin = document.getElementById("budgetMinPreview");

  // Error containers
  const errors = {
    budgetMax: document.getElementById("budgetMaxError"),
    budgetMin: document.getElementById("budgetMinError"),
    annualKm: document.getElementById("annualKmError"),
    minSeats: document.getElementById("minSeatsError"),
  };

  // =========================================================================
  // Number Formatting & Readable Previews (follows the selected language)
  // =========================================================================

  /**
   * Parse digits from input string into integer or null
   */
  function parseRawInt(val) {
    if (val === null || val === undefined) return null;
    const digits = String(val).replace(/\D/g, "");
    if (!digits) return null;
    const num = parseInt(digits, 10);
    return isNaN(num) ? null : num;
  }

  /**
   * Format integer with the thousand separator of the selected language
   * (tr: 1.500.000, en: 1,500,000)
   */
  function formatThousand(num) {
    if (num === null || num === undefined || isNaN(num)) return "";
    return fmtNum(num);
  }

  /**
   * Format amount into readable words (tr: "1,5 milyon TL", en: "1.5 million TL")
   */
  function formatReadableAmount(num) {
    if (num === null || num === undefined || isNaN(num) || num < 0) return "";
    if (num === 0) return t("survey.amount.plain", { n: fmtNum(0) });

    if (num >= 1_000_000) {
      return t("survey.amount.million", { n: fmtNum(num / 1_000_000, 2) });
    }

    if (num >= 1_000) {
      return t("survey.amount.thousand", { n: fmtNum(num / 1_000, 1) });
    }

    return t("survey.amount.plain", { n: fmtNum(num) });
  }

  function updateBudgetPreview(input, previewEl) {
    if (!previewEl || !i18nReady) return;
    const raw = parseRawInt(input.value);
    previewEl.textContent = raw !== null ? formatReadableAmount(raw) : "";
    if (input === inputBudgetMax) updateBudgetRangeHint(raw);
  }

  // Catalogue price range, so people do not type a budget no car can meet.
  // Loaded once from the catalogue API; if that fails the hint just stays empty.
  let catalogRange = null;

  function updateBudgetRangeHint(raw) {
    const el = document.getElementById("budgetRangeHint");
    if (!el) return;
    if (!catalogRange || !i18nReady) { el.textContent = ""; el.classList.remove("is-warning"); return; }
    const params = { min: fmtNum(catalogRange.min), max: fmtNum(catalogRange.max) };
    const tooLow = raw !== null && raw < catalogRange.min;
    el.textContent = tooLow ? t("survey.budget_max.tooLow", params) : t("survey.budget_max.range", params);
    el.classList.toggle("is-warning", tooLow);
  }

  // The catalogue is larger than one API page, so read every page before taking min/max.
  async function loadCatalogRange() {
    const pageSize = 100;
    const prices = [];
    try {
      let total = Infinity;
      for (let offset = 0; offset < total && offset < 2000; offset += pageSize) {
        const response = await fetch(`/api/vehicles?limit=${pageSize}&offset=${offset}`, { headers: { Accept: "application/json" } });
        if (!response.ok) return;
        const data = await response.json();
        total = Number.isFinite(data.total) ? data.total : 0;
        (data.items || []).forEach((v) => { if (Number.isFinite(v.price_try)) prices.push(v.price_try); });
      }
    } catch (err) {
      return;
    }
    if (!prices.length) return;
    catalogRange = { min: Math.min.apply(null, prices), max: Math.max.apply(null, prices) };
    updateBudgetRangeHint(parseRawInt(inputBudgetMax.value));
  }

  /**
   * Attach live thousand formatting with cursor preservation
   */
  function attachThousandFormatting(input, previewEl, onInput) {
    if (!input) return;
    // Default: form behaviour (clear the field error, save the draft).
    const afterInput = onInput || function () {
      clearFieldError(this);
      saveDraft();
    };

    input.addEventListener("input", function () {
      const oldVal = this.value;
      const selStart = this.selectionStart || 0;

      // Count how many digits exist to the left of the cursor before reformatting
      const digitsBeforeCursor = oldVal.slice(0, selStart).replace(/\D/g, "").length;

      // Extract raw digits only
      const rawDigits = oldVal.replace(/\D/g, "");

      if (!rawDigits) {
        this.value = "";
        if (previewEl) previewEl.textContent = "";
        afterInput.call(this);
        return;
      }

      const num = parseInt(rawDigits, 10);
      const formatted = formatThousand(num);

      // Determine new cursor position so cursor stays right after the same digit
      let newCursorPos = 0;
      let digitsSeen = 0;
      for (let i = 0; i < formatted.length; i++) {
        if (/\d/.test(formatted[i])) {
          digitsSeen++;
        }
        if (digitsSeen === digitsBeforeCursor) {
          newCursorPos = i + 1;
          break;
        }
      }
      if (digitsBeforeCursor === 0) {
        newCursorPos = 0;
      }

      this.value = formatted;
      this.setSelectionRange(newCursorPos, newCursorPos);

      if (previewEl) {
        updateBudgetPreview(this, previewEl);
      }

      afterInput.call(this);
    });
  }

  /**
   * Initialize wizard on DOM load
   */
  function init() {
    setupOptionCardListeners();
    setupPriorityButtonListeners();
    setupNavigationListeners();
    setupEditButtonListeners();
    setupTabs();
    setupFreeText();
    restoreDraft();
    goToStep(state.currentStep);
    loadCatalogRange();

    if (i18n) {
      // Texts that survey.js writes itself are drawn once the JSON is loaded
      // and again whenever the user switches language. Entered values stay.
      i18n.ready.then(function () {
        i18nReady = true;
        renderLanguageDependent();
      });
      document.addEventListener("automatch:languagechange", renderLanguageDependent);
    }
  }

  /**
   * Re-draw everything survey.js writes with t() / formatNumber.
   */
  function renderLanguageDependent() {
    [inputBudgetMax, inputBudgetMin, inputAnnualKm].forEach((input) => {
      const num = parseRawInt(input.value);
      if (num !== null) input.value = formatThousand(num);
    });
    updateBudgetPreview(inputBudgetMax, previewBudgetMax);
    updateBudgetPreview(inputBudgetMin, previewBudgetMin);
    renderStepTexts();
    renderFieldErrors();
    if (state.currentStep === state.totalSteps) renderSummary();
    renderAlert();
    renderFreeText();
  }

  // =========================================================================
  // Tabs: Form | Serbest metin (WAI-ARIA tabs, roving tabindex)
  // =========================================================================

  const TAB_IDS = ["form", "text"];
  const tabButtons = { form: document.getElementById("tabForm"), text: document.getElementById("tabText") };
  const tabPanels = { form: document.getElementById("panelForm"), text: document.getElementById("panelText") };

  function selectTab(name, focus) {
    if (!tabButtons[name]) name = "form";
    TAB_IDS.forEach((id) => {
      const active = id === name;
      tabButtons[id].setAttribute("aria-selected", active ? "true" : "false");
      tabButtons[id].tabIndex = active ? 0 : -1;
      tabPanels[id].hidden = !active;
    });
    if (focus) tabButtons[name].focus();
    try {
      sessionStorage.setItem(STORAGE_KEY_TAB, name);
    } catch (e) {
      // Storage blocked
    }
  }

  function setupTabs() {
    TAB_IDS.forEach((id, index) => {
      tabButtons[id].addEventListener("click", () => selectTab(id, false));
      tabButtons[id].addEventListener("keydown", (e) => {
        let next = null;
        if (e.key === "ArrowRight") next = (index + 1) % TAB_IDS.length;
        else if (e.key === "ArrowLeft") next = (index - 1 + TAB_IDS.length) % TAB_IDS.length;
        else if (e.key === "Home") next = 0;
        else if (e.key === "End") next = TAB_IDS.length - 1;
        if (next === null) return;
        e.preventDefault();
        selectTab(TAB_IDS[next], true);
      });
    });
    let saved = "form";
    try {
      saved = sessionStorage.getItem(STORAGE_KEY_TAB) || "form";
    } catch (e) {
      // Storage blocked
    }
    selectTab(saved, false);
  }

  // =========================================================================
  // Option Card & Radio/Checkbox Styling
  // =========================================================================

  function setupOptionCardListeners() {
    // Radio buttons in option-card
    document.querySelectorAll(".option-card input[type='radio']").forEach((radio) => {
      radio.addEventListener("change", function () {
        const groupName = this.name;
        document.querySelectorAll(`input[name='${groupName}']`).forEach((r) => {
          r.closest(".option-card").classList.remove("selected");
        });
        if (this.checked) {
          this.closest(".option-card").classList.add("selected");
        }
        saveDraft();
      });
    });

    // Checkbox buttons in option-card
    document.querySelectorAll(".option-card input[type='checkbox']").forEach((cb) => {
      cb.addEventListener("change", function () {
        if (this.checked) {
          this.closest(".option-card").classList.add("selected");
        } else {
          this.closest(".option-card").classList.remove("selected");
        }
        saveDraft();
      });
    });

    // Attach live thousand formatting for numeric inputs
    attachThousandFormatting(inputBudgetMax, previewBudgetMax);
    attachThousandFormatting(inputBudgetMin, previewBudgetMin);
    attachThousandFormatting(inputAnnualKm, null);

    inputBudgetUnlimited.addEventListener("change", function () {
      setBudgetUnlimited(this.checked);
      saveDraft();
    });

    // Min seats raw input
    if (inputMinSeats) {
      inputMinSeats.addEventListener("input", function () {
        clearFieldError(this);
        saveDraft();
      });
    }
  }

  // "No budget limit" empties and locks the maximum budget field.
  function setBudgetUnlimited(unlimited) {
    inputBudgetUnlimited.checked = unlimited;
    inputBudgetMax.disabled = unlimited;
    if (!unlimited) return;
    inputBudgetMax.value = "";
    previewBudgetMax.textContent = "";
    clearFieldError(inputBudgetMax);
    updateBudgetRangeHint(null);
  }

  // =========================================================================
  // Priority Button Toggles (Step 4)
  // =========================================================================

  function setupPriorityButtonListeners() {
    document.querySelectorAll(".priority-btn-group").forEach((group) => {
      const field = group.dataset.field;
      group.querySelectorAll(".priority-btn").forEach((btn) => {
        btn.addEventListener("click", function () {
          group.querySelectorAll(".priority-btn").forEach((b) => b.classList.remove("active"));
          this.classList.add("active");
          state.priorities[field] = this.dataset.value;
          saveDraft();
        });
      });
    });
  }

  // =========================================================================
  // Navigation & Step Control
  // =========================================================================

  function setupNavigationListeners() {
    btnNext.addEventListener("click", function () {
      if (validateCurrentStep()) {
        if (state.currentStep < state.totalSteps) {
          goToStep(state.currentStep + 1);
        }
      }
    });

    btnPrev.addEventListener("click", function () {
      if (state.currentStep > 1) {
        goToStep(state.currentStep - 1);
      }
    });

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      // Enter inside an input fires "submit" on every step. Only the last step may submit;
      // earlier steps treat Enter like the "Next" button (otherwise step 2 jumped to the results).
      if (state.currentStep < state.totalSteps) {
        if (validateCurrentStep()) goToStep(state.currentStep + 1);
        return;
      }
      if (validateAllSteps()) {
        submitPreferences();
      }
    });

    // Back button from the results page: the browser may restore this page from its back/forward
    // cache with the buttons still disabled on "Saving...". Reset them so the wizard stays usable.
    window.addEventListener("pageshow", function (event) {
      if (!event.persisted) return;
      btnSubmit.disabled = false;
      setSubmitLabel("survey.btn_submit");
      if (typeof ft === "object" && ft) {
        ft.confirming = false;
        btnFtConfirm.disabled = false;
        btnFtEdit.disabled = false;
        setLabel(btnFtConfirm, "survey.freeText.btnConfirm");
      }
    });
  }

  function setupEditButtonListeners() {
    document.querySelectorAll(".btn-edit").forEach((btn) => {
      btn.addEventListener("click", function () {
        const targetStep = parseInt(this.dataset.targetStep, 10);
        if (targetStep >= 1 && targetStep <= state.totalSteps) {
          goToStep(targetStep);
        }
      });
    });
  }

  function renderStepTexts() {
    if (!i18nReady) return;
    stepIndicator.textContent = t("survey.step_indicator", { step: state.currentStep, total: state.totalSteps });
    stepHeading.textContent = t(`survey.step${state.currentStep}_heading`);
  }

  function goToStep(step) {
    state.currentStep = step;

    // Toggle active panes
    Object.keys(stepPanes).forEach((key) => {
      const pane = stepPanes[key];
      if (parseInt(key, 10) === step) {
        pane.classList.add("active");
      } else {
        pane.classList.remove("active");
      }
    });

    // Update Progress header
    renderStepTexts();
    const pct = Math.round((step / state.totalSteps) * 100);
    progressFill.style.width = `${pct}%`;
    progressBar.setAttribute("aria-valuenow", pct);

    // Update Prev / Next / Submit buttons
    btnPrev.style.display = step > 1 ? "inline-flex" : "none";
    if (step === state.totalSteps) {
      btnNext.style.display = "none";
      btnSubmit.style.display = "inline-flex";
      renderSummary();
    } else {
      btnNext.style.display = "inline-flex";
      btnSubmit.style.display = "none";
    }

    // Scroll to top of card smoothly and set focus for accessibility
    document.querySelector(".survey-card").scrollIntoView({ behavior: "smooth", block: "start" });
    if (stepHeading) {
      stepHeading.focus();
    }
  }

  // =========================================================================
  // Step Validation
  // =========================================================================

  // Visible field errors as { inputId: { key, params } }, so they can be
  // re-translated when the language changes.
  const activeErrors = {};

  function errorElementFor(input) {
    return errors[input.id === "budgetMax" ? "budgetMax" : input.id === "budgetMin" ? "budgetMin" : input.id === "annualKm" ? "annualKm" : "minSeats"];
  }

  function errorText(entry) {
    const params = {};
    Object.keys(entry.params || {}).forEach((name) => {
      const value = entry.params[name];
      params[name] = typeof value === "number" ? fmtNum(value) : value;
    });
    return t(entry.key, params);
  }

  function clearFieldError(input) {
    if (!input) return;
    input.classList.remove("has-error");
    delete activeErrors[input.id];
    const errEl = errorElementFor(input);
    if (errEl) errEl.textContent = "";
  }

  function setFieldError(input, key, params) {
    if (!input) return;
    input.classList.add("has-error");
    activeErrors[input.id] = { key: key, params: params };
    const errEl = errorElementFor(input);
    if (errEl) errEl.textContent = errorText(activeErrors[input.id]);
  }

  function renderFieldErrors() {
    Object.keys(activeErrors).forEach((id) => {
      const input = document.getElementById(id);
      const errEl = input && errorElementFor(input);
      if (errEl) errEl.textContent = errorText(activeErrors[id]);
    });
  }

  function validateCurrentStep() {
    clearAlert();
    let valid = true;

    if (state.currentStep === 1) {
      // Step 1: Budget
      const maxVal = parseRawInt(inputBudgetMax.value);
      const minVal = parseRawInt(inputBudgetMin.value);
      const hasMaxInput = inputBudgetMax.value.trim().length > 0;
      const hasMinInput = inputBudgetMin.value.trim().length > 0;

      if (inputBudgetUnlimited.checked) {
        clearFieldError(inputBudgetMax);
      } else if (!hasMaxInput || maxVal === null) {
        setFieldError(inputBudgetMax, "survey.error.budget_max_required");
        valid = false;
      } else if (maxVal <= 0) {
        setFieldError(inputBudgetMax, "survey.error.budget_max_positive");
        valid = false;
      } else {
        clearFieldError(inputBudgetMax);
      }

      if (hasMinInput) {
        if (minVal === null || minVal < 0) {
          setFieldError(inputBudgetMin, "survey.error.budget_min_invalid");
          valid = false;
        } else if (maxVal !== null && minVal > maxVal) {
          setFieldError(inputBudgetMin, "survey.error.budget_min_exceeds");
          valid = false;
        } else {
          clearFieldError(inputBudgetMin);
        }
      } else {
        clearFieldError(inputBudgetMin);
      }
    } else if (state.currentStep === 2) {
      // Step 2: Usage
      const hasKmInput = inputAnnualKm.value.trim().length > 0;
      const km = parseRawInt(inputAnnualKm.value);
      if (hasKmInput) {
        if (km === null || km < 1000 || km > 200000) {
          setFieldError(inputAnnualKm, "survey.error.annual_km_range", { min: 1000, max: 200000 });
          valid = false;
        } else {
          clearFieldError(inputAnnualKm);
        }
      } else {
        clearFieldError(inputAnnualKm);
      }
    } else if (state.currentStep === 3) {
      // Step 3: Vehicle Specs
      const seatsStr = inputMinSeats.value.trim();
      if (seatsStr) {
        const seats = parseInt(seatsStr, 10);
        if (isNaN(seats) || seats < 2 || seats > 9) {
          setFieldError(inputMinSeats, "survey.error.min_seats_range", { min: 2, max: 9 });
          valid = false;
        } else {
          clearFieldError(inputMinSeats);
        }
      } else {
        clearFieldError(inputMinSeats);
      }
    }

    return valid;
  }

  function validateAllSteps() {
    for (let s = 1; s <= 4; s++) {
      state.currentStep = s;
      if (!validateCurrentStep()) {
        goToStep(s);
        return false;
      }
    }
    state.currentStep = 5;
    return true;
  }

  // =========================================================================
  // Payload Builder conforming to Preference Schema
  // =========================================================================

  function buildPayload() {
    const maxVal = parseRawInt(inputBudgetMax.value);
    const minVal = parseRawInt(inputBudgetMin.value);

    // Usage type
    const selectedUsage = document.querySelector("input[name='usage_type']:checked");
    const usageType = selectedUsage ? selectedUsage.value : null;

    // Annual km
    const annualKm = parseRawInt(inputAnnualKm.value);

    // Transmission
    const selectedTrans = document.querySelector("input[name='transmission']:checked");
    const transmission = selectedTrans && selectedTrans.value ? selectedTrans.value : null;

    // Fuel types
    const fuelTypes = [];
    document.querySelectorAll("input[name='fuel_types']:checked").forEach((cb) => {
      fuelTypes.push(cb.value);
    });

    // Body types
    const bodyTypes = [];
    document.querySelectorAll("input[name='body_types']:checked").forEach((cb) => {
      bodyTypes.push(cb.value);
    });

    // Min seats
    const seatsStr = inputMinSeats.value.trim();
    const minSeats = seatsStr ? parseInt(seatsStr, 10) : null;

    return {
      budget_unlimited: inputBudgetUnlimited.checked,
      budget_max_try: maxVal,
      budget_min_try: minVal,
      usage_type: usageType,
      annual_km: annualKm,
      transmission: transmission,
      fuel_types: fuelTypes,
      body_types: bodyTypes,
      min_seats: minSeats,
      priorities: {
        fuel_economy: state.priorities.fuel_economy || "medium",
        interior_space: state.priorities.interior_space || "medium",
        performance: state.priorities.performance || "medium",
        budget_fit: state.priorities.budget_fit || "medium",
        safety: state.priorities.safety || "medium",
      },
      language: i18n ? i18n.getLanguage() : "tr",
    };
  }

  // =========================================================================
  // Step 5: Render Summary
  // =========================================================================

  function formatTRY(amount) {
    if (amount === null || amount === undefined || isNaN(amount)) return t("survey.summary.not_specified");
    return t("survey.amount.plain", { n: fmtNum(amount) });
  }

  // Option value -> i18n key (same keys as the option cards in survey.html)
  const USAGE_KEYS = {
    city: "survey.usage.city",
    highway: "survey.usage.highway",
    mixed: "survey.usage.mixed",
    family: "survey.usage.family",
  };

  const TRANS_KEYS = {
    manual: "survey.trans.manual",
    automatic: "survey.trans.auto",
  };

  const FUEL_KEYS = {
    petrol: "survey.fuel.petrol",
    diesel: "survey.fuel.diesel",
    hybrid: "survey.fuel.hybrid",
    electric: "survey.fuel.electric",
  };

  const BODY_KEYS = {
    hatchback: "survey.body.hatchback",
    sedan: "survey.body.sedan",
    suv: "survey.body.suv",
    wagon: "survey.body.wagon",
    mpv: "survey.body.mpv",
  };

  const PRIO_KEYS = {
    none: "survey.summary.prio_none",
    low: "survey.summary.prio_low",
    medium: "survey.summary.prio_medium",
    high: "survey.summary.prio_high",
  };

  function budgetMaxText(pref, fallback) {
    if (pref.budget_unlimited) return t("survey.summary.unlimited");
    return pref.budget_max_try != null ? formatTRY(pref.budget_max_try) : fallback;
  }

  function labelFor(keys, value) {
    return keys[value] ? t(keys[value]) : value;
  }

  function renderSummary() {
    if (!i18nReady) return;
    const payload = buildPayload();
    const notSpecified = t("survey.summary.not_specified");
    const anyValue = t("survey.summary.any");

    // Budget
    document.getElementById("sumBudgetMax").textContent = budgetMaxText(payload, notSpecified);
    document.getElementById("sumBudgetMin").textContent = payload.budget_min_try !== null ? formatTRY(payload.budget_min_try) : notSpecified;

    // Usage
    document.getElementById("sumUsageType").textContent = payload.usage_type ? labelFor(USAGE_KEYS, payload.usage_type) : notSpecified;
    document.getElementById("sumAnnualKm").textContent = payload.annual_km ? t("survey.summary.km_value", { n: fmtNum(payload.annual_km) }) : notSpecified;

    // Vehicle
    document.getElementById("sumTransmission").textContent = payload.transmission ? labelFor(TRANS_KEYS, payload.transmission) : anyValue;
    document.getElementById("sumFuelTypes").textContent = payload.fuel_types.length > 0 ? payload.fuel_types.map((f) => labelFor(FUEL_KEYS, f)).join(", ") : anyValue;
    document.getElementById("sumBodyTypes").textContent = payload.body_types.length > 0 ? payload.body_types.map((b) => labelFor(BODY_KEYS, b)).join(", ") : anyValue;
    document.getElementById("sumMinSeats").textContent = payload.min_seats ? t("survey.summary.min_seats_value", { n: fmtNum(payload.min_seats) }) : anyValue;

    // Priorities
    document.getElementById("sumPrioFuel").textContent = labelFor(PRIO_KEYS, payload.priorities.fuel_economy);
    document.getElementById("sumPrioSpace").textContent = labelFor(PRIO_KEYS, payload.priorities.interior_space);
    document.getElementById("sumPrioPerf").textContent = labelFor(PRIO_KEYS, payload.priorities.performance);
    document.getElementById("sumPrioBudget").textContent = labelFor(PRIO_KEYS, payload.priorities.budget_fit);
    document.getElementById("sumPrioSafety").textContent = labelFor(PRIO_KEYS, payload.priorities.safety);
  }

  // =========================================================================
  // Draft Persistence (sessionStorage)
  // =========================================================================

  function saveDraft() {
    try {
      const draft = {
        budget_unlimited: inputBudgetUnlimited.checked,
        budget_max_try: parseRawInt(inputBudgetMax.value),
        budget_min_try: parseRawInt(inputBudgetMin.value),
        usage_type: (document.querySelector("input[name='usage_type']:checked") || {}).value || "",
        annual_km: parseRawInt(inputAnnualKm.value),
        transmission: (document.querySelector("input[name='transmission']:checked") || {}).value || "",
        fuel_types: Array.from(document.querySelectorAll("input[name='fuel_types']:checked")).map((cb) => cb.value),
        body_types: Array.from(document.querySelectorAll("input[name='body_types']:checked")).map((cb) => cb.value),
        min_seats: inputMinSeats.value ? parseInt(inputMinSeats.value, 10) : null,
        priorities: { ...state.priorities },
      };
      sessionStorage.setItem(STORAGE_KEY_DRAFT, JSON.stringify(draft));
    } catch (e) {
      // Storage access blocked or quota exceeded
    }
  }

  function restoreDraft() {
    try {
      const raw = sessionStorage.getItem(STORAGE_KEY_DRAFT);
      if (!raw) return;
      applyDraft(JSON.parse(raw));
    } catch (e) {
      // Draft parse error, ignore
    }
  }

  // Put every form field back to its default (empty / "Fark etmez" / "Orta").
  function resetFormFields() {
    [inputBudgetMax, inputBudgetMin, inputAnnualKm, inputMinSeats].forEach((input) => {
      input.value = "";
      clearFieldError(input);
    });
    previewBudgetMax.textContent = "";
    previewBudgetMin.textContent = "";
    setBudgetUnlimited(false);
    form.querySelectorAll(".option-card").forEach((card) => {
      card.querySelector("input").checked = false;
      card.classList.remove("selected");
    });
    const anyTrans = form.querySelector("input[name='transmission'][value='']");
    anyTrans.checked = true;
    anyTrans.closest(".option-card").classList.add("selected");
    Object.keys(state.priorities).forEach((k) => setPriority(k, "medium"));
  }

  function setPriority(field, value) {
    state.priorities[field] = value;
    const group = document.querySelector(`.priority-btn-group[data-field='${field}']`);
    if (!group) return;
    group.querySelectorAll(".priority-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.value === value);
    });
  }

  function checkOption(name, value) {
    const input = form.querySelector(`input[name='${name}'][value='${value}']`);
    if (!input) return;
    input.checked = true;
    input.closest(".option-card").classList.add("selected");
  }

  // Fill the form from a draft object (same shape saveDraft() writes).
  function applyDraft(draft) {
    resetFormFields();

    if (draft.budget_max_try !== undefined && draft.budget_max_try !== null && draft.budget_max_try !== "") {
      inputBudgetMax.value = formatThousand(draft.budget_max_try);
      updateBudgetPreview(inputBudgetMax, previewBudgetMax);
    }
    if (draft.budget_min_try !== undefined && draft.budget_min_try !== null && draft.budget_min_try !== "") {
      inputBudgetMin.value = formatThousand(draft.budget_min_try);
      updateBudgetPreview(inputBudgetMin, previewBudgetMin);
    }
    if (draft.budget_unlimited) setBudgetUnlimited(true);
    if (draft.usage_type) checkOption("usage_type", draft.usage_type);
    if (draft.annual_km !== undefined && draft.annual_km !== null && draft.annual_km !== "") {
      inputAnnualKm.value = formatThousand(draft.annual_km);
    }
    if (draft.transmission) {
      const target = form.querySelector(`input[name='transmission'][value='${draft.transmission}']`);
      if (target) {
        form.querySelectorAll("input[name='transmission']").forEach((item) => item.closest(".option-card").classList.remove("selected"));
        checkOption("transmission", draft.transmission);
      }
    }
    if (Array.isArray(draft.fuel_types)) draft.fuel_types.forEach((val) => checkOption("fuel_types", val));
    if (Array.isArray(draft.body_types)) draft.body_types.forEach((val) => checkOption("body_types", val));
    if (draft.min_seats !== undefined && draft.min_seats !== null) inputMinSeats.value = draft.min_seats;
    if (draft.priorities && typeof draft.priorities === "object") {
      Object.keys(draft.priorities).forEach((k) => setPriority(k, draft.priorities[k]));
    }
  }

  // =========================================================================
  // Alert & Feedback Box
  // =========================================================================

  // The visible alert is kept as { build, type, showContinueBtn } so it can be
  // drawn again in another language. build(container) fills the message with
  // DOM nodes (text only, never innerHTML).
  let currentAlert = null;

  function clearAlert() {
    currentAlert = null;
    surveyAlert.style.display = "none";
    surveyAlert.className = "alert-box";
    alertMessage.replaceChildren();
    alertActions.style.display = "none";
  }

  function renderAlert() {
    if (!currentAlert) return;
    surveyAlert.className = `alert-box alert-${currentAlert.type}`;
    alertMessage.replaceChildren();
    currentAlert.build(alertMessage);
    alertActions.style.display = currentAlert.showContinueBtn ? "flex" : "none";
    surveyAlert.style.display = "block";
  }

  function showAlert(build, type, showContinueBtn) {
    currentAlert = { build: build, type: type, showContinueBtn: showContinueBtn };
    renderAlert();
    surveyAlert.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function setSubmitLabel(key) {
    // data-i18n keeps the label in the right language if the user switches while saving.
    btnSubmit.setAttribute("data-i18n", key);
    btnSubmit.textContent = t(key);
  }

  // =========================================================================
  // API Submission (POST /api/preferences/form)
  // =========================================================================

  const SUBMIT_TIMEOUT_MS = 15000;

  async function submitPreferences() {
    clearAlert();
    btnSubmit.disabled = true;
    setSubmitLabel("survey.btn_saving");

    const payload = buildPayload();

    // Without a timeout a stalled connection would leave the button disabled on "Saving..." forever;
    // aborting lands in the catch block below, which re-enables the button and offers the local fallback.
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), SUBMIT_TIMEOUT_MS);

    try {
      const response = await fetch("/api/preferences/form", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
        signal: controller.signal,
      });
      clearTimeout(timeoutId);

      if (response.ok) {
        // HTTP 200 OK
        const validatedPref = await response.json();
        sessionStorage.setItem(STORAGE_KEY_PREFERENCE, JSON.stringify(validatedPref));
        sessionStorage.removeItem(STORAGE_KEY_DRAFT);
        // Automatic redirect on 200 OK
        window.location.href = "results.html";
        return;
      }

      if (response.status === 422) {
        // HTTP 422 Unprocessable Entity (FastAPI validation error)
        btnSubmit.disabled = false;
        setSubmitLabel("survey.btn_submit");
        const errData = await response.json();
        render422Errors(errData);
        return;
      }

      // Other HTTP error (e.g. 404 Not Found before T12 is implemented)
      throw new Error(`HTTP ${response.status}`);
    } catch (err) {
      clearTimeout(timeoutId);
      console.warn("AutoMatch: /api/preferences/form unavailable or network error. Falling back to local storage.", err);

      // Graceful fallback: save validated local payload to sessionStorage
      sessionStorage.setItem(STORAGE_KEY_PREFERENCE, JSON.stringify(payload));
      sessionStorage.removeItem(STORAGE_KEY_DRAFT);

      btnSubmit.disabled = false;
      setSubmitLabel("survey.btn_submit");

      showAlert(
        function (box) {
          const label = document.createElement("strong");
          label.textContent = t("survey.alert.info_label");
          box.append(label, " ", t("survey.alert.api_unavailable"));
        },
        "warning",
        true // Show the "continue to results" button
      );
    }
  }

  function render422Errors(errData) {
    showAlert(build422(errData), "danger", false);
  }

  // Returns a builder that fills an alert box with the 422 detail list.
  function build422(errData) {
    return function (box) {
        const heading = document.createElement("strong");
        const list = document.createElement("ul");
        heading.textContent = t("survey.alert.fix_errors");

        if (Array.isArray(errData.detail)) {
          errData.detail.forEach((item) => {
            const fieldName = Array.isArray(item.loc) ? item.loc[item.loc.length - 1] : t("survey.alert.form_field");
            const code = document.createElement("code");
            const li = document.createElement("li");
            code.textContent = fieldName;
            li.append(code, `: ${item.msg}`);
            list.appendChild(li);
          });
        } else {
          const li = document.createElement("li");
          li.textContent = errData.detail || t("survey.alert.validation_error");
          list.appendChild(li);
        }
        box.append(heading, list);
    };
  }

  // =========================================================================
  // Free-text tab (POST /api/preferences/text, FR-04 / FR-05)
  // =========================================================================

  const FT_MAX = 2000;
  const ft = {
    result: null, // TextExtractionResult from the API
    answers: {}, // follow-up answers by field: number|null, "value" or ["value", ...]
    errors: {}, // follow-up errors by field: { key, params }
    textError: null, // i18n key of the textarea error
    extracting: false,
    confirming: false,
  };

  const ftText = document.getElementById("ftText");
  const ftCounter = document.getElementById("ftCounter");
  const ftTextError = document.getElementById("ftTextError");
  const btnExtract = document.getElementById("btnExtract");
  const ftResult = document.getElementById("ftResult");
  const ftCardTitle = document.getElementById("ftCardTitle");
  const ftMethod = document.getElementById("ftMethod");
  const ftCardEmpty = document.getElementById("ftCardEmpty");
  const ftCardBody = document.getElementById("ftCardBody");
  const ftFollowUp = document.getElementById("ftFollowUp");
  const ftQuestions = document.getElementById("ftQuestions");
  const btnFtConfirm = document.getElementById("btnFtConfirm");
  const btnFtEdit = document.getElementById("btnFtEdit");
  const ftAlert = document.getElementById("ftAlert");
  const ftAlertMessage = document.getElementById("ftAlertMessage");
  const ftAlertActions = document.getElementById("ftAlertActions");

  function currentLang() {
    return i18n ? i18n.getLanguage() : "tr";
  }

  // Pick "<base>_tr" / "<base>_en" for the selected language.
  function localized(obj, base) {
    const value = obj[base + (currentLang() === "en" ? "_en" : "_tr")];
    return value || obj[base] || "";
  }

  function setLabel(button, key) {
    // data-i18n keeps the label in the right language if the user switches meanwhile.
    button.setAttribute("data-i18n", key);
    button.textContent = t(key);
  }

  // --- alert box of the free-text tab (same markup/behaviour as the form's) ---
  let ftCurrentAlert = null;

  function ftClearAlert() {
    ftCurrentAlert = null;
    ftAlert.style.display = "none";
    ftAlert.className = "alert-box";
    ftAlertMessage.replaceChildren();
    ftAlertActions.style.display = "none";
  }

  function ftRenderAlert() {
    if (!ftCurrentAlert) return;
    ftAlert.className = `alert-box alert-${ftCurrentAlert.type}`;
    ftAlertMessage.replaceChildren();
    ftCurrentAlert.build(ftAlertMessage);
    ftAlertActions.style.display = ftCurrentAlert.showContinueBtn ? "flex" : "none";
    ftAlert.style.display = "block";
  }

  function ftShowAlert(build, type, showContinueBtn) {
    ftCurrentAlert = { build: build, type: type, showContinueBtn: showContinueBtn };
    ftRenderAlert();
    ftAlert.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function ftShowMessage(key, type) {
    ftShowAlert(
      function (box) {
        box.append(t(key));
      },
      type,
      false
    );
  }

  // --- merged draft: extracted preference + follow-up answers ---
  function questionFor(field) {
    return ft.result.follow_up_questions.find((q) => q.field === field);
  }

  function ftMergedDraft() {
    const draft = JSON.parse(JSON.stringify(ft.result.preference));
    Object.keys(ft.answers).forEach((field) => {
      const q = questionFor(field);
      if (!q) return;
      const answer = ft.answers[field];
      if (q.input_type === "number") {
        draft[field] = answer;
      } else if (q.input_type === "choice") {
        // "any" means no preference -> null
        draft[field] = answer === undefined || answer === "any" ? null : answer;
      } else {
        // multi_choice: "any" means no preference -> []
        draft[field] = Array.isArray(answer) && answer.indexOf("any") === -1 ? answer.slice() : [];
      }
    });
    return draft;
  }

  function hasAnyValue(draft) {
    const p = draft.priorities || {};
    return (
      !!draft.budget_unlimited ||
      draft.budget_max_try != null ||
      draft.budget_min_try != null ||
      draft.usage_type != null ||
      draft.annual_km != null ||
      draft.transmission != null ||
      draft.min_seats != null ||
      (draft.fuel_types || []).length > 0 ||
      (draft.body_types || []).length > 0 ||
      Object.keys(p).some((k) => p[k] !== "medium")
    );
  }

  // --- "Anladığımız tercihler" card ---
  function ftAddRow(parent, labelKey, value) {
    const row = document.createElement("div");
    const label = document.createElement("span");
    const val = document.createElement("span");
    row.className = "summary-item";
    label.className = "summary-item-label";
    val.className = "summary-item-val";
    label.textContent = t(labelKey);
    val.textContent = value;
    row.append(label, val);
    parent.appendChild(row);
  }

  function renderFtCard() {
    if (!ft.result) return;
    const d = ftMergedDraft();
    const notSpecified = t("survey.summary.not_specified");
    const anyValue = t("survey.summary.any");
    const methodName = t(ft.result.method === "ai" ? "survey.freeText.methodAi" : "survey.freeText.methodRule");

    ftMethod.textContent = t("survey.freeText.method", { method: methodName });
    ftCardEmpty.hidden = hasAnyValue(d);
    ftCardBody.replaceChildren();

    ftAddRow(ftCardBody, "survey.summary.budget_max", budgetMaxText(d, notSpecified));
    ftAddRow(ftCardBody, "survey.summary.budget_min", d.budget_min_try != null ? formatTRY(d.budget_min_try) : notSpecified);
    ftAddRow(ftCardBody, "survey.summary.usage_type", d.usage_type ? labelFor(USAGE_KEYS, d.usage_type) : notSpecified);
    ftAddRow(ftCardBody, "survey.summary.annual_km", d.annual_km ? t("survey.summary.km_value", { n: fmtNum(d.annual_km) }) : notSpecified);
    ftAddRow(ftCardBody, "survey.summary.transmission", d.transmission ? labelFor(TRANS_KEYS, d.transmission) : anyValue);
    ftAddRow(ftCardBody, "survey.summary.fuel_types", d.fuel_types.length ? d.fuel_types.map((f) => labelFor(FUEL_KEYS, f)).join(", ") : anyValue);
    ftAddRow(ftCardBody, "survey.summary.body_types", d.body_types.length ? d.body_types.map((b) => labelFor(BODY_KEYS, b)).join(", ") : anyValue);
    ftAddRow(ftCardBody, "survey.summary.min_seats", d.min_seats ? t("survey.summary.min_seats_value", { n: fmtNum(d.min_seats) }) : anyValue);

    // Only priorities that differ from the default are worth showing.
    const prioLabels = {
      fuel_economy: "survey.summary.prio_fuel",
      interior_space: "survey.summary.prio_space",
      performance: "survey.summary.prio_perf",
      budget_fit: "survey.summary.prio_budget",
      safety: "survey.summary.prio_safety",
    };
    Object.keys(prioLabels).forEach((field) => {
      const level = (d.priorities || {})[field];
      if (level && level !== "medium") ftAddRow(ftCardBody, prioLabels[field], labelFor(PRIO_KEYS, level));
    });
  }

  // --- follow-up questions ---
  function ftErrorEl(field) {
    return document.getElementById("ftError_" + field);
  }

  function ftSetError(field, key, params) {
    ft.errors[field] = { key: key, params: params };
    const el = ftErrorEl(field);
    if (el) el.textContent = errorText(ft.errors[field]);
    const input = document.getElementById("ftInput_" + field);
    if (input) input.classList.add("has-error");
  }

  function ftClearError(field) {
    delete ft.errors[field];
    const el = ftErrorEl(field);
    if (el) el.textContent = "";
    const input = document.getElementById("ftInput_" + field);
    if (input) input.classList.remove("has-error");
  }

  function syncSelected(group) {
    group.querySelectorAll(".option-card").forEach((card) => {
      card.classList.toggle("selected", card.querySelector("input").checked);
    });
  }

  function buildNumberQuestion(q, wrap) {
    const inputId = "ftInput_" + q.field;
    const label = document.createElement("label");
    const input = document.createElement("input");
    const preview = document.createElement("div");
    label.className = "form-label";
    label.htmlFor = inputId;
    label.textContent = localized(q, "question");
    input.type = "text";
    input.inputMode = "numeric";
    input.id = inputId;
    input.className = "form-input";
    input.autocomplete = "off";
    input.placeholder = t(q.field === "annual_km" ? "survey.annual_km.placeholder" : "survey.budget_max.placeholder");
    preview.className = "form-preview";
    preview.setAttribute("aria-live", "polite");

    const answered = ft.answers[q.field];
    if (answered != null) input.value = formatThousand(answered);
    const isBudget = q.field === "budget_max_try";
    if (isBudget) updateBudgetPreview(input, preview);

    attachThousandFormatting(input, isBudget ? preview : null, function () {
      ft.answers[q.field] = parseRawInt(this.value);
      ftClearError(q.field);
      renderFtCard();
    });
    wrap.append(label, input);
    if (isBudget) wrap.appendChild(preview);
  }

  function buildChoiceQuestion(q, wrap, multi) {
    const group = document.createElement("div");
    group.className = "option-grid";
    if (!multi) group.setAttribute("role", "radiogroup");
    group.setAttribute("aria-labelledby", "ftLegend_" + q.field);
    const answered = ft.answers[q.field];

    q.options.forEach((opt) => {
      const card = document.createElement("label");
      const input = document.createElement("input");
      const text = document.createElement("span");
      card.className = "option-card";
      input.type = multi ? "checkbox" : "radio";
      input.name = "ft_" + q.field;
      input.value = opt.value;
      input.checked = multi ? Array.isArray(answered) && answered.indexOf(opt.value) !== -1 : answered === opt.value;
      text.textContent = localized(opt, "label");
      card.append(input, text);
      group.appendChild(card);

      input.addEventListener("change", function () {
        if (multi) {
          if (this.checked && opt.value === "any") {
            group.querySelectorAll("input").forEach((other) => {
              if (other !== this) other.checked = false;
            });
          } else if (this.checked) {
            group.querySelectorAll("input").forEach((other) => {
              if (other.value === "any") other.checked = false;
            });
          }
          ft.answers[q.field] = Array.from(group.querySelectorAll("input:checked")).map((i) => i.value);
        } else {
          ft.answers[q.field] = this.value;
        }
        syncSelected(group);
        renderFtCard();
      });
    });
    syncSelected(group);
    wrap.appendChild(group);
  }

  function renderFtQuestions() {
    ftQuestions.replaceChildren();
    const questions = ft.result ? ft.result.follow_up_questions : [];
    ftFollowUp.hidden = questions.length === 0;

    questions.forEach((q) => {
      const isNumber = q.input_type === "number";
      const wrap = document.createElement(isNumber ? "div" : "fieldset");
      wrap.className = "ft-question form-group";
      if (!isNumber) {
        const legend = document.createElement("legend");
        legend.className = "form-label";
        legend.id = "ftLegend_" + q.field;
        legend.textContent = localized(q, "question");
        wrap.appendChild(legend);
      }
      if (isNumber) buildNumberQuestion(q, wrap);
      else buildChoiceQuestion(q, wrap, q.input_type === "multi_choice");

      const err = document.createElement("div");
      err.className = "form-error";
      err.id = "ftError_" + q.field;
      err.setAttribute("aria-live", "polite");
      wrap.appendChild(err);
      ftQuestions.appendChild(wrap);
      if (ft.errors[q.field]) ftSetError(q.field, ft.errors[q.field].key, ft.errors[q.field].params);
    });
  }

  function renderFtCounter() {
    ftCounter.textContent = t("survey.freeText.counter", { n: fmtNum(ftText.value.length), max: fmtNum(FT_MAX) });
  }

  function renderFtTextError() {
    ftTextError.textContent = ft.textError ? t(ft.textError.key, ft.textError.params) : "";
    ftText.classList.toggle("has-error", !!ft.textError);
  }

  // Draw everything of the free-text tab that depends on the language.
  // The entered text and the answers live in ftText / ft.answers and are kept.
  function renderFreeText() {
    if (!i18nReady) return;
    renderFtCounter();
    renderFtTextError();
    if (ft.result) {
      renderFtCard();
      renderFtQuestions();
    }
    if (ft.extracting) setLabel(btnExtract, "survey.freeText.extracting");
    if (ft.confirming) setLabel(btnFtConfirm, "survey.btn_saving");
    ftRenderAlert();
  }

  async function extractPreferences() {
    if (ft.extracting || ft.confirming) return;
    ftClearAlert();
    const text = ftText.value.trim();
    if (!text) {
      ft.textError = { key: "survey.freeText.errorEmpty" };
      renderFtTextError();
      ftText.focus();
      return;
    }
    if (text.length > FT_MAX) {
      ft.textError = { key: "survey.freeText.errorTooLong", params: { max: fmtNum(FT_MAX) } };
      renderFtTextError();
      return;
    }
    ft.textError = null;
    renderFtTextError();

    ft.extracting = true;
    btnExtract.disabled = true;
    setLabel(btnExtract, "survey.freeText.extracting");

    try {
      const response = await fetch("/api/preferences/text", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: text, language: currentLang() }),
      });

      if (response.status === 422) {
        ftShowAlert(build422(await response.json()), "danger", false);
        return;
      }
      if (!response.ok) throw new Error(`HTTP ${response.status}`);

      const data = await response.json();
      if (!data || typeof data.preference !== "object" || data.preference === null) {
        throw new Error("Unexpected response shape");
      }
      data.follow_up_questions = Array.isArray(data.follow_up_questions) ? data.follow_up_questions : [];
      ft.result = data;
      ft.answers = {};
      ft.errors = {};
      ftResult.hidden = false;
      renderFtCard();
      renderFtQuestions();
      ftCardTitle.focus();
      ftCardTitle.scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (err) {
      console.warn("AutoMatch: /api/preferences/text failed.", err);
      ftShowMessage("survey.freeText.extractFailed", "danger");
    } finally {
      ft.extracting = false;
      btnExtract.disabled = false;
      setLabel(btnExtract, "survey.freeText.btnExtract");
    }
  }

  // --- confirm / edit in form ---
  function ftPayload(d) {
    const nz = (v) => (v === undefined ? null : v);
    return {
      budget_unlimited: !!d.budget_unlimited,
      budget_max_try: nz(d.budget_max_try),
      budget_min_try: nz(d.budget_min_try),
      usage_type: nz(d.usage_type),
      annual_km: nz(d.annual_km),
      transmission: nz(d.transmission),
      fuel_types: d.fuel_types || [],
      body_types: d.body_types || [],
      min_seats: nz(d.min_seats),
      priorities: Object.assign(
        { fuel_economy: "medium", interior_space: "medium", performance: "medium", budget_fit: "medium", safety: "medium" },
        d.priorities || {}
      ),
      language: currentLang(),
    };
  }

  // Budget is required; the other numbers must be in range. Errors go under the question.
  function ftValidate() {
    const d = ftMergedDraft();
    Object.keys(ft.errors).forEach(ftClearError);
    let firstField = null;
    const fail = (field, key, params) => {
      if (questionFor(field)) {
        ftSetError(field, key, params);
        if (!firstField) firstField = field;
      } else {
        // No question was offered for this field: show the error in the alert box.
        ftShowAlert(function (box) { box.append(t(key, params)); }, "danger", false);
      }
    };

    if (d.budget_unlimited) {
      // No limit: there is no maximum to check.
    } else if (d.budget_max_try == null) fail("budget_max_try", "survey.error.budget_max_required");
    else if (d.budget_max_try <= 0) fail("budget_max_try", "survey.error.budget_max_positive");
    if (d.annual_km != null && (d.annual_km < 1000 || d.annual_km > 200000)) {
      fail("annual_km", "survey.error.annual_km_range", { min: 1000, max: 200000 });
    }
    if (firstField) {
      const input = document.getElementById("ftInput_" + firstField);
      if (input) input.focus();
      return false;
    }
    const budgetOk = d.budget_unlimited || (d.budget_max_try != null && d.budget_max_try > 0);
    return budgetOk && !ftCurrentAlert;
  }

  async function confirmFreeText() {
    if (!ft.result || ft.extracting || ft.confirming) return;
    ftClearAlert();
    if (!ftValidate()) return;
    const payload = ftPayload(ftMergedDraft());

    ft.confirming = true;
    btnFtConfirm.disabled = true;
    btnFtEdit.disabled = true;
    setLabel(btnFtConfirm, "survey.btn_saving");
    let redirecting = false;

    try {
      const response = await fetch("/api/preferences/form", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (response.ok) {
        // Validated + normalised preference from the API
        sessionStorage.setItem(STORAGE_KEY_PREFERENCE, JSON.stringify(await response.json()));
        sessionStorage.removeItem(STORAGE_KEY_DRAFT);
        redirecting = true;
        window.location.href = "results.html";
        return;
      }
      if (response.status === 422) {
        ftShowAlert(build422(await response.json()), "danger", false);
        return;
      }
      throw new Error(`HTTP ${response.status}`);
    } catch (err) {
      console.warn("AutoMatch: /api/preferences/form unavailable or network error. Falling back to local storage.", err);
      // Same fallback as the form: keep the merged preference locally.
      sessionStorage.setItem(STORAGE_KEY_PREFERENCE, JSON.stringify(payload));
      sessionStorage.removeItem(STORAGE_KEY_DRAFT);
      ftShowAlert(
        function (box) {
          const label = document.createElement("strong");
          label.textContent = t("survey.alert.info_label");
          box.append(label, " ", t("survey.alert.api_unavailable"));
        },
        "warning",
        true
      );
    } finally {
      ft.confirming = false;
      if (!redirecting) {
        btnFtConfirm.disabled = false;
        btnFtEdit.disabled = false;
        setLabel(btnFtConfirm, "survey.freeText.btnConfirm");
      }
    }
  }

  // Fill the 5-step form with the extracted + answered values and switch to it.
  function editInForm() {
    if (!ft.result) return;
    const d = ftPayload(ftMergedDraft());
    applyDraft({
      budget_unlimited: d.budget_unlimited,
      budget_max_try: d.budget_max_try,
      budget_min_try: d.budget_min_try,
      usage_type: d.usage_type || "",
      annual_km: d.annual_km,
      transmission: d.transmission || "",
      fuel_types: d.fuel_types,
      body_types: d.body_types,
      min_seats: d.min_seats,
      priorities: d.priorities,
    });
    saveDraft();
    clearAlert();
    selectTab("form", false);
    goToStep(1);
  }

  function setupFreeText() {
    ftText.addEventListener("input", function () {
      if (ft.textError) {
        ft.textError = null;
        renderFtTextError();
      }
      renderFtCounter();
    });
    btnExtract.addEventListener("click", extractPreferences);
    btnFtConfirm.addEventListener("click", confirmFreeText);
    btnFtEdit.addEventListener("click", editInForm);
  }

  // Run init on script execution or load
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
