/* AutoMatch - local car illustrations (original SVG artwork, no photos, no external requests).
   AutoMatchCarArt.create(vehicle) returns a decorative <div class="car-art"> holding a side-view
   car for the vehicle's body type, tinted by a colour picked deterministically from brand + model. */
(function () {
  "use strict";

  var NS = "http://www.w3.org/2000/svg";

  // Body outline, glass area and wheel size per body type. The car faces right.
  var SHAPES = {
    hatchback: {
      body: "M14 76 V62 Q14 56 20 52 L50 31 Q56 22 70 22 H130 Q142 22 150 28 L176 46 L220 52 Q234 55 234 66 V76 Z",
      glass: "M62 31 L50 46 H104 V26 H71 Q66 26 62 31 Z M110 26 V46 H166 L142 29 Q138 26 132 26 Z",
      wheel: 15
    },
    sedan: {
      body: "M8 76 V60 Q8 54 16 52 L44 50 L66 29 Q70 25 78 25 H126 Q134 25 140 30 L166 49 L218 54 Q232 57 232 66 V76 Z",
      glass: "M72 31 L58 49 H104 V27 H79 Q75 27 72 31 Z M110 27 V49 H162 L138 31 Q136 27 130 27 Z",
      wheel: 15
    },
    suv: {
      body: "M10 78 V50 Q10 44 18 42 L42 40 L54 20 Q58 15 66 15 H148 Q156 15 162 20 L186 42 L222 48 Q236 51 236 64 V78 Z",
      glass: "M62 22 L50 40 H104 V20 H67 Q64 20 62 22 Z M110 20 V40 H178 L154 21 Q152 20 148 20 Z",
      wheel: 17
    },
    wagon: {
      body: "M8 76 V58 Q8 52 16 50 L36 46 L50 27 Q54 22 62 22 H150 Q158 22 164 28 L186 48 L220 54 Q232 57 232 66 V76 Z",
      glass: "M58 29 L46 46 H94 V27 H63 Q60 27 58 29 Z M100 27 V46 H108 V27 Z M114 27 V46 H176 L152 28 Q150 27 146 27 Z",
      wheel: 15
    },
    mpv: {
      body: "M10 78 V48 Q10 42 18 40 L38 36 L52 15 Q56 11 64 11 H148 Q158 11 164 17 L188 42 L222 50 Q236 53 236 66 V78 Z",
      glass: "M60 17 L47 37 H100 V15 H65 Q62 15 60 17 Z M106 15 V37 H178 L156 18 Q154 15 148 15 Z",
      wheel: 15
    }
  };

  // Calm, slightly desaturated paint colours that sit well on a warm grey tile.
  var PAINTS = ["#c0472f", "#2f6fb0", "#d38a2e", "#4f8a6c", "#8c9ba6", "#26343b", "#c9b88a", "#7a5aa0", "#b8323f", "#2a8a93"];

  function hash(text) {
    var h = 0;
    for (var i = 0; i < text.length; i += 1) h = (h * 31 + text.charCodeAt(i)) >>> 0;
    return h;
  }

  function svgEl(name, attrs) {
    var node = document.createElementNS(NS, name);
    Object.keys(attrs || {}).forEach(function (key) { node.setAttribute(key, attrs[key]); });
    return node;
  }

  function wheel(svg, cx, cy, radius) {
    svg.appendChild(svgEl("circle", { cx: cx, cy: cy, r: radius + 4, fill: "#10181b", opacity: "0.55" }));
    svg.appendChild(svgEl("circle", { cx: cx, cy: cy, r: radius, fill: "#12181b" }));
    svg.appendChild(svgEl("circle", { cx: cx, cy: cy, r: radius * 0.6, fill: "#d3d9dc" }));
    svg.appendChild(svgEl("circle", { cx: cx, cy: cy, r: radius * 0.42, fill: "#8d989d" }));
    svg.appendChild(svgEl("circle", { cx: cx, cy: cy, r: radius * 0.16, fill: "#12181b" }));
  }

  function create(vehicle) {
    var shape = SHAPES[vehicle.body_type] || SHAPES.hatchback;
    var paint = PAINTS[hash((vehicle.brand || "") + (vehicle.model || "")) % PAINTS.length];
    var wrap = document.createElement("div");
    wrap.className = "car-art";
    wrap.setAttribute("aria-hidden", "true");

    var svg = svgEl("svg", { viewBox: "0 0 244 100", focusable: "false" });
    svg.appendChild(svgEl("ellipse", { cx: 122, cy: 93, rx: 108, ry: 5, fill: "#000", opacity: "0.16" }));
    svg.appendChild(svgEl("path", { d: shape.body, fill: paint }));
    // Shading along the lower body and a window-line highlight give the flat shape some volume.
    svg.appendChild(svgEl("path", { d: "M12 70 H232 V76 H12 Z", fill: "#000", opacity: "0.16" }));
    svg.appendChild(svgEl("path", { d: shape.glass, fill: "#dfeaee", opacity: "0.92" }));
    svg.appendChild(svgEl("path", { d: "M104 48 V74", stroke: "#000", "stroke-opacity": "0.22", "stroke-width": "1.5", fill: "none" }));
    svg.appendChild(svgEl("rect", { x: 226, y: 57, width: 8, height: 5, rx: 2, fill: "#fff3b8" }));
    svg.appendChild(svgEl("rect", { x: 8, y: 56, width: 6, height: 5, rx: 2, fill: "#d23a3a" }));
    var rear = 62;
    var front = 178;
    var cy = 78 - (shape.wheel - 15);
    wheel(svg, rear, cy, shape.wheel);
    wheel(svg, front, cy, shape.wheel);
    wrap.appendChild(svg);
    return wrap;
  }

  // Optional manufacturer photos: img/cars/manifest.json maps "brand-model" -> {file, credit}.
  // attachPhoto() puts the photo into the given tile once the manifest is loaded; the SVG stays
  // as the fallback (missing entry, failed request) and is hidden by CSS only while a photo shows.
  var manifest = null;
  function loadManifest() {
    if (!manifest) {
      manifest = fetch("img/cars/manifest.json", { headers: { Accept: "application/json" } })
        .then(function (response) { return response.ok ? response.json() : null; })
        .then(function (data) { return data && data.images && typeof data.images === "object" ? data.images : {}; })
        .catch(function () { return {}; });
    }
    return manifest;
  }

  function modelSlug(vehicle) {
    return ((vehicle.brand || "") + " " + (vehicle.model || "")).toLowerCase().replace(/\u0131/g, "i")
      .normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
  }

  function attachPhoto(tile, vehicle) {
    return loadManifest().then(function (images) {
      var entry = images[modelSlug(vehicle)];
      if (!entry || typeof entry.file !== "string" || !/^[\w.-]+$/.test(entry.file)) return;
      var img = document.createElement("img");
      img.className = "car-photo";
      img.src = "img/cars/" + entry.file;
      img.alt = ""; // decorative: the card heading already names the car
      img.loading = "lazy";
      img.addEventListener("error", function () { img.remove(); tile.classList.remove("has-photo"); });
      // Blurred copy fills the wide tile so the sharp photo can keep its own proportions.
      var backdrop = document.createElement("img");
      backdrop.className = "car-photo-bg";
      backdrop.src = img.src;
      backdrop.alt = "";
      backdrop.setAttribute("aria-hidden", "true");
      backdrop.addEventListener("error", function () { backdrop.remove(); });
      tile.classList.add("has-photo");
      tile.append(backdrop, img);
      if (typeof entry.credit === "string" && entry.credit.trim()) tile.title = entry.credit;
    });
  }

  window.AutoMatchCarArt = { create: create, attachPhoto: attachPhoto };
})();
