document.addEventListener("click", function (event) {
  var btn = event.target.closest(".city-loc-thumb");
  if (!btn) return;
  var gallery = btn.closest("[data-loc-gallery]");
  if (!gallery) return;
  var mainImg = gallery.querySelector("[data-loc-main]");
  var caption = gallery.querySelector("[data-loc-caption]");
  if (mainImg && btn.dataset.src) {
    mainImg.src = btn.dataset.src;
    mainImg.alt = btn.dataset.caption || "";
  }
  if (caption && btn.dataset.caption) {
    caption.textContent = btn.dataset.caption;
  }
  gallery.querySelectorAll(".city-loc-thumb.is-active").forEach(function (el) {
    el.classList.remove("is-active");
  });
  btn.classList.add("is-active");
});

(function () {
  var explorer = document.querySelector("[data-city-explorer]");
  if (!explorer) return;

  var input = explorer.querySelector("[data-city-filter]");
  var clearBtn = explorer.querySelector("[data-city-clear]");
  var resetBtn = explorer.querySelector("[data-city-reset]");
  var showAllBtn = explorer.querySelector("[data-city-show-all]");
  var statusEl = explorer.querySelector("[data-city-status]");
  var emptyEl = explorer.querySelector("[data-city-empty]");
  var distButtons = Array.prototype.slice.call(explorer.querySelectorAll("[data-city-district]"));
  var items = Array.prototype.slice.call(explorer.querySelectorAll(".cw-city-item"));
  if (!items.length) return;

  var totalCount = items.length;
  var activeDistrict = "";

  function fold(s) {
    return String(s || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase();
  }

  function applyFilter() {
    var raw = input ? input.value.trim() : "";
    var tokens = fold(raw).split(/\s+/).filter(Boolean);
    var counts = {};
    var shown = 0;

    items.forEach(function (li) {
      var dist = li.getAttribute("data-district") || "";
      var hay = li.getAttribute("data-search") || "";
      var textMatch = tokens.length === 0 || tokens.every(function (tok) { return hay.indexOf(tok) !== -1; });
      if (textMatch) counts[dist] = (counts[dist] || 0) + 1;
      var visible = textMatch && (!activeDistrict || dist === activeDistrict);
      li.hidden = !visible;
      if (visible) shown += 1;
    });

    distButtons.forEach(function (btn) {
      var d = btn.getAttribute("data-city-district");
      var isAct = activeDistrict === d;
      var c = counts[d] || 0;
      btn.classList.toggle("is-active", isAct);
      btn.classList.toggle("is-empty", c === 0);
      btn.setAttribute("aria-pressed", isAct ? "true" : "false");
      var badge = btn.querySelector("[data-dist-count]");
      if (badge) badge.textContent = String(c);
    });

    if (statusEl) {
      statusEl.textContent = (tokens.length || activeDistrict)
        ? "Showing " + shown + " of " + totalCount + " places"
        : totalCount + " places inside Patna · A-Z";
    }
    if (clearBtn) clearBtn.hidden = raw.length === 0;
    if (showAllBtn) showAllBtn.hidden = !(activeDistrict || tokens.length);
    if (emptyEl) emptyEl.hidden = shown > 0;
  }

  function resetAll() {
    activeDistrict = "";
    if (input) input.value = "";
    applyFilter();
  }

  distButtons.forEach(function (btn) {
    btn.addEventListener("click", function () {
      var d = btn.getAttribute("data-city-district");
      activeDistrict = activeDistrict === d ? "" : d;
      applyFilter();
    });
  });

  if (input) {
    input.addEventListener("input", applyFilter);
    input.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && input.value) {
        input.value = "";
        applyFilter();
      }
    });
  }
  if (clearBtn) {
    clearBtn.addEventListener("click", function () {
      if (input) {
        input.value = "";
        applyFilter();
        input.focus();
      }
    });
  }
  if (showAllBtn) showAllBtn.addEventListener("click", resetAll);
  if (resetBtn) resetBtn.addEventListener("click", resetAll);

  // Highlight jumped-to set card briefly when clicked from sidebar or Old to New Dictionary
  function flashTarget() {
    var h = (window.location.hash || "").replace(/^#/, "");
    if (!h) return;
    var el = document.getElementById(h);
    if (!el) return;
    var card = el.classList.contains("city-loc-block") ? el : el.closest(".city-loc-block");
    if (card) {
      card.classList.add("is-highlighted");
      setTimeout(function () { card.classList.remove("is-highlighted"); }, 2200);
    }
  }
  window.addEventListener("hashchange", flashTarget);
  if (window.location.hash) requestAnimationFrame(flashTarget);
})();
