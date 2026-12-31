(() => {
  const roots = document.querySelectorAll("[data-cw-search]");
  if (!roots.length) return;

  let indexPromise = null;
  const escHtml = (s) =>
    String(s || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");

  const fold = (s) =>
    (s || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase();

  const loadIndex = () => {
    if (!indexPromise) {
      indexPromise = fetch("/projects/starkodds/chanakya/search-index.json")
        .then((r) => (r.ok ? r.json() : []))
        .catch(() => []);
    }
    return indexPromise;
  };

  roots.forEach((wrap) => {
    const input = wrap.querySelector("input");
    const list = wrap.querySelector("[data-cw-results]");
    if (!input || !list) return;

    let activeIdx = -1;
    let current = [];

    const close = () => {
      list.innerHTML = "";
      list.hidden = true;
      activeIdx = -1;
    };

    const render = (items) => {
      current = items;
      activeIdx = -1;
      if (!items.length) {
        list.innerHTML = '<div class="cw-search-empty">No matching entries found.</div>';
        list.hidden = false;
        return;
      }
      list.innerHTML = items
        .map(
          (item, idx) =>
            `<a class="cw-search-item" href="${escHtml(item.url)}" data-idx="${idx}">` +
            `<span class="cw-search-title">${escHtml(item.title)}</span>` +
            `<span class="cw-search-kind">${escHtml(item.kind)}</span>` +
            `<span class="cw-search-desc">${escHtml(item.summary)}</span>` +
            `</a>`
        )
        .join("");
      list.hidden = false;
    };

    const onInput = async () => {
      const q = fold(input.value.trim());
      if (q.length < 2) {
        close();
        return;
      }
      const data = await loadIndex();
      const scored = [];
      for (const item of data) {
        const hayTitle = item.fold_title || fold(item.title);
        const hayAll = item.fold_all || fold(item.title + " " + item.summary + " " + (item.aliases || ""));
        let score = 0;
        if (hayTitle.startsWith(q)) score = 100;
        else if (hayTitle.includes(q)) score = 70;
        else if (hayAll.includes(q)) score = 30;
        if (score > 0) scored.push({ score, item });
      }
      scored.sort((a, b) => b.score - a.score || a.item.title.localeCompare(b.item.title));
      render(scored.slice(0, 8).map((x) => x.item));
    };

    input.addEventListener("focus", loadIndex, { once: true });
    input.addEventListener("input", onInput);
    input.addEventListener("keydown", (e) => {
      if (list.hidden) return;
      const links = list.querySelectorAll("a.cw-search-item");
      if (!links.length) return;
      if (e.key === "ArrowDown") {
        e.preventDefault();
        activeIdx = (activeIdx + 1) % links.length;
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        activeIdx = (activeIdx - 1 + links.length) % links.length;
      } else if (e.key === "Enter" && activeIdx >= 0) {
        e.preventDefault();
        links[activeIdx].click();
        return;
      } else if (e.key === "Escape") {
        close();
        return;
      } else {
        return;
      }
      links.forEach((el, i) => el.classList.toggle("is-focused", i === activeIdx));
    });

    document.addEventListener("click", (e) => {
      if (!wrap.contains(e.target)) close();
    });
  });
})();
