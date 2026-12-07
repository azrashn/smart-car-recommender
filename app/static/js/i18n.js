/*
 * AutoMatch - i18n (T15). Vanilla JS, no dependencies.
 *
 * HTML:  <h1 data-i18n="results.title">Sonuçlar</h1>
 *        <input data-i18n-attr="placeholder:survey.x;aria-label:survey.y">
 *        <input data-i18n-placeholder="survey.x" data-i18n-aria-label="survey.y">  (shorthand;
 *               supported: placeholder, aria-label, title, alt)
 *        <p data-i18n="a.note" data-i18n-params='{"date":"07.12.2026"}'>  ({date} in the text)
 * JS:    AutoMatchI18n.t("results.count", { n: 3 })
 *
 * The text inside the HTML is only a fallback (Turkish) shown until the JSON
 * is loaded or when a key is missing. Elements added later (cards drawn by
 * results.js, ...) are translated automatically by a MutationObserver.
 * Elements with data-i18n must be leaf elements: their textContent is replaced.
 *
 * Load this script before nav.js (nav.js reads getLanguage() at build time):
 *   <script src="js/i18n.js"></script>
 *
 * Public API: window.AutoMatchI18n = { t, getLanguage, setLanguage, apply,
 *   formatNumber, ready }. After a language change the "automatch:languagechange"
 * event is dispatched on document (detail: { language }).
 */
(function () {
  "use strict";

  var STORAGE_KEY = "automatch.lang";
  var DEFAULT_LANGUAGE = "tr";
  var LANGUAGES = ["tr", "en"];
  var LOCALES = { tr: "tr-TR", en: "en-US" };
  var JSON_BASE = "/i18n/";
  // data-i18n-<name>="key" shorthand: sets the <name> attribute from the key.
  var SHORTHAND_ATTRS = ["placeholder", "aria-label", "title", "alt"];
  var OBSERVED_ATTRS = ["data-i18n", "data-i18n-attr", "data-i18n-params"].concat(
    SHORTHAND_ATTRS.map(function (name) { return "data-i18n-" + name; })
  );
  var ELEMENT_SELECTOR = ["[data-i18n]", "[data-i18n-attr]"].concat(
    SHORTHAND_ATTRS.map(function (name) { return "[data-i18n-" + name + "]"; })
  ).join(", ");

  var dictionaries = {};
  var pending = {};
  var warned = {};
  var memoryLanguage = null;
  var language = DEFAULT_LANGUAGE;
  var changeToken = 0;

  function isSupported(lang) {
    return LANGUAGES.indexOf(lang) !== -1;
  }

  function readStoredLanguage() {
    try {
      var stored = window.localStorage.getItem(STORAGE_KEY);
      if (isSupported(stored)) { return stored; }
    } catch (e) { /* storage unavailable: fall back to memory */ }
    return memoryLanguage;
  }

  function storeLanguage(lang) {
    memoryLanguage = lang;
    try {
      window.localStorage.setItem(STORAGE_KEY, lang);
    } catch (e) { /* in-memory only */ }
  }

  function detectLanguage() {
    var stored = readStoredLanguage();
    if (isSupported(stored)) { return stored; }
    var htmlLang = (document.documentElement.lang || "").toLowerCase().slice(0, 2);
    return isSupported(htmlLang) ? htmlLang : DEFAULT_LANGUAGE;
  }

  function warnOnce(id, message) {
    if (warned[id]) { return; }
    warned[id] = true;
    console.warn("AutoMatchI18n: " + message);
  }

  function lookup(dictionary, key) {
    var node = dictionary;
    var parts = String(key).split(".");
    for (var i = 0; i < parts.length; i++) {
      if (node === null || typeof node !== "object" || !(parts[i] in node)) { return undefined; }
      node = node[parts[i]];
    }
    return typeof node === "string" ? node : undefined;
  }

  function load(lang) {
    if (dictionaries[lang]) { return Promise.resolve(dictionaries[lang]); }
    if (!pending[lang]) {
      pending[lang] = fetch(JSON_BASE + lang + ".json", { headers: { Accept: "application/json" } })
        .then(function (response) {
          if (!response.ok) { throw new Error("HTTP " + response.status); }
          return response.json();
        })
        .then(function (data) {
          dictionaries[lang] = data;
          return data;
        })
        .catch(function (err) {
          console.warn("AutoMatchI18n: could not load " + lang + ".json", err);
          return null;
        })
        .then(function (data) {
          delete pending[lang];
          return data;
        });
    }
    return pending[lang];
  }

  function interpolate(text, params) {
    if (!params) { return text; }
    return text.replace(/\{(\w+)\}/g, function (match, name) {
      return Object.prototype.hasOwnProperty.call(params, name) ? String(params[name]) : match;
    });
  }

  function t(key, params) {
    var dictionary = dictionaries[language];
    var value = dictionary ? lookup(dictionary, key) : undefined;
    if (value === undefined) {
      if (dictionary) { warnOnce("key:" + key, 'missing key "' + key + '" for "' + language + '"'); }
      return String(key);
    }
    return interpolate(value, params);
  }

  // data-i18n-params='{"date":"07.12.2026"}' fills {date} in the text.
  // Broken JSON is ignored (text applied without params) and warned once.
  function readParams(element) {
    var raw = element.getAttribute("data-i18n-params");
    if (!raw) { return null; }
    try {
      var params = JSON.parse(raw);
      if (params !== null && typeof params === "object" && !Array.isArray(params)) { return params; }
    } catch (e) { /* handled below */ }
    warnOnce("params:" + raw, 'invalid data-i18n-params "' + raw + '"');
    return null;
  }

  function translateElement(element) {
    var dictionary = dictionaries[language];
    if (!dictionary) { return; }

    var key = element.getAttribute("data-i18n");
    if (key) {
      var text = lookup(dictionary, key);
      if (text === undefined) {
        warnOnce("key:" + key, 'missing key "' + key + '" for "' + language + '"');
      } else {
        text = interpolate(text, readParams(element));
        if (element.textContent !== text) { element.textContent = text; }
      }
    }

    function setAttributeFromKey(attribute, attrKey) {
      var value = lookup(dictionary, attrKey);
      if (value === undefined) {
        warnOnce("key:" + attrKey, 'missing key "' + attrKey + '" for "' + language + '"');
        return;
      }
      value = interpolate(value, readParams(element));
      if (element.getAttribute(attribute) !== value) { element.setAttribute(attribute, value); }
    }

    var spec = element.getAttribute("data-i18n-attr");
    if (spec) {
      spec.split(";").forEach(function (pair) {
        var index = pair.indexOf(":");
        var attribute = pair.slice(0, index).trim();
        var attrKey = pair.slice(index + 1).trim();
        if (index < 1 || !attrKey) { return; }
        setAttributeFromKey(attribute, attrKey);
      });
    }

    SHORTHAND_ATTRS.forEach(function (name) {
      var shortKey = element.getAttribute("data-i18n-" + name);
      if (shortKey) { setAttributeFromKey(name, shortKey.trim()); }
    });
  }

  function isTranslatable(node) {
    return OBSERVED_ATTRS.some(function (name) { return name !== "data-i18n-params" && node.hasAttribute(name); });
  }

  function apply(root) {
    var scope = root || document;
    if (scope.nodeType === 1 && isTranslatable(scope)) {
      translateElement(scope);
    }
    if (typeof scope.querySelectorAll === "function") {
      Array.prototype.forEach.call(scope.querySelectorAll(ELEMENT_SELECTOR), translateElement);
    }
  }

  function observe() {
    if (typeof MutationObserver !== "function") { return; }
    var observer = new MutationObserver(function (records) {
      records.forEach(function (record) {
        if (record.type === "attributes") {
          translateElement(record.target);
          return;
        }
        // childList: translate the element whose text was replaced, then new subtrees.
        if (record.target.nodeType === 1 && record.target.hasAttribute("data-i18n")) {
          translateElement(record.target);
        }
        Array.prototype.forEach.call(record.addedNodes, function (node) {
          if (node.nodeType === 1) { apply(node); }
        });
      });
    });
    observer.observe(document.documentElement, {
      childList: true,
      subtree: true,
      attributes: true,
      attributeFilter: OBSERVED_ATTRS
    });
  }

  function setLanguage(lang) {
    if (!isSupported(lang)) {
      warnOnce("lang:" + lang, 'unsupported language "' + lang + '"');
      return Promise.resolve(language);
    }
    var token = ++changeToken;
    return load(lang).then(function (dictionary) {
      if (!dictionary) { return language; }          // load failed: keep the current language
      if (token !== changeToken) { return language; } // a newer request won
      var changed = lang !== language;
      language = lang;
      storeLanguage(lang);
      document.documentElement.lang = lang;
      if (changed) {
        apply(document);
        document.dispatchEvent(new CustomEvent("automatch:languagechange", { detail: { language: lang } }));
      }
      return language;
    });
  }

  function formatNumber(value, digits) {
    if (typeof value !== "number" || !isFinite(value)) { return ""; }
    return new Intl.NumberFormat(LOCALES[language], { maximumFractionDigits: digits || 0 }).format(value);
  }

  function domReady() {
    if (document.readyState !== "loading") { return Promise.resolve(); }
    return new Promise(function (resolve) {
      document.addEventListener("DOMContentLoaded", resolve, { once: true });
    });
  }

  language = detectLanguage();
  document.documentElement.lang = language;

  var ready = Promise.all([load(language), domReady()]).then(function () {
    apply(document);
    observe();
  });

  window.AutoMatchI18n = {
    t: t,
    getLanguage: function () { return language; },
    setLanguage: setLanguage,
    apply: apply,
    formatNumber: formatNumber,
    ready: ready
  };
})();
