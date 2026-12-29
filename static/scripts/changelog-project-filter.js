(function () {
  var bar = document.querySelector(".ww-project-filters");
  if (!bar) return;
  var buttons = Array.prototype.slice.call(bar.querySelectorAll(".ww-proj-filter"));
  var items = Array.prototype.slice.call(document.querySelectorAll("[data-project]"));
  var weeks = Array.prototype.slice.call(document.querySelectorAll(".ww-hey-week-wrap"));

  function applyFilter(filter) {
    buttons.forEach(function (btn) {
      var active = btn.getAttribute("data-filter") === filter;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    });

    items.forEach(function (el) {
      var proj = el.getAttribute("data-project") || "";
      var show = filter === "all" || (filter === "other" ? proj === "" : proj === filter);
      el.hidden = !show;
    });

    weeks.forEach(function (wk) {
      if (filter === "all") {
        wk.hidden = false;
        return;
      }
      var sel = filter === "other" ? '[data-project=""]' : '[data-project="' + filter + '"]';
      var hasMatch = wk.querySelector(sel) !== null;
      wk.hidden = !hasMatch;
    });
  }

  buttons.forEach(function (btn) {
    btn.addEventListener("click", function () {
      applyFilter(btn.getAttribute("data-filter") || "all");
    });
  });
})();
