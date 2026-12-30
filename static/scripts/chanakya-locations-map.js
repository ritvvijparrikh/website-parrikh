(function () {
  var wrap = document.querySelector("[data-chanakya-geo-map]");
  if (!wrap) return;
  var svg = wrap.querySelector("[data-geo-svg]");
  var tooltip = wrap.querySelector("[data-geo-tooltip]");
  if (!svg) return;

  var NS = "http://www.w3.org/2000/svg";
  var W = 1000, H = 580;
  var MIN_LNG = 68.5, MAX_LNG = 89.2;
  var MIN_LAT = 19.4, MAX_LAT = 35.8;

  function project(lat, lng) {
    var x = 40 + ((lng - MIN_LNG) / (MAX_LNG - MIN_LNG)) * (W - 80);
    var y = (H - 40) - ((lat - MIN_LAT) / (MAX_LAT - MIN_LAT)) * (H - 80);
    return [x, y];
  }

  function el(tag, attrs, text) {
    var node = document.createElementNS(NS, tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (k) { node.setAttribute(k, attrs[k]); });
    }
    if (text != null) node.textContent = text;
    return node;
  }

  function ringToPath(ring) {
    var parts = [];
    for (var i = 0; i < ring.length; i++) {
      var pt = project(ring[i][1], ring[i][0]);
      parts.push((i === 0 ? "M" : "L") + pt[0].toFixed(1) + "," + pt[1].toFixed(1));
    }
    parts.push("Z");
    return parts.join(" ");
  }

  Promise.all([
    fetch("/projects/chanakya/data/subcontinent-land.json").then(function (r) { return r.json(); }),
    fetch("/projects/chanakya/data/subcontinent-borders.json").then(function (r) { return r.json(); }),
    fetch("/projects/chanakya/data/locations.json").then(function (r) { return r.json(); })
  ]).then(function (results) {
    var land = results[0];
    var borders = results[1];
    var data = results[2];

    // Clip path & soft river blur filter
    var defs = el("defs");
    var clip = el("clipPath", { id: "cw-geo-clip" });
    clip.appendChild(el("rect", { x: 0, y: 0, width: W, height: H }));
    defs.appendChild(clip);
    var blur = el("filter", { id: "cw-river-blur", x: "-10%", y: "-10%", width: "120%", height: "120%" });
    blur.appendChild(el("feGaussianBlur", { stdDeviation: "2.4" }));
    defs.appendChild(blur);
    svg.appendChild(defs);

    // Subtle ocean/paper ground
    svg.appendChild(el("rect", { x: 0, y: 0, width: W, height: H, class: "cw-geo-sea" }));

    // Base border-free landmass (covers Tibet & surrounding continent)
    var landG = el("g", { class: "cw-geo-land-layer", "clip-path": "url(#cw-geo-clip)" });
    land.features.forEach(function (feat) {
      var dParts = [];
      feat.polygons.forEach(function (poly) {
        poly.forEach(function (ring) {
          dParts.push(ringToPath(ring));
        });
      });
      landG.appendChild(el("path", {
        d: dParts.join(" "),
        class: "cw-geo-land"
      }));
    });
    svg.appendChild(landG);

    // Modern political boundaries: Pakistan -> Nepal -> Official India on top
    var bordersG = el("g", { class: "cw-geo-borders", "clip-path": "url(#cw-geo-clip)" });
    function appendPolys(polys, cls) {
      var dParts = [];
      polys.forEach(function (poly) {
        poly.forEach(function (ring) {
          dParts.push(ringToPath(ring));
        });
      });
      if (dParts.length) {
        bordersG.appendChild(el("path", { d: dParts.join(" "), class: cls }));
      }
    }
    appendPolys(borders.pakistan || [], "cw-geo-border-pak");
    appendPolys(borders.nepal || [], "cw-geo-border-nepal");
    appendPolys(borders.india || [], "cw-geo-border-india");
    svg.appendChild(bordersG);

    // Subtle border-free geographic region labels (no modern political borders)
    var REGIONS = [
      { name: "INDIA", lat: 24.0, lng: 78.2 },
      { name: "PAKISTAN", lat: 28.4, lng: 70.9 },
      { name: "TIBET", lat: 32.8, lng: 84.5 },
      { name: "NEPAL", lat: 28.4, lng: 84.1 }
    ];
    var regionG = el("g", { class: "cw-geo-regions", "clip-path": "url(#cw-geo-clip)" });
    REGIONS.forEach(function (reg) {
      var rp = project(reg.lat, reg.lng);
      regionG.appendChild(el("text", {
        x: rp[0].toFixed(1),
        y: rp[1].toFixed(1),
        "text-anchor": "middle",
        class: "cw-geo-region-label"
      }, reg.name));
    });
    svg.appendChild(regionG);

    // Major Rivers of 4th-century BCE Bharat (lat, lng polylines)
    var RIVERS = [
      { name: "Ganga", modern: "Ganges", labelAt: [26.2, 81.2], pts: [[30.9,78.9],[29.9,78.2],[28.5,78.4],[27.2,79.6],[26.4,80.3],[25.4,81.8],[25.32,83.01],[25.61,85.14],[25.24,86.96],[24.8,87.9],[23.8,88.6]] },
      { name: "Yamuna", modern: "Yamuna", labelAt: [26.8, 78.2], pts: [[31.0,78.4],[29.8,77.6],[28.6,77.2],[27.2,78.0],[26.4,79.2],[25.4,81.8]] },
      { name: "Sona", modern: "Son", labelAt: [24.7, 83.8], pts: [[22.7,81.7],[23.6,81.3],[24.4,82.6],[24.8,84.1],[25.61,85.14]] },
      { name: "Sarayu", modern: "Ghaghara", labelAt: [27.3, 81.5], pts: [[29.2,81.1],[28.2,81.3],[27.51,82.05],[26.8,82.8],[26.1,84.1],[25.75,84.7]] },
      { name: "Sindhu", modern: "Indus", labelAt: [31.3, 70.6], pts: [[34.9,75.5],[35.4,74.6],[34.8,73.1],[33.90,72.24],[32.9,71.5],[31.8,70.9],[30.5,70.8],[29.2,70.6],[27.8,69.5]] },
      { name: "Vitasta", modern: "Jhelum", labelAt: [32.9, 73.1], pts: [[34.08,74.79],[34.2,73.8],[33.5,73.6],[32.93,73.73],[32.2,72.9],[31.2,72.1]] },
      { name: "Asikni", modern: "Chenab", labelAt: [32.1, 74.1], pts: [[32.9,76.4],[32.7,74.8],[32.2,73.9],[31.2,72.1],[29.9,71.2],[29.2,70.6]] },
      { name: "Vipasa", modern: "Beas", labelAt: [31.5, 75.7], pts: [[32.2,77.1],[31.96,77.11],[31.9,76.0],[31.70,75.50],[31.1,74.9]] },
      { name: "Shutudri", modern: "Sutlej", labelAt: [30.7, 75.5], pts: [[31.8,78.5],[31.3,77.2],[31.0,76.2],[31.1,74.9],[30.2,73.6],[29.4,71.5]] }
    ];

    var MODERN_LOC_NAMES = {
      "abhisara": "Poonch & Rajouri",
      "aornos": "Pir-Sar (Shangla)",
      "sakala": "Sialkot",
      "kapisi": "Bagram",
      "sudarshana-girnar": "Junagadh (Girnar)",
      "tosali": "Bhubaneswar (Dhauli)",
      "sohgaura": "Sohgaura (Gorakhpur)",
      "tamralipti": "Tamluk",
      "bharukaccha": "Bharuch",
      "pataliputra": "Patna",
      "rajagriha-girivraja": "Rajgir",
      "pataligrama": "Patna Riverfront",
      "vaishali-vajji": "Vaishali",
      "champa-anga": "Bhagalpur",
      "kashi-varanasi": "Varanasi",
      "shravasti-kosala": "Shravasti",
      "mallarajya": "Kushinagar",
      "ujjayini-avanti": "Ujjain",
      "vindhya-forests": "Vindhya Range",
      "takshashila-taxila": "Taxila",
      "pushkalavati-gandhara": "Charsadda",
      "purushapura": "Peshawar",
      "masakavati": "Swat Valley",
      "paurava-jhelum": "Jhelum",
      "kekaya": "Sargodha",
      "vahika": "Lahore Plains",
      "vipasa": "Beas",
      "malava-kshudraka": "Multan",
      "sindhu-indus": "Attock (Indus)",
      "kasmira": "Kashmir",
      "kuluta": "Kullu",
      "himalayan-foothills": "Uttarakhand",
      "nepala": "Kathmandu"
    };

    var nameMode = "ancient";
    var riverLabels = [];
    var locLabels = [];

    var riversG = el("g", { class: "cw-geo-rivers", "clip-path": "url(#cw-geo-clip)" });
    RIVERS.forEach(function (riv) {
      var d = riv.pts.map(function (pt, idx) {
        var p = project(pt[0], pt[1]);
        return (idx === 0 ? "M" : "L") + p[0].toFixed(1) + "," + p[1].toFixed(1);
      }).join(" ");
      riversG.appendChild(el("path", { d: d, class: "cw-geo-river" }));
      if (riv.labelAt) {
        var lp = project(riv.labelAt[0], riv.labelAt[1]);
        var rLbl = el("text", {
          x: lp[0].toFixed(1),
          y: lp[1].toFixed(1),
          "text-anchor": "middle",
          class: "cw-geo-river-label"
        }, riv.name);
        riverLabels.push({ el: rLbl, ancient: riv.name, modern: riv.modern });
        riversG.appendChild(rLbl);
      }
    });
    svg.appendChild(riversG);

    var bySlug = {};
    data.locations.forEach(function (loc) {
      var pt = project(loc.lat, loc.lng);
      loc._x = pt[0];
      loc._y = pt[1];
      bySlug[loc.slug] = loc;
    });

    // Subtle lat/lng graticule
    var gridG = el("g", { class: "cw-geo-grid" });
    [70, 75, 80, 85, 90].forEach(function (lng) {
      var p1 = project(MIN_LAT, lng), p2 = project(MAX_LAT, lng);
      gridG.appendChild(el("line", { x1: p1[0], y1: p1[1], x2: p2[0], y2: p2[1] }));
      gridG.appendChild(el("text", { x: p1[0], y: H - 14, "text-anchor": "middle", class: "cw-geo-axis" }, lng + "°E"));
    });
    [22, 26, 30, 34].forEach(function (lat) {
      var p1 = project(lat, MIN_LNG), p2 = project(lat, MAX_LNG);
      gridG.appendChild(el("line", { x1: p1[0], y1: p1[1], x2: p2[0], y2: p2[1] }));
      gridG.appendChild(el("text", { x: 16, y: p1[1] + 4, "text-anchor": "start", class: "cw-geo-axis" }, lat + "°N"));
    });
    svg.appendChild(gridG);

    // Highways layer
    var hwG = el("g", { class: "cw-geo-highways" });
    var hwPaths = {};
    data.highways.forEach(function (hw) {
      var pts = hw.stops
        .filter(function (s) { return bySlug[s]; })
        .map(function (s) { return bySlug[s]._x.toFixed(1) + "," + bySlug[s]._y.toFixed(1); });
      if (pts.length < 2) return;
      var poly = el("polyline", {
        points: pts.join(" "),
        class: "cw-geo-highway",
        "data-hw-line": hw.id
      });
      poly.addEventListener("mouseenter", function () {
        if (tooltip) tooltip.textContent = hw.name;
      });
      hwG.appendChild(poly);
      hwPaths[hw.id] = poly;
    });
    svg.appendChild(hwG);

    // Custom label offsets to prevent overlap in dense clusters
    var labelOffsets = {
      "pushkalavati-gandhara": [-10, -10, "end"],
      "purushapura": [-10, 14, "end"],
      "sindhu-indus": [0, 16, "middle"],
      "takshashila-taxila": [10, -8, "start"],
      "paurava-jhelum": [10, -4, "start"],
      "kekaya": [-10, 12, "end"],
      "vaishali-vajji": [0, -11, "middle"],
      "pataliputra": [12, 4, "start"],
      "pataligrama": [-10, 13, "end"],
      "rajagriha-girivraja": [8, 15, "start"]
    };

    // Location pins layer
    var pinsG = el("g", { class: "cw-geo-pins" });
    data.locations.forEach(function (loc) {
      var a = el("a", { href: "/projects/chanakya/where/" + loc.slug + "/", class: "cw-geo-pin-link" });
      var hasSets = loc.sets > 0;
      var r = loc.slug === "pataliputra" ? 8.5 : (hasSets ? 6 : 4.2);
      var circle = el("circle", {
        cx: loc._x.toFixed(1),
        cy: loc._y.toFixed(1),
        r: r,
        class: hasSets ? "cw-geo-pin is-major" : "cw-geo-pin"
      });
      a.appendChild(circle);

      var off = labelOffsets[loc.slug] || [0, -r - 6, "middle"];
      var shortName = loc.name.replace(/\s*\(.*?\)/, "");
      var modernName = MODERN_LOC_NAMES[loc.slug] || shortName;
      var lbl = el("text", {
        x: (loc._x + off[0]).toFixed(1),
        y: (loc._y + off[1]).toFixed(1),
        "text-anchor": off[2],
        class: hasSets ? "cw-geo-label is-major" : "cw-geo-label"
      }, shortName);
      locLabels.push({ el: lbl, ancient: shortName, modern: modernName });
      a.appendChild(lbl);

      a.addEventListener("mouseenter", function () {
        if (tooltip) {
          var setTxt = loc.sets > 0 ? " · " + loc.sets + (loc.sets === 1 ? " set" : " sets") : "";
          var displayName = nameMode === "modern" ? modernName + " (" + shortName + ")" : loc.name;
          tooltip.textContent = displayName + " (" + loc.lat.toFixed(2) + "°N, " + loc.lng.toFixed(2) + "°E" + setTxt + ")";
        }
      });
      pinsG.appendChild(a);
    });
    svg.appendChild(pinsG);

    // Highway row hover -> highlight route on map
    document.querySelectorAll("[data-highway-id]").forEach(function (row) {
      var id = row.getAttribute("data-highway-id");
      row.addEventListener("mouseenter", function () {
        Object.keys(hwPaths).forEach(function (k) {
          hwPaths[k].classList.toggle("is-highlighted", k === id);
          hwPaths[k].classList.toggle("is-dimmed", k !== id);
        });
      });
      row.addEventListener("mouseleave", function () {
        Object.keys(hwPaths).forEach(function (k) {
          hwPaths[k].classList.remove("is-highlighted", "is-dimmed");
        });
      });
    });

    // Bounded Zoom (1x -> 1.5x -> 2x) + Drag-to-Pan when zoomed in
    var LEVELS = [1, 1.5, 2];
    var levelIdx = 0;
    var vb = { x: 0, y: 0, w: W, h: H };
    var btnIn = wrap.querySelector('[data-geo-zoom="in"]');
    var btnOut = wrap.querySelector('[data-geo-zoom="out"]');
    var btnReset = wrap.querySelector('[data-geo-zoom="reset"]');

    function clampViewBox() {
      vb.x = Math.max(0, Math.min(W - vb.w, vb.x));
      vb.y = Math.max(0, Math.min(H - vb.h, vb.y));
    }

    function applyViewBox() {
      clampViewBox();
      svg.setAttribute("viewBox", vb.x.toFixed(1) + " " + vb.y.toFixed(1) + " " + vb.w.toFixed(1) + " " + vb.h.toFixed(1));
      var z = LEVELS[levelIdx];
      svg.classList.toggle("is-zoomed", levelIdx > 0);
      if (btnOut) btnOut.disabled = levelIdx === 0;
      if (btnReset) {
        btnReset.disabled = levelIdx === 0;
        btnReset.textContent = z + "x";
      }
      if (btnIn) btnIn.disabled = levelIdx === LEVELS.length - 1;
    }

    function setZoom(nextIdx) {
      nextIdx = Math.max(0, Math.min(LEVELS.length - 1, nextIdx));
      if (nextIdx === levelIdx) return;
      var cx = vb.x + vb.w / 2;
      var cy = vb.y + vb.h / 2;
      levelIdx = nextIdx;
      var z = LEVELS[levelIdx];
      vb.w = W / z;
      vb.h = H / z;
      vb.x = cx - vb.w / 2;
      vb.y = cy - vb.h / 2;
      applyViewBox();
    }

    if (btnIn) btnIn.addEventListener("click", function () { setZoom(levelIdx + 1); });
    if (btnOut) btnOut.addEventListener("click", function () { setZoom(levelIdx - 1); });
    if (btnReset) btnReset.addEventListener("click", function () { setZoom(0); });

    // Ancient / Modern place-name toggle
    wrap.querySelectorAll("[data-geo-names]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        nameMode = btn.getAttribute("data-geo-names");
        wrap.querySelectorAll("[data-geo-names]").forEach(function (b) {
          b.classList.toggle("is-active", b === btn);
        });
        locLabels.forEach(function (item) {
          item.el.textContent = nameMode === "modern" ? item.modern : item.ancient;
        });
        riverLabels.forEach(function (item) {
          item.el.textContent = nameMode === "modern" ? item.modern : item.ancient;
        });
      });
    });

    // Drag to pan when zoomed in
    var dragging = false;
    var startX = 0, startY = 0, startVbX = 0, startVbY = 0;
    svg.addEventListener("pointerdown", function (e) {
      if (levelIdx === 0 || e.target.closest("a")) return;
      dragging = true;
      startX = e.clientX;
      startY = e.clientY;
      startVbX = vb.x;
      startVbY = vb.y;
      svg.setPointerCapture(e.pointerId);
    });
    svg.addEventListener("pointermove", function (e) {
      if (!dragging) return;
      var rect = svg.getBoundingClientRect();
      var dx = (e.clientX - startX) * (vb.w / rect.width);
      var dy = (e.clientY - startY) * (vb.h / rect.height);
      vb.x = startVbX - dx;
      vb.y = startVbY - dy;
      applyViewBox();
    });
    svg.addEventListener("pointerup", function () { dragging = false; });
    svg.addEventListener("pointercancel", function () { dragging = false; });
  });
})();
