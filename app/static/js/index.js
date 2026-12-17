/* AutoMatch - home page: live catalogue numbers and a photo showcase.
 * Data comes from GET /api/vehicles and img/cars/manifest.json. Everything is optional:
 * if a request fails the sections simply stay hidden. */
(function () {
  "use strict";

  var SHOWCASE = [
    ["toyota-yaris-cross", "Toyota Yaris Cross"],
    ["peugeot-e-208", "Peugeot e-208"],
    ["skoda-octavia", "Škoda Octavia"],
    ["volkswagen-tiguan", "Volkswagen Tiguan"],
    ["renault-clio", "Renault Clio"],
    ["hyundai-ioniq-6", "Hyundai Ioniq 6"],
    ["bmw-5-serisi", "BMW 5 Serisi"],
    ["togg-t10x", "Togg T10X"]
  ];

  function getJson(url) {
    return fetch(url, { headers: { Accept: "application/json" } }).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    });
  }

  function formatNumber(n) {
    var i18n = window.AutoMatchI18n;
    return i18n && i18n.formatNumber ? i18n.formatNumber(n) : String(n);
  }

  function showShowcase(images) {
    var section = document.querySelector("[data-showcase]");
    var grid = document.querySelector("[data-showcase-grid]");
    if (!section || !grid) return;
    SHOWCASE.forEach(function (row) {
      var entry = images[row[0]];
      if (!entry || typeof entry.file !== "string" || !/^[\w.-]+$/.test(entry.file)) return;
      var item = document.createElement("li");
      var link = document.createElement("a");
      link.className = "showcase-card";
      link.href = "catalog.html";
      var img = document.createElement("img");
      img.src = "img/cars/" + entry.file;
      img.alt = row[1];
      img.loading = "lazy";
      img.width = 800;
      img.height = 500;
      var name = document.createElement("span");
      name.className = "showcase-name";
      name.textContent = row[1];
      link.append(img, name);
      item.appendChild(link);
      grid.appendChild(item);
    });
    if (grid.children.length) section.hidden = false;
  }

  function showStats(models, variants, brands) {
    var section = document.querySelector("[data-stats]");
    if (!section) return;
    var values = { models: models, variants: variants, brands: brands };
    Object.keys(values).forEach(function (key) {
      var node = section.querySelector('[data-stat="' + key + '"]');
      if (node) node.textContent = formatNumber(values[key]);
    });
    section.hidden = false;
  }

  function brandCount(total) {
    var requests = [];
    for (var offset = 0; offset < total; offset += 100) {
      requests.push(getJson("/api/vehicles?limit=100&offset=" + offset));
    }
    return Promise.all(requests).then(function (pages) {
      var brands = {};
      pages.forEach(function (page) { page.items.forEach(function (v) { brands[v.brand] = true; }); });
      return Object.keys(brands).length;
    });
  }

  getJson("img/cars/manifest.json").then(function (data) {
    var images = data && data.images && typeof data.images === "object" ? data.images : {};
    showShowcase(images);
    var models = Object.keys(images).length;
    return getJson("/api/vehicles?limit=1").then(function (first) {
      return brandCount(first.total).then(function (brands) { showStats(models, first.total, brands); });
    });
  }).catch(function () {});
})();
