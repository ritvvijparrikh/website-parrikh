(function () {
  var wrap = document.querySelector("[data-chanakya-geo-map]");
  if (!wrap) return;
  var svg = wrap.querySelector("[data-geo-svg]");
  var stage = wrap.querySelector("[data-geo-stage]") || (svg ? svg.parentElement : null);
  var mapPane = wrap.querySelector("[data-where-map-pane]") || wrap;
  if (!svg) return;

  var NS = "http://www.w3.org/2000/svg";
  var W = 1600, H = 928;
  var PAD = 24;
  var MIN_LNG = 18.0, MAX_LNG = 104.0;
  var MIN_LAT = 4.5, MAX_LAT = 44.5;
  var DEFAULT_VIEW = "jambudweepe";

  function getStageRatio() {
    var elTarget = stage || svg;
    var rect = elTarget.getBoundingClientRect();
    if (rect && rect.width > 40 && rect.height > 40) {
      return Math.max(0.85, Math.min(2.4, rect.width / rect.height));
    }
    return W / H;
  }

  function project(lat, lng) {
    var x = PAD + ((lng - MIN_LNG) / (MAX_LNG - MIN_LNG)) * (W - 2 * PAD);
    var y = (H - PAD) - ((lat - MIN_LAT) / (MAX_LAT - MIN_LAT)) * (H - 2 * PAD);
    return [x, y];
  }

  function presetToViewBox(minLat, maxLat, minLng, maxLng, ratio) {
    var tl = project(maxLat, minLng);
    var br = project(minLat, maxLng);
    var x = tl[0], y = tl[1];
    var w = br[0] - tl[0], h = br[1] - tl[1];
    var targetRatio = ratio || getStageRatio();
    if (w / h < targetRatio) {
      var nw = h * targetRatio;
      x -= (nw - w) / 2;
      w = nw;
    } else {
      var nh = w / targetRatio;
      y -= (nh - h) / 2;
      h = nh;
    }
    var maxW = Math.max(W, H * targetRatio);
    w = Math.min(maxW, w);
    h = w / targetRatio;
    if (w >= W) {
      x = (W - w) / 2;
    } else {
      x = Math.max(0, Math.min(W - w, x));
    }
    if (h >= H) {
      y = (H - h) / 2;
    } else {
      y = Math.max(0, Math.min(H - h, y));
    }
    return { x: x, y: y, w: w, h: h };
  }

  function buildPreset(key) {
    var ratio = getStageRatio();
    if (key === "jambudweepe" || key === "world") {
      var worldW = Math.max(W, H * ratio);
      var worldH = worldW / ratio;
      return {
        x: (W - worldW) / 2,
        y: (H - worldH) / 2,
        w: worldW,
        h: worldH
      };
    }
    if (key === "aryavarte") {
      return presetToViewBox(19.0, 36.2, 67.8, 88.8, ratio);
    }
    // bharatvarshe (default): Indian Subcontinent including Sri Lanka, Bhutan, Bangladesh, Nepal, India, Pakistan, plus parts of Afghanistan & Myanmar
    return presetToViewBox(5.0, 39.5, 59.0, 101.0, ratio);
  }

  var BASE_W = presetToViewBox(19.0, 36.2, 67.8, 88.8, W / H).w;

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
    fetch("/projects/starkodds/chanakya/data/subcontinent-land.json").then(function (r) { return r.json(); }),
    fetch("/projects/starkodds/chanakya/data/subcontinent-borders.json").then(function (r) { return r.json(); }),
    fetch("/projects/starkodds/chanakya/data/locations.json").then(function (r) { return r.json(); })
  ]).then(function (results) {
    var land = results[0];
    var borders = results[1];
    var data = results[2];

    var defs = el("defs");
    var clip = el("clipPath", { id: "cw-geo-clip" });
    clip.appendChild(el("rect", { x: 0, y: 0, width: W, height: H }));
    defs.appendChild(clip);
    var blur = el("filter", { id: "cw-river-blur", x: "-10%", y: "-10%", width: "120%", height: "120%" });
    blur.appendChild(el("feGaussianBlur", { stdDeviation: "1.6" }));
    defs.appendChild(blur);
    svg.appendChild(defs);

    svg.appendChild(el("rect", { x: -W, y: -H, width: W * 3, height: H * 3, class: "cw-geo-sea" }));

    var landG = el("g", { class: "cw-geo-land-layer", "clip-path": "url(#cw-geo-clip)" });
    land.features.forEach(function (feat) {
      var dParts = [];
      feat.polygons.forEach(function (poly) {
        poly.forEach(function (ring) {
          dParts.push(ringToPath(ring));
        });
      });
      landG.appendChild(el("path", { d: dParts.join(" "), class: "cw-geo-land" }));
    });
    svg.appendChild(landG);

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

    var WATERMARKS = [
      { name: "GREECE", lat: 39.2, lng: 22.0, worldOnly: true },
      { name: "ANATOLIA", lat: 39.4, lng: 34.0, worldOnly: true },
      { name: "MESOPOTAMIA", lat: 33.4, lng: 43.2, worldOnly: true },
      { name: "IRANIAN PLATEAU", lat: 32.8, lng: 54.0, worldOnly: true },
      { name: "AFGHANISTAN", lat: 33.8, lng: 65.5, worldOnly: false },
      { name: "PAKISTAN", lat: 28.6, lng: 70.6, worldOnly: false },
      { name: "INDIA", lat: 21.8, lng: 78.6, worldOnly: false },
      { name: "TIBET", lat: 32.6, lng: 85.2, worldOnly: false },
      { name: "NEPAL", lat: 28.4, lng: 84.1, worldOnly: false },
      { name: "BANGLADESH", lat: 23.8, lng: 90.4, worldOnly: false },
      { name: "MYANMAR", lat: 21.2, lng: 96.2, worldOnly: false },
      { name: "SRI LANKA", lat: 7.7, lng: 80.7, worldOnly: false }
    ];
    var regionG = el("g", { class: "cw-geo-regions", "clip-path": "url(#cw-geo-clip)" });
    var watermarkItems = [];
    WATERMARKS.forEach(function (reg) {
      var rp = project(reg.lat, reg.lng);
      var txt = el("text", {
        x: rp[0].toFixed(1),
        y: rp[1].toFixed(1),
        "text-anchor": "middle",
        class: "cw-geo-region-label"
      }, reg.name);
      watermarkItems.push({ el: txt, worldOnly: reg.worldOnly });
      regionG.appendChild(txt);
    });
    svg.appendChild(regionG);

    var gridG = el("g", { class: "cw-geo-grid", "clip-path": "url(#cw-geo-clip)" });
    var gridLines = [];
    [20, 30, 40, 50, 60, 70, 75, 80, 85, 90, 95, 100].forEach(function (lng) {
      var p1 = project(MIN_LAT, lng), p2 = project(MAX_LAT, lng);
      var ln = el("line", { x1: p1[0], y1: p1[1], x2: p2[0], y2: p2[1] });
      gridG.appendChild(ln);
      gridLines.push(ln);
    });
    [8, 12, 18, 22, 26, 30, 34, 38, 42].forEach(function (lat) {
      var p1 = project(lat, MIN_LNG), p2 = project(lat, MAX_LNG);
      var ln = el("line", { x1: p1[0], y1: p1[1], x2: p2[0], y2: p2[1] });
      gridG.appendChild(ln);
      gridLines.push(ln);
    });
    svg.appendChild(gridG);

    // Rivers layer (Script Names only)
    var riversG = el("g", { class: "cw-geo-rivers", "clip-path": "url(#cw-geo-clip)" });
    var riverPaths = {};
    var riverDataById = {};
    var riverLabels = [];
    var riverEls = [];
    (data.rivers || []).forEach(function (riv) {
      riverDataById[riv.id] = riv;
      if (!riv.pts || riv.pts.length < 2) return;
      var d = riv.pts.map(function (pt, idx) {
        var p = project(pt[0], pt[1]);
        return (idx === 0 ? "M" : "L") + p[0].toFixed(1) + "," + p[1].toFixed(1);
      }).join(" ");
      var pathEl = el("path", {
        d: d,
        class: "cw-geo-river",
        "data-river-line": riv.id
      });
      riversG.appendChild(pathEl);
      riverPaths[riv.id] = pathEl;
      riverEls.push(pathEl);

      if (riv.labelAt) {
        var lp = project(riv.labelAt[0], riv.labelAt[1]);
        var shortRiv = riv.name.replace(/\s+River$/, "");
        var rLbl = el("text", {
          x: lp[0].toFixed(1),
          y: lp[1].toFixed(1),
          "text-anchor": "middle",
          class: "cw-geo-river-label"
        }, shortRiv);
        riverLabels.push({ el: rLbl, name: shortRiv, theater: riv.theater });
        riversG.appendChild(rLbl);
      }
    });
    svg.appendChild(riversG);

    var bySlug = {};
    (data.locations || []).forEach(function (loc) {
      var pt = project(loc.lat, loc.lng);
      loc._x = pt[0];
      loc._y = pt[1];
      bySlug[loc.slug] = loc;
    });

    // Highways & Campaign Corridors layer
    var hwG = el("g", { class: "cw-geo-highways", "clip-path": "url(#cw-geo-clip)" });
    var hwPaths = {};
    var hwDataById = {};
    var hwEls = [];
    (data.highways || []).forEach(function (hw) {
      hwDataById[hw.id] = hw;
      var pts = hw.stops
        .filter(function (s) { return bySlug[s]; })
        .map(function (s) { return bySlug[s]._x.toFixed(1) + "," + bySlug[s]._y.toFixed(1); });
      if (pts.length < 2) return;
      var cls = hw.theater === "western" ? "cw-geo-highway is-western" : "cw-geo-highway";
      var poly = el("polyline", {
        points: pts.join(" "),
        class: cls,
        "data-hw-line": hw.id
      });
      hwG.appendChild(poly);
      hwPaths[hw.id] = poly;
      hwEls.push(poly);
    });
    svg.appendChild(hwG);

    var labelOffsets = {
      "macedonia": [0, -10, "middle"],
      "ipsus": [0, -10, "middle"],
      "syria": [0, -10, "middle"],
      "babylon": [0, 14, "middle"],
      "persia": [0, 14, "middle"],
      "southern-iran": [0, 12, "middle"],
      "herat": [0, -10, "middle"],
      "balkh": [0, -10, "middle"],
      "kandahar": [-8, 12, "end"],
      "balochistan": [0, 12, "middle"],
      "sindh": [-8, 12, "end"],
      "kabul": [-8, -8, "end"],
      "bajaur": [-8, -8, "end"],
      "peshawar": [-8, 5, "end"],
      "swat-fort": [8, -8, "start"],
      "pir-sar-peak": [8, -8, "start"],
      "tarbela": [8, 8, "start"],
      "hund": [-8, 12, "end"],
      "taxila": [9, -6, "start"],
      "poonch": [9, -5, "start"],
      "kashmir": [9, -6, "start"],
      "porus-kingdom": [9, 4, "start"],
      "kekaya": [-8, 11, "end"],
      "sialkot": [9, -4, "start"],
      "central-punjab": [9, 10, "start"],
      "beas-river": [9, 4, "start"],
      "multan-republics": [-8, 4, "end"],
      "kullu": [9, -5, "start"],
      "himalayan-foothills": [9, -4, "start"],
      "hastinapur": [9, -5, "start"],
      "mathura": [-8, 6, "end"],
      "kannauj": [9, -4, "start"],
      "prayagraj": [-8, 12, "end"],
      "kashi": [8, 12, "start"],
      "shravasti": [0, -10, "middle"],
      "gorakhpur": [8, 10, "start"],
      "kushinagar": [9, -4, "start"],
      "vaishali": [0, -10, "middle"],
      "patna": [11, 4, "start"],
      "rajgir": [8, 13, "start"],
      "bhagalpur": [9, 4, "start"],
      "nepal": [9, -5, "start"],
      "ujjain": [0, -10, "middle"],
      "vindhya-forests": [0, 13, "middle"],
      "girnar": [-8, 11, "end"],
      "bharuch": [9, 4, "start"],
      "kalinga": [9, 4, "start"],
      "tamluk": [9, 4, "start"],
      "shravanabelagola": [9, 4, "start"]
    };

    var territoriesG = el("g", { class: "cw-geo-territories", "clip-path": "url(#cw-geo-clip)" });
    var pinsG = el("g", { class: "cw-geo-pins", "clip-path": "url(#cw-geo-clip)" });
    var locLabels = [];
    var pinNodes = {};
    var scalablePins = [];

    (data.locations || []).forEach(function (loc) {
      var a = el("a", {
        href: "/projects/starkodds/chanakya/where/" + loc.slug + "/",
        class: "cw-geo-pin-link",
        "data-pin-slug": loc.slug
      });
      var displayName = loc.name;
      var isRegion = loc.kind === "region";

      if (isRegion) {
        var rLbl = el("text", {
          x: loc._x.toFixed(1),
          y: loc._y.toFixed(1),
          "text-anchor": "middle",
          class: "cw-geo-territory-label"
        }, displayName.toUpperCase());
        a.appendChild(rLbl);
        locLabels.push({ el: rLbl, loc: loc, baseFont: 8.5, isRegion: true, off: [0, 0] });
        territoriesG.appendChild(a);
        pinNodes[loc.slug] = { link: a, label: rLbl, circle: null, loc: loc };
      } else {
        var hasSets = loc.sets > 0;
        var isAnchor = loc.slug === "patna" || loc.slug === "macedonia" || loc.slug === "babylon" || loc.slug === "taxila";
        var baseR = loc.slug === "patna" ? 6.0 : (hasSets ? 4.6 : (loc.tier === "world" ? 4.2 : 3.1));
        var circle = el("circle", {
          cx: loc._x.toFixed(1),
          cy: loc._y.toFixed(1),
          r: baseR,
          class: hasSets ? "cw-geo-pin is-major" : (loc.group === "western" ? "cw-geo-pin is-western" : "cw-geo-pin")
        });
        a.appendChild(circle);

        var off = labelOffsets[loc.slug] || [0, -baseR - 5, "middle"];
        var baseFont = (hasSets || isAnchor) ? 9.5 : (loc.tier === "world" ? 9.0 : 8.2);
        var lbl = el("text", {
          x: (loc._x + off[0]).toFixed(1),
          y: (loc._y + off[1]).toFixed(1),
          "text-anchor": off[2],
          class: (hasSets || isAnchor) ? "cw-geo-label is-major" : "cw-geo-label"
        }, displayName);
        a.appendChild(lbl);

        scalablePins.push({ circle: circle, baseR: baseR, hasSets: hasSets });
        locLabels.push({ el: lbl, loc: loc, baseFont: baseFont, isRegion: false, off: [off[0], off[1]] });
        pinsG.appendChild(a);
        pinNodes[loc.slug] = { link: a, label: lbl, circle: circle, loc: loc };
      }
    });

    svg.appendChild(territoriesG);
    svg.appendChild(pinsG);

    var activePresetKey = DEFAULT_VIEW;
    var vb = buildPreset(DEFAULT_VIEW);
    var btnIn = wrap.querySelector('[data-geo-zoom="in"]');
    var btnOut = wrap.querySelector('[data-geo-zoom="out"]');
    var btnReset = wrap.querySelector('[data-geo-zoom="reset"]');
    var viewButtons = wrap.querySelectorAll("[data-geo-view]");

    function setActiveViewBtn(viewKey) {
      activePresetKey = viewKey || "";
      viewButtons.forEach(function (b) {
        b.classList.toggle("is-active", b.getAttribute("data-geo-view") === viewKey);
      });
    }

    function clampViewBox() {
      var ratio = getStageRatio();
      var maxW = Math.max(W, H * ratio);
      vb.w = Math.max(180, Math.min(maxW, vb.w));
      vb.h = vb.w / ratio;
      if (vb.w >= W) {
        vb.x = (W - vb.w) / 2;
      } else {
        vb.x = Math.max(0, Math.min(W - vb.w, vb.x));
      }
      if (vb.h >= H) {
        vb.y = (H - vb.h) / 2;
      } else {
        vb.y = Math.max(0, Math.min(H - vb.h, vb.y));
      }
    }

    function updateVisualScale() {
      var refBase = buildPreset("aryavarte").w || BASE_W;
      var s = vb.w / refBase;
      var pinScale = Math.pow(s, 0.72);
      var fontScale = Math.pow(s, 0.78);

      scalablePins.forEach(function (p) {
        p.circle.setAttribute("r", (p.baseR * pinScale).toFixed(2));
        p.circle.style.strokeWidth = ((p.hasSets ? 1.6 : 1.2) * pinScale).toFixed(2);
      });

      locLabels.forEach(function (item) {
        var tier = item.loc.tier || "subcontinent";
        var show = true;
        if (s > 2.35) {
          show = (tier === "world");
        } else if (s > 1.08) {
          show = (tier === "world" || tier === "subcontinent");
        }
        item.el.classList.toggle("is-hidden-tier", !show);
        item.el.style.fontSize = (item.baseFont * fontScale).toFixed(2) + "px";
        if (!item.isRegion) {
          item.el.setAttribute("x", (item.loc._x + item.off[0] * fontScale).toFixed(1));
          item.el.setAttribute("y", (item.loc._y + item.off[1] * fontScale).toFixed(1));
        }
      });

      var riverW = Math.max(1.8, 4.8 * Math.pow(s, 0.65));
      riverEls.forEach(function (p) { p.style.strokeWidth = riverW.toFixed(2); });
      riverLabels.forEach(function (rl) {
        var showR = (s <= 2.2) || (rl.theater === "western") || (rl.name === "Indus" || rl.name === "Ganga");
        rl.el.classList.toggle("is-hidden-tier", !showR);
        rl.el.style.fontSize = (8.0 * fontScale).toFixed(2) + "px";
      });

      var hwW = Math.max(1.0, 1.6 * pinScale);
      hwEls.forEach(function (p) { p.style.strokeWidth = hwW.toFixed(2); });

      watermarkItems.forEach(function (wm) {
        var showW = !wm.worldOnly || s > 2.15;
        wm.el.classList.toggle("is-hidden-tier", !showW);
        wm.el.style.fontSize = (12.5 * fontScale).toFixed(2) + "px";
      });

      gridLines.forEach(function (ln) { ln.style.strokeWidth = (0.65 * s).toFixed(2); });
    }

    function applyViewBox() {
      clampViewBox();
      svg.setAttribute("viewBox", vb.x.toFixed(1) + " " + vb.y.toFixed(1) + " " + vb.w.toFixed(1) + " " + vb.h.toFixed(1));
      var ratio = getStageRatio();
      var maxW = Math.max(W, H * ratio);
      var isFull = vb.w >= maxW - 2;
      var defW = buildPreset(DEFAULT_VIEW).w || BASE_W;
      svg.classList.toggle("is-zoomed", !isFull);
      svg.classList.toggle("is-touch-pannable", vb.w < defW * 0.92);
      if (btnOut) btnOut.disabled = isFull;
      if (btnIn) btnIn.disabled = vb.w <= 185;
      if (btnReset) {
        var zoomFactor = (maxW / vb.w);
        btnReset.textContent = isFull ? "1x" : zoomFactor.toFixed(1) + "x";
        btnReset.disabled = false;
      }
      updateVisualScale();
    }

    function goToPreset(key) {
      var target = key || DEFAULT_VIEW;
      var p = buildPreset(target);
      vb.x = p.x;
      vb.y = p.y;
      vb.w = p.w;
      vb.h = p.h;
      setActiveViewBtn(target);
      applyViewBox();
    }

    function zoomBy(factor) {
      var cx = vb.x + vb.w / 2;
      var cy = vb.y + vb.h / 2;
      var ratio = getStageRatio();
      var maxW = Math.max(W, H * ratio);
      vb.w = Math.max(180, Math.min(maxW, vb.w * factor));
      vb.h = vb.w / ratio;
      vb.x = cx - vb.w / 2;
      vb.y = cy - vb.h / 2;
      setActiveViewBtn(vb.w >= maxW - 2 ? "jambudweepe" : "");
      applyViewBox();
    }

    function isPointInView(x, y) {
      return (
        x >= vb.x + vb.w * 0.04 &&
        x <= vb.x + vb.w * 0.96 &&
        y >= vb.y + vb.h * 0.04 &&
        y <= vb.y + vb.h * 0.96
      );
    }

    function isLocInView(loc) {
      return isPointInView(loc._x, loc._y);
    }

    function isRiverInView(riv) {
      if (!riv) return false;
      if (riv.pts && riv.pts.length) {
        return riv.pts.some(function (pt) {
          var p = project(pt[0], pt[1]);
          return isPointInView(p[0], p[1]);
        });
      }
      return riv.id === "tamra-nadi" && bySlug["taxila"] ? isLocInView(bySlug["taxila"]) : false;
    }

    function isCorridorInView(hw) {
      if (!hw || !hw.stops) return false;
      return hw.stops.some(function (s) {
        return bySlug[s] && isLocInView(bySlug[s]);
      });
    }

    var selectedEntity = { kind: "", id: "" };
    var hoveredEntity = { kind: "", id: "" };
    var filterState = {
      activeType: "",
      hasQuery: false,
      locSet: {},
      riverSet: {},
      corridorSet: {}
    };

    function syncMapHighlights() {
      var hasActive = filterState.hasQuery || !!filterState.activeType;
      var hovKind = hoveredEntity.kind;
      var hovId = hoveredEntity.id;
      var selKind = selectedEntity.kind;
      var selId = selectedEntity.id;

      // 1. Pins
      Object.keys(pinNodes).forEach(function (slug) {
        var node = pinNodes[slug];
        var isHov = (hovKind === "location" && hovId === slug) ||
          (hovKind === "river" && hovId === "tamra-nadi" && slug === "taxila");
        var isSel = (selKind === "location" && selId === slug) ||
          (selKind === "river" && selId === "tamra-nadi" && slug === "taxila");
        var inFilter = !!filterState.locSet[slug];
        var isSearchMatch = filterState.hasQuery && inFilter;
        var isDimmed = hasActive && !inFilter && !isHov && !isSel;

        node.link.classList.toggle("is-highlighted", isHov || isSel);
        node.link.classList.toggle("is-selected", isSel);
        node.link.classList.toggle("is-search-match", isSearchMatch);
        node.link.classList.toggle("is-dimmed", isDimmed);
        if (node.label) {
          node.label.classList.toggle("is-force-visible", isHov || isSel || isSearchMatch);
        }
      });

      // 2. Rivers
      Object.keys(riverPaths).forEach(function (id) {
        var path = riverPaths[id];
        var isHov = hovKind === "river" && hovId === id;
        var isSel = selKind === "river" && selId === id;
        var inFilter = !!filterState.riverSet[id];
        var highlightFromFilter = (filterState.hasQuery && inFilter) || (filterState.activeType === "river" && inFilter && !hovKind);
        var dimFromHover = (hovKind === "river" && hovId !== id) || (selKind === "river" && selId !== id && !hovKind);
        var dimFromFilter = hasActive && !inFilter && !isHov && !isSel;

        path.classList.toggle("is-highlighted", isHov || isSel || highlightFromFilter);
        path.classList.toggle("is-dimmed", !isHov && !isSel && (dimFromHover || dimFromFilter));
      });

      // 3. Corridors
      Object.keys(hwPaths).forEach(function (id) {
        var poly = hwPaths[id];
        var isHov = hovKind === "corridor" && hovId === id;
        var isSel = selKind === "corridor" && selId === id;
        var inFilter = !!filterState.corridorSet[id];
        var highlightFromFilter = (filterState.hasQuery && inFilter) || (filterState.activeType === "corridor" && inFilter && !hovKind);
        var dimFromHover = (hovKind === "corridor" && hovId !== id) || (selKind === "corridor" && selId !== id && !hovKind);
        var dimFromFilter = hasActive && !inFilter && !isHov && !isSel;

        poly.classList.toggle("is-highlighted", isHov || isSel || highlightFromFilter);
        poly.classList.toggle("is-dimmed", !isHov && !isSel && (dimFromHover || dimFromFilter));
      });
    }

    function setSelectedEntity(kind, id) {
      wrap.querySelectorAll(".cw-where-item.is-selected").forEach(function (elItem) {
        elItem.classList.remove("is-selected");
      });
      selectedEntity = { kind: kind || "", id: id || "" };
      if (kind && id) {
        var selAttr = kind === "location"
          ? '[data-loc-slug="' + id + '"]'
          : (kind === "river" ? '[data-river-id="' + id + '"]' : '[data-highway-id="' + id + '"]');
        var listRow = wrap.querySelector('.cw-where-item[data-item-kind="' + kind + '"]' + selAttr);
        if (listRow) listRow.classList.add("is-selected");
      }
      syncMapHighlights();
    }

    function scrollMapIntoViewMobile() {
      if (window.innerWidth < 1024 && mapPane && mapPane.scrollIntoView) {
        mapPane.scrollIntoView({ behavior: "smooth", block: "nearest" });
      }
    }

    function focusBounds(minLat, maxLat, minLng, maxLng, padLat, padLng) {
      var ratio = getStageRatio();
      var p = presetToViewBox(
        Math.max(MIN_LAT, minLat - padLat),
        Math.min(MAX_LAT, maxLat + padLat),
        Math.max(MIN_LNG, minLng - padLng),
        Math.min(MAX_LNG, maxLng + padLng),
        ratio
      );
      vb.x = p.x;
      vb.y = p.y;
      vb.w = p.w;
      vb.h = p.h;
      setActiveViewBtn("");
      applyViewBox();
    }

    function focusLocation(slug) {
      var loc = bySlug[slug];
      if (!loc) return;
      var ratio = getStageRatio();
      var targetW = loc.kind === "region" ? 560 : 380;
      vb.w = Math.min(vb.w, targetW);
      if (vb.w < 240) vb.w = targetW;
      vb.h = vb.w / ratio;
      vb.x = loc._x - vb.w / 2;
      vb.y = loc._y - vb.h / 2;
      setActiveViewBtn("");
      applyViewBox();
      setSelectedEntity("location", slug);
      scrollMapIntoViewMobile();
    }

    function focusRiver(id) {
      var riv = riverDataById[id];
      if (!riv) return;
      if (riv.pts && riv.pts.length) {
        var minLat = 90, maxLat = -90, minLng = 180, maxLng = -180;
        riv.pts.forEach(function (pt) {
          if (pt[0] < minLat) minLat = pt[0];
          if (pt[0] > maxLat) maxLat = pt[0];
          if (pt[1] < minLng) minLng = pt[1];
          if (pt[1] > maxLng) maxLng = pt[1];
        });
        focusBounds(minLat, maxLat, minLng, maxLng, 1.8, 2.2);
      } else if (id === "tamra-nadi" && bySlug["taxila"]) {
        focusLocation("taxila");
      }
      setSelectedEntity("river", id);
      scrollMapIntoViewMobile();
    }

    function focusCorridor(id) {
      var hw = hwDataById[id];
      if (!hw || !hw.stops || !hw.stops.length) return;
      var minLat = 90, maxLat = -90, minLng = 180, maxLng = -180;
      var count = 0;
      hw.stops.forEach(function (s) {
        var loc = bySlug[s];
        if (!loc) return;
        count += 1;
        if (loc.lat < minLat) minLat = loc.lat;
        if (loc.lat > maxLat) maxLat = loc.lat;
        if (loc.lng < minLng) minLng = loc.lng;
        if (loc.lng > maxLng) maxLng = loc.lng;
      });
      if (count > 0) {
        focusBounds(minLat, maxLat, minLng, maxLng, 2.2, 2.8);
      }
      setSelectedEntity("corridor", id);
      scrollMapIntoViewMobile();
    }

    goToPreset(DEFAULT_VIEW);

    if (typeof ResizeObserver === "function" && stage) {
      var lastRatio = getStageRatio();
      var ro = new ResizeObserver(function () {
        var nextRatio = getStageRatio();
        if (Math.abs(nextRatio - lastRatio) < 0.02) return;
        lastRatio = nextRatio;
        if (activePresetKey) {
          goToPreset(activePresetKey);
        } else {
          var cx = vb.x + vb.w / 2;
          var cy = vb.y + vb.h / 2;
          vb.h = vb.w / nextRatio;
          vb.x = cx - vb.w / 2;
          vb.y = cy - vb.h / 2;
          applyViewBox();
        }
      });
      ro.observe(stage);
    }

    viewButtons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var key = btn.getAttribute("data-geo-view");
        setSelectedEntity("", "");
        goToPreset(key);
      });
    });

    if (btnIn) btnIn.addEventListener("click", function () { zoomBy(0.68); });
    if (btnOut) btnOut.addEventListener("click", function () { zoomBy(1.47); });
    if (btnReset) btnReset.addEventListener("click", function () {
      setSelectedEntity("", "");
      goToPreset(DEFAULT_VIEW);
    });

    var dragging = false;
    var startX = 0, startY = 0, startVbX = 0, startVbY = 0;
    svg.addEventListener("pointerdown", function (e) {
      if (e.target.closest("a")) return;
      if (e.pointerType === "touch" && !svg.classList.contains("is-touch-pannable")) return;
      var ratio = getStageRatio();
      var maxW = Math.max(W, H * ratio);
      if (vb.w >= maxW - 2) return;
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
      setActiveViewBtn("");
      applyViewBox();
    });
    svg.addEventListener("pointerup", function () { dragging = false; });
    svg.addEventListener("pointercancel", function () { dragging = false; });

    document.querySelectorAll("[data-highway-id]").forEach(function (row) {
      var id = row.getAttribute("data-highway-id");
      function enter() {
        hoveredEntity = { kind: "corridor", id: id };
        syncMapHighlights();
      }
      function leave() {
        if (hoveredEntity.kind === "corridor" && hoveredEntity.id === id) {
          hoveredEntity = { kind: "", id: "" };
          syncMapHighlights();
        }
      }
      row.addEventListener("mouseenter", enter);
      row.addEventListener("mouseleave", leave);
      row.addEventListener("focusin", enter);
      row.addEventListener("focusout", leave);
    });

    document.querySelectorAll("[data-river-id]").forEach(function (row) {
      var id = row.getAttribute("data-river-id");
      function enter() {
        hoveredEntity = { kind: "river", id: id };
        syncMapHighlights();
      }
      function leave() {
        if (hoveredEntity.kind === "river" && hoveredEntity.id === id) {
          hoveredEntity = { kind: "", id: "" };
          syncMapHighlights();
        }
      }
      row.addEventListener("mouseenter", enter);
      row.addEventListener("mouseleave", leave);
      row.addEventListener("focusin", enter);
      row.addEventListener("focusout", leave);
    });

    document.querySelectorAll("[data-loc-slug]").forEach(function (row) {
      var slug = row.getAttribute("data-loc-slug");
      function enter() {
        hoveredEntity = { kind: "location", id: slug };
        syncMapHighlights();
      }
      function leave() {
        if (hoveredEntity.kind === "location" && hoveredEntity.id === slug) {
          hoveredEntity = { kind: "", id: "" };
          syncMapHighlights();
        }
      }
      row.addEventListener("mouseenter", enter);
      row.addEventListener("mouseleave", leave);
      row.addEventListener("focusin", enter);
      row.addEventListener("focusout", leave);
    });

    wrap.querySelectorAll("[data-where-locate]").forEach(function (btn) {
      btn.addEventListener("click", function (e) {
        e.preventDefault();
        e.stopPropagation();
        var targetId = btn.getAttribute("data-where-locate");
        var kind = btn.getAttribute("data-locate-kind") || "location";
        if (kind === "river") {
          focusRiver(targetId);
        } else if (kind === "corridor") {
          focusCorridor(targetId);
        } else {
          focusLocation(targetId);
        }
      });
    });

    // Live unified A-Z directory search + 3 category filters (Locations / Rivers / Corridors) + map sync
    var filterInput = wrap.querySelector("[data-where-filter]");
    var clearBtn = wrap.querySelector("[data-where-clear]");
    var resetBtn = wrap.querySelector("[data-where-reset]");
    var showAllBtn = wrap.querySelector("[data-where-show-all]");
    var statusEl = wrap.querySelector("[data-where-status]");
    var emptyEl = wrap.querySelector("[data-where-empty]");
    var typeButtons = Array.prototype.slice.call(wrap.querySelectorAll("[data-where-type]"));
    var listItems = Array.prototype.slice.call(wrap.querySelectorAll(".cw-where-item[data-item-kind]"));

    if (listItems.length) {
      var totalCount = listItems.length;
      var preSearchPreset = null;

      function fold(s) {
        return String(s || "")
          .normalize("NFD")
          .replace(/[\u0300-\u036f]/g, "")
          .toLowerCase();
      }

      function applyWhereFilter() {
        var raw = filterInput ? filterInput.value.trim() : "";
        var tokens = fold(raw).split(/\s+/).filter(Boolean);
        var activeType = filterState.activeType;
        var counts = { location: 0, river: 0, corridor: 0 };
        var locSet = {};
        var riverSet = {};
        var corridorSet = {};
        var shownTotal = 0;
        var matchedEntities = [];

        listItems.forEach(function (li) {
          var kind = li.getAttribute("data-item-kind") || "location";
          var hay = li.getAttribute("data-search") || "";
          var textMatch = tokens.length === 0 || tokens.every(function (tok) { return hay.indexOf(tok) !== -1; });

          // Filter always-open within-city places under parent city
          var sub = li.querySelector("[data-where-sublist]");
          if (sub) {
            var subItems = Array.prototype.slice.call(sub.querySelectorAll(".cw-where-subitem"));
            var matchedSubCount = 0;
            subItems.forEach(function (si) {
              var shay = si.getAttribute("data-search") || "";
              var smatch = tokens.length === 0 || tokens.every(function (tok) { return shay.indexOf(tok) !== -1; });
              si.hidden = tokens.length > 0 ? !smatch : false;
              if (smatch) matchedSubCount += 1;
            });
            if (tokens.length > 0 && matchedSubCount > 0) {
              textMatch = true;
              sub.hidden = false;
            } else if (tokens.length === 0) {
              sub.hidden = false;
            } else {
              sub.hidden = true;
            }
          }

          if (textMatch && counts[kind] != null) counts[kind] += 1;

          var visible = textMatch && (!activeType || kind === activeType);
          li.hidden = !visible;
          if (visible) {
            shownTotal += 1;
            var eid = kind === "location"
              ? li.getAttribute("data-loc-slug")
              : (kind === "river" ? li.getAttribute("data-river-id") : li.getAttribute("data-highway-id"));
            if (kind === "location") locSet[eid] = true;
            else if (kind === "river") riverSet[eid] = true;
            else if (kind === "corridor") corridorSet[eid] = true;
            matchedEntities.push({ kind: kind, id: eid });
          }
        });

        typeButtons.forEach(function (btn) {
          var t = btn.getAttribute("data-where-type");
          var isActive = activeType === t;
          btn.classList.toggle("is-active", isActive);
          btn.classList.toggle("is-empty", counts[t] === 0);
          btn.setAttribute("aria-pressed", isActive ? "true" : "false");
          var badge = btn.querySelector("[data-type-count]");
          if (badge && counts[t] != null) badge.textContent = String(counts[t]);
        });

        if (statusEl) {
          if (tokens.length || activeType) {
            var kindWord = activeType === "location"
              ? "locations"
              : (activeType === "river" ? "rivers" : (activeType === "corridor" ? "corridors" : "entries"));
            statusEl.textContent = "Showing " + shownTotal + " " + kindWord + (tokens.length ? " of " + totalCount : "");
          } else {
            statusEl.textContent = totalCount + " entries · A-Z";
          }
        }
        if (clearBtn) clearBtn.hidden = raw.length === 0;
        if (showAllBtn) showAllBtn.hidden = !(activeType || tokens.length);
        if (emptyEl) emptyEl.hidden = shownTotal > 0;

        filterState.hasQuery = tokens.length > 0;
        filterState.locSet = locSet;
        filterState.riverSet = riverSet;
        filterState.corridorSet = corridorSet;
        syncMapHighlights();

        if (tokens.length > 0 && matchedEntities.length > 0) {
          var anyVisible = matchedEntities.some(function (m) {
            if (m.kind === "location") return bySlug[m.id] && isLocInView(bySlug[m.id]);
            if (m.kind === "river") return isRiverInView(riverDataById[m.id]);
            if (m.kind === "corridor") return isCorridorInView(hwDataById[m.id]);
            return false;
          });
          if (!anyVisible) {
            if (preSearchPreset === null) preSearchPreset = activePresetKey || DEFAULT_VIEW;
            goToPreset("jambudweepe");
          }
        } else if (tokens.length === 0) {
          if (preSearchPreset !== null) {
            goToPreset(preSearchPreset);
            preSearchPreset = null;
          }
        }
      }

      function clearSearch(focusInput) {
        if (filterInput) filterInput.value = "";
        applyWhereFilter();
        if (focusInput && filterInput) filterInput.focus();
      }

      function resetAllFilters() {
        filterState.activeType = "";
        if (filterInput) filterInput.value = "";
        setSelectedEntity("", "");
        applyWhereFilter();
      }

      typeButtons.forEach(function (btn) {
        btn.addEventListener("click", function () {
          var t = btn.getAttribute("data-where-type");
          filterState.activeType = (filterState.activeType === t) ? "" : t;
          applyWhereFilter();
        });
      });

      if (filterInput) {
        filterInput.addEventListener("input", applyWhereFilter);
        filterInput.addEventListener("keydown", function (e) {
          if (e.key === "Escape" && filterInput.value) {
            clearSearch(true);
          }
        });
      }
      if (clearBtn) clearBtn.addEventListener("click", function () { clearSearch(true); });
      if (showAllBtn) showAllBtn.addEventListener("click", resetAllFilters);
      if (resetBtn) resetBtn.addEventListener("click", resetAllFilters);

      // Honor legacy #rivers / #highways links from Glossary by activating the matching sidebar filter
      function syncHashFilter() {
        var h = (window.location.hash || "").replace(/^#/, "").toLowerCase();
        if (h === "rivers") {
          filterState.activeType = "river";
          applyWhereFilter();
        } else if (h === "highways" || h === "corridors") {
          filterState.activeType = "corridor";
          applyWhereFilter();
        }
      }
      window.addEventListener("hashchange", syncHashFilter);
      if (window.location.hash) syncHashFilter();
    }
  });
})();
