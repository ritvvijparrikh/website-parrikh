/* City-Agnostic 16:9 Scientific MapLibre GL JS + Turf.js Controller
 * Loads ./pataliputra.geojson dynamically, with zero hardcoded city coordinates or IDs. */
(async function initCityMap() {
  const res = await fetch("./pataliputra.geojson");
  const geojson = await res.json();
  const meta = geojson.metadata || {};

  const titleEl = document.getElementById("city-title");
  if (titleEl) titleEl.textContent = meta.city_name || "Historical City Map";
  const subEl = document.getElementById("city-sub");
  if (subEl) subEl.textContent = `${meta.modern_day_equivalent || "WGS84 GeoJSON"} · ${meta.era || ""}`;

  const bbox = turf.bbox(geojson);
  const center = [(bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2];
  const padLng = (bbox[2] - bbox[0]) * 0.6;
  const padLat = (bbox[3] - bbox[1]) * 0.6;
  const maxBounds = [[bbox[0] - padLng, bbox[1] - padLat], [bbox[2] + padLng, bbox[3] + padLat]];

  const ZOOM_LEVELS = [13.3, 14.3, 15.1];
  const ZOOM_LABELS = ["1x", "1.5x", "2x"];
  let zoomIdx = 0;

  const map = new maplibregl.Map({
    container: "map",
    center,
    zoom: ZOOM_LEVELS[0],
    minZoom: 12.6,
    maxZoom: 16.5,
    maxBounds,
    scrollZoom: false,
    pitch: 65,
    bearing: -18,
    antialias: true,
    attributionControl: false,
    style: {
      version: 8,
      sources: {
        city: { type: "geojson", data: geojson },
        measure: { type: "geojson", data: { type: "FeatureCollection", features: [] } }
      },
      layers: [
        { id: "bg", type: "background", paint: { "background-color": "#dfd0ae" } },
        {
          id: "hydrology-fill", type: "fill", source: "city",
          filter: ["==", ["get", "layer_type"], "hydrology"],
          paint: { "fill-color": "#2f5f6b", "fill-opacity": 0.9 }
        },
        {
          id: "districts-fill", type: "fill", source: "city",
          filter: ["==", ["get", "layer_type"], "districts"],
          paint: { "fill-color": ["get", "fill_color"], "fill-opacity": 0.18 }
        },
        {
          id: "greenery-fill", type: "fill", source: "city",
          filter: ["==", ["get", "layer_type"], "greenery"],
          paint: { "fill-color": "#4f7344", "fill-opacity": 0.72 }
        },
        {
          id: "secondary-streets", type: "line", source: "city",
          filter: ["all", ["==", ["get", "layer_type"], "routes"], ["==", ["get", "route_kind"], "secondary_street"]],
          paint: { "line-color": "#d4c29a", "line-width": 1.6, "line-opacity": 0.7 }
        },
        {
          id: "urban-blocks-3d", type: "fill-extrusion", source: "city",
          filter: ["==", ["get", "layer_type"], "urban_blocks"],
          paint: {
            "fill-extrusion-color": ["get", "fill_color"],
            "fill-extrusion-height": ["*", ["get", "height_m"], 2.8],
            "fill-extrusion-base": 0,
            "fill-extrusion-opacity": 0.84
          }
        },
        {
          id: "fortifications-3d", type: "fill-extrusion", source: "city",
          filter: ["==", ["get", "layer_type"], "fortifications"],
          paint: {
            "fill-extrusion-color": "#6b4c32",
            "fill-extrusion-height": ["*", ["get", "height_m"], 4],
            "fill-extrusion-base": 0,
            "fill-extrusion-opacity": 0.92
          }
        },
        {
          id: "public-roads", type: "line", source: "city",
          filter: ["all", ["==", ["get", "layer_type"], "routes"], ["==", ["get", "route_kind"], "public_road"]],
          paint: { "line-color": "#f4ebd0", "line-width": 3.5, "line-opacity": 0.85 }
        },
        {
          id: "secret-routes", type: "line", source: "city",
          filter: ["all", ["==", ["get", "layer_type"], "routes"], ["==", ["get", "route_kind"], "secret_route"]],
          paint: { "line-color": "#c93b2b", "line-width": 3, "line-dasharray": [2, 2] }
        },
        {
          id: "landmarks-3d", type: "fill-extrusion", source: "city",
          filter: ["all", ["==", ["get", "layer_type"], "landmarks"], ["==", ["get", "geom_role"], "footprint"]],
          paint: {
            "fill-extrusion-color": ["get", "fill_color"],
            "fill-extrusion-height": ["*", ["get", "height_m"], 4],
            "fill-extrusion-base": 0,
            "fill-extrusion-opacity": 0.9
          }
        },
        {
          id: "landmarks-pts", type: "circle", source: "city",
          filter: ["all", ["==", ["get", "layer_type"], "landmarks"], ["==", ["get", "geom_role"], "centroid"]],
          paint: {
            "circle-radius": 6,
            "circle-color": "#f5d77f",
            "circle-stroke-color": "#101814",
            "circle-stroke-width": 1.8
          }
        },
        {
          id: "measure-line", type: "line", source: "measure",
          paint: { "line-color": "#ffdf6b", "line-width": 3.5, "line-dasharray": [1.5, 1] }
        }
      ]
    }
  });

  map.addControl(new maplibregl.ScaleControl({ maxWidth: 120, unit: "metric" }), "bottom-left");

  // Camera presets
  document.getElementById("btn-top").onclick = () =>
    map.flyTo({ center, zoom: 13.0, pitch: 0, bearing: 0, duration: 1200 });
  document.getElementById("btn-oblique").onclick = () =>
    map.flyTo({ center, zoom: 13.4, pitch: 65, bearing: -18, duration: 1200 });
  document.getElementById("btn-river").onclick = () =>
    map.flyTo({ center: [center[0], bbox[3]], zoom: 13.2, pitch: 72, bearing: 180, duration: 1500 });

  // Toggle secret routes
  let showSecrets = true;
  document.getElementById("btn-secrets").onclick = (e) => {
    showSecrets = !showSecrets;
    e.target.classList.toggle("active", showSecrets);
    map.setLayoutProperty("secret-routes", "visibility", showSecrets ? "visible" : "none");
  };

  // Video-Capture Mode
  const toggleVideo = () => document.body.classList.toggle("video-mode");
  document.getElementById("btn-video").onclick = toggleVideo;
  window.addEventListener("keydown", (e) => { if (e.key.toLowerCase() === "h") toggleVideo(); });

  // 2-Point Distance & Travel-Time Calculator (Turf.js)
  let measureMode = false;
  let picks = [];
  const measureOut = document.getElementById("measure-out");
  document.getElementById("btn-measure").onclick = (e) => {
    measureMode = !measureMode;
    picks = [];
    e.target.classList.toggle("active", measureMode);
    map.getSource("measure").setData({ type: "FeatureCollection", features: [] });
    measureOut.textContent = measureMode
      ? "Select first landmark on the map…"
      : 'Click "Measure 2 Points", then click any two landmarks.';
  };

  // Landmark click handler (Inspector + Measure)
  const inspector = document.getElementById("inspector");
  map.on("click", "landmarks-pts", (e) => {
    const f = e.features[0];
    const p = f.properties;
    const coords = f.geometry.coordinates;

    if (measureMode) {
      picks.push({ name: p.name, coords });
      if (picks.length === 1) {
        measureOut.textContent = `From: ${p.name} → click destination landmark…`;
      } else {
        const [a, b] = picks.slice(-2);
        const km = turf.distance(a.coords, b.coords, { units: "kilometers" });
        const meters = Math.round(km * 1000);
        const bearing = Math.round((turf.bearing(a.coords, b.coords) + 360) % 360);
        const walkMin = Math.max(1, Math.round((km / 4.5) * 60));
        const chariotMin = Math.max(1, Math.round((km / 12.0) * 60));
        map.getSource("measure").setData({
          type: "FeatureCollection",
          features: [{ type: "Feature", geometry: { type: "LineString", coordinates: [a.coords, b.coords] } }]
        });
        measureOut.innerHTML =
          `<b>${a.name}</b> → <b>${b.name}</b><br/>` +
          `Distance: <b>${meters} m</b> (${km.toFixed(2)} km) · Bearing: <b>${bearing}°</b><br/>` +
          `Walk: ~<b>${walkMin} min</b> · Chariot: ~<b>${chariotMin} min</b>`;
        picks = [];
      }
      return;
    }

    const sl = typeof p.sightlines_nesw === "string" ? JSON.parse(p.sightlines_nesw) : p.sightlines_nesw;
    inspector.style.display = "block";
    inspector.innerHTML =
      `<div style="font-weight:700;color:#f5d77f;font-size:13px;">${p.name}</div>` +
      `<div style="color:#c7bca1;margin:4px 0;">Elevation: <b>${p.elevation_m}m</b> · <a href="${p.url}" target="_top" style="color:#f5d77f;">Open Location Page</a></div>` +
      `<div><b>N:</b> ${sl.N}<br/><b>E:</b> ${sl.E}<br/><b>S:</b> ${sl.S}<br/><b>W:</b> ${sl.W}</div>` +
      "";
  });

  map.on("mouseenter", "landmarks-pts", () => { map.getCanvas().style.cursor = "pointer"; });
  map.on("mouseleave", "landmarks-pts", () => { map.getCanvas().style.cursor = ""; });

  // Controlled vertical zoom (+ / 1x / -)
  const btnZoomIn = document.getElementById("btn-zoom-in");
  const btnZoomOut = document.getElementById("btn-zoom-out");
  const btnZoomReset = document.getElementById("btn-zoom-reset");

  function syncZoomUI() {
    if (btnZoomOut) btnZoomOut.disabled = zoomIdx === 0;
    if (btnZoomReset) {
      btnZoomReset.disabled = zoomIdx === 0;
      btnZoomReset.textContent = ZOOM_LABELS[zoomIdx];
    }
    if (btnZoomIn) btnZoomIn.disabled = zoomIdx === ZOOM_LEVELS.length - 1;
  }

  function applyZoom(nextIdx) {
    zoomIdx = Math.max(0, Math.min(ZOOM_LEVELS.length - 1, nextIdx));
    const opts = { zoom: ZOOM_LEVELS[zoomIdx], duration: 350 };
    if (zoomIdx === 0) opts.center = center;
    map.easeTo(opts);
    syncZoomUI();
  }

  if (btnZoomIn) btnZoomIn.addEventListener("click", () => applyZoom(zoomIdx + 1));
  if (btnZoomOut) btnZoomOut.addEventListener("click", () => applyZoom(zoomIdx - 1));
  if (btnZoomReset) btnZoomReset.addEventListener("click", () => applyZoom(0));
  syncZoomUI();
})();
