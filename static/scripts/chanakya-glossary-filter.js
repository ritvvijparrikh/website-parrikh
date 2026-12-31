(() => {
  const input = document.querySelector("[data-glossary-filter]");
  if (!input) return;

  const statusEl = document.querySelector("[data-glossary-status]");
  const clearBtn = document.querySelector("[data-glossary-clear]");
  const emptyEl = document.querySelector("[data-glossary-empty]");
  const sections = Array.from(document.querySelectorAll("[data-glossary-section]"));
  const navPills = Array.from(document.querySelectorAll("[data-glossary-jump]"));

  const fold = (s) =>
    String(s || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase();

  const totalRows = sections.reduce(
    (sum, sec) => sum + sec.querySelectorAll("tbody tr[data-search]").length,
    0
  );

  const applyFilter = () => {
    const raw = input.value.trim();
    const tokens = fold(raw).split(/\s+/).filter(Boolean);
    let shownTotal = 0;

    sections.forEach((sec) => {
      const rows = Array.from(sec.querySelectorAll("tbody tr[data-search]"));
      let shownSec = 0;
      rows.forEach((tr) => {
        const hay = tr.getAttribute("data-search") || "";
        const match = tokens.length === 0 || tokens.every((tok) => hay.includes(tok));
        tr.hidden = !match;
        if (match) shownSec += 1;
      });
      sec.hidden = shownSec === 0;
      const badge = sec.querySelector("[data-section-count]");
      if (badge) {
        badge.textContent = tokens.length ? `${shownSec} of ${rows.length}` : `${rows.length}`;
      }
      const secId = sec.id;
      const pill = navPills.find((p) => p.getAttribute("href") === `#${secId}`);
      if (pill) {
        pill.classList.toggle("is-empty", shownSec === 0);
        const pillCount = pill.querySelector("[data-pill-count]");
        if (pillCount) pillCount.textContent = String(shownSec);
      }
      shownTotal += shownSec;
    });

    if (statusEl) {
      statusEl.textContent = tokens.length
        ? `Showing ${shownTotal} of ${totalRows} matching entries`
        : `${totalRows} consolidated entries across ${sections.length} categories`;
    }
    if (clearBtn) {
      clearBtn.hidden = raw.length === 0;
    }
    if (emptyEl) {
      emptyEl.hidden = shownTotal > 0;
    }
  };

  input.addEventListener("input", applyFilter);
  input.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && input.value) {
      input.value = "";
      applyFilter();
    }
  });
  if (clearBtn) {
    clearBtn.addEventListener("click", () => {
      input.value = "";
      applyFilter();
      input.focus();
    });
  }

  // If URL carries a legacy #anchor or ?q= query, ensure row is visible and highlighted
  const params = new URLSearchParams(window.location.search);
  const qParam = params.get("q");
  if (qParam) {
    input.value = qParam;
  }
  applyFilter();

  const highlightHash = () => {
    const hash = window.location.hash.replace(/^#/, "");
    if (!hash) return;
    const target = document.getElementById(hash);
    if (!target) return;
    const row = target.closest("tr");
    if (row) {
      if (row.hidden) {
        input.value = "";
        applyFilter();
      }
      row.classList.add("is-highlighted");
      row.scrollIntoView({ behavior: "smooth", block: "center" });
      setTimeout(() => row.classList.remove("is-highlighted"), 2600);
    }
  };

  window.addEventListener("hashchange", highlightHash);
  if (window.location.hash) {
    requestAnimationFrame(highlightHash);
  }
})();
