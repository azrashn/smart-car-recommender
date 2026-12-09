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
  }

  /**
   * Attach live thousand formatting with cursor preservation
   */
  function attachThousandFormatting(input, previewEl) {
    if (!input) return;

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
        clearFieldError(this);
        saveDraft();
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

      clearFieldError(this);
      saveDraft();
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
    restoreDraft();
    goToStep(state.currentStep);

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

    // Min seats raw input
    if (inputMinSeats) {
      inputMinSeats.addEventListener("input", function () {
        clearFieldError(this);
        saveDraft();
      });
    }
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
      if (validateAllSteps()) {
        submitPreferences();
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

      if (!hasMaxInput || maxVal === null) {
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
    low: "survey.summary.prio_low",
    medium: "survey.summary.prio_medium",
    high: "survey.summary.prio_high",
  };

  function labelFor(keys, value) {
    return keys[value] ? t(keys[value]) : value;
  }

  function renderSummary() {
    if (!i18nReady) return;
    const payload = buildPayload();
    const notSpecified = t("survey.summary.not_specified");
    const anyValue = t("survey.summary.any");

    // Budget
    document.getElementById("sumBudgetMax").textContent = formatTRY(payload.budget_max_try);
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
      const draft = JSON.parse(raw);

      if (draft.budget_max_try !== undefined && draft.budget_max_try !== null && draft.budget_max_try !== "") {
        inputBudgetMax.value = formatThousand(draft.budget_max_try);
        updateBudgetPreview(inputBudgetMax, previewBudgetMax);
      }
      if (draft.budget_min_try !== undefined && draft.budget_min_try !== null && draft.budget_min_try !== "") {
        inputBudgetMin.value = formatThousand(draft.budget_min_try);
        updateBudgetPreview(inputBudgetMin, previewBudgetMin);
      }

      if (draft.usage_type) {
        const r = document.querySelector(`input[name='usage_type'][value='${draft.usage_type}']`);
        if (r) {
          r.checked = true;
          r.closest(".option-card").classList.add("selected");
        }
      }

      if (draft.annual_km !== undefined && draft.annual_km !== null && draft.annual_km !== "") {
        inputAnnualKm.value = formatThousand(draft.annual_km);
      }

      if (draft.transmission !== undefined) {
        const t = document.querySelector(`input[name='transmission'][value='${draft.transmission}']`);
        if (t) {
          document.querySelectorAll("input[name='transmission']").forEach((item) => item.closest(".option-card").classList.remove("selected"));
          t.checked = true;
          t.closest(".option-card").classList.add("selected");
        }
      }

      if (Array.isArray(draft.fuel_types)) {
        draft.fuel_types.forEach((val) => {
          const cb = document.querySelector(`input[name='fuel_types'][value='${val}']`);
          if (cb) {
            cb.checked = true;
            cb.closest(".option-card").classList.add("selected");
          }
        });
      }

      if (Array.isArray(draft.body_types)) {
        draft.body_types.forEach((val) => {
          const cb = document.querySelector(`input[name='body_types'][value='${val}']`);
          if (cb) {
            cb.checked = true;
            cb.closest(".option-card").classList.add("selected");
          }
        });
      }

      if (draft.min_seats !== undefined) inputMinSeats.value = draft.min_seats;

      if (draft.priorities && typeof draft.priorities === "object") {
        Object.keys(draft.priorities).forEach((k) => {
          const val = draft.priorities[k];
          state.priorities[k] = val;
          const group = document.querySelector(`.priority-btn-group[data-field='${k}']`);
          if (group) {
            group.querySelectorAll(".priority-btn").forEach((b) => {
              if (b.dataset.value === val) b.classList.add("active");
              else b.classList.remove("active");
            });
          }
        });
      }
    } catch (e) {
      // Draft parse error, ignore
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

  async function submitPreferences() {
    clearAlert();
    btnSubmit.disabled = true;
    setSubmitLabel("survey.btn_saving");

    const payload = buildPayload();

    try {
      const response = await fetch("/api/preferences/form", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      });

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
    showAlert(
      function (box) {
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
      },
      "danger",
      false
    );
  }

  // Run init on script execution or load
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
