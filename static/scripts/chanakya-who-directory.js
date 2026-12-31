(() => {
  const root = document.querySelector("[data-who-explorer]");
  if (!root) return;

  const searchInput = root.querySelector("[data-who-search]");
  const clearBtn = root.querySelector("[data-who-clear]");
  const statusEl = root.querySelector("[data-who-status]");
  const emptyEl = root.querySelector("[data-who-empty]");
  const showAllBtn = root.querySelector("[data-who-show-all]");

  const scopeBtns = Array.from(root.querySelectorAll("[data-who-scope]"));
  const provBtns = Array.from(root.querySelectorAll("[data-who-prov]"));
  const viewBtns = Array.from(root.querySelectorAll("[data-who-view]"));

  const factionPane = root.querySelector("[data-who-pane='faction']");
  const azPane = root.querySelector("[data-who-pane='az']");
  const factionSections = Array.from(root.querySelectorAll("[data-who-faction]"));
  const factionItems = Array.from(root.querySelectorAll("[data-who-pane='faction'] [data-who-item]"));
  const azItems = Array.from(root.querySelectorAll("[data-who-pane='az'] [data-who-item]"));

  const state = {
    query: "",
    scope: "all",
    prov: "all",
    view: "faction",
  };

  const fold = (s) =>
    String(s || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase();

  const matches = (el, tokens) => {
    if (state.scope === "episodes" && el.getAttribute("data-in-eps") !== "1") return false;
    if (state.scope === "portrait" && el.getAttribute("data-has-portrait") !== "1") return false;
    if (state.scope === "voice" && el.getAttribute("data-has-voice") !== "1") return false;
    if (state.prov !== "all" && el.getAttribute("data-prov") !== state.prov) return false;
    if (tokens.length > 0) {
      const hay = el.getAttribute("data-search") || "";
      if (!tokens.every((t) => hay.includes(t))) return false;
    }
    return true;
  };

  const apply = () => {
    const tokens = fold(state.query.trim()).split(/\s+/).filter(Boolean);
    const total = azItems.length;
    let shown = 0;

    azItems.forEach((el) => {
      const ok = matches(el, tokens);
      el.hidden = !ok;
      if (ok) shown += 1;
    });

    factionItems.forEach((el) => {
      el.hidden = !matches(el, tokens);
    });

    factionSections.forEach((sec) => {
      const subBlocks = Array.from(sec.querySelectorAll("[data-who-tier-group]"));
      let secShown = 0;
      subBlocks.forEach((grp) => {
        const items = Array.from(grp.querySelectorAll("[data-who-item]"));
        const gShown = items.filter((i) => !i.hidden).length;
        grp.hidden = gShown === 0;
        const gc = grp.querySelector("[data-tier-count]");
        if (gc) gc.textContent = String(gShown);
        secShown += gShown;
      });
      sec.hidden = secShown === 0;
      const sc = sec.querySelector("[data-faction-count]");
      if (sc) sc.textContent = String(secShown);
    });

    if (factionPane) factionPane.hidden = state.view !== "faction";
    if (azPane) azPane.hidden = state.view !== "az";

    const filtered = tokens.length > 0 || state.scope !== "all" || state.prov !== "all";
    if (statusEl) {
      statusEl.textContent = filtered
        ? `Showing ${shown} of ${total} characters`
        : `${total} characters across ${factionSections.length} realms`;
    }
    if (clearBtn) clearBtn.hidden = state.query.length === 0;
    if (showAllBtn) showAllBtn.hidden = !filtered;
    if (emptyEl) emptyEl.hidden = shown > 0;

    scopeBtns.forEach((b) => {
      const active = b.getAttribute("data-who-scope") === state.scope;
      b.classList.toggle("is-active", active);
      b.setAttribute("aria-pressed", String(active));
    });
    provBtns.forEach((b) => {
      const active = b.getAttribute("data-who-prov") === state.prov;
      b.classList.toggle("is-active", active);
      b.setAttribute("aria-pressed", String(active));
    });
    viewBtns.forEach((b) => {
      const active = b.getAttribute("data-who-view") === state.view;
      b.classList.toggle("is-active", active);
      b.setAttribute("aria-pressed", String(active));
    });
  };

  if (searchInput) {
    searchInput.addEventListener("input", () => {
      state.query = searchInput.value;
      apply();
    });
    searchInput.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && searchInput.value) {
        searchInput.value = "";
        state.query = "";
        apply();
      }
    });
  }
  if (clearBtn) {
    clearBtn.addEventListener("click", () => {
      if (searchInput) {
        searchInput.value = "";
        searchInput.focus();
      }
      state.query = "";
      apply();
    });
  }
  if (showAllBtn) {
    showAllBtn.addEventListener("click", () => {
      if (searchInput) searchInput.value = "";
      state.query = "";
      state.scope = "all";
      state.prov = "all";
      apply();
    });
  }
  scopeBtns.forEach((b) => {
    b.addEventListener("click", () => {
      const val = b.getAttribute("data-who-scope");
      state.scope = state.scope === val && val !== "all" ? "all" : val;
      apply();
    });
  });
  provBtns.forEach((b) => {
    b.addEventListener("click", () => {
      const val = b.getAttribute("data-who-prov");
      state.prov = state.prov === val ? "all" : val;
      apply();
    });
  });
  viewBtns.forEach((b) => {
    b.addEventListener("click", () => {
      state.view = b.getAttribute("data-who-view") || "faction";
      apply();
    });
  });

  apply();
})();
