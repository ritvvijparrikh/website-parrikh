(() => {
  const root = document.querySelector("[data-cw-story]");
  if (!root) return;

  const src = root.getAttribute("data-src");
  const els = {
    viewport: root.querySelector("[data-story-viewport]"),
    camera: root.querySelector("[data-story-camera]"),
    svg: root.querySelector("[data-story-svg]"),
    pins: root.querySelector("[data-story-pins]"),
    tokens: root.querySelector("[data-story-tokens]"),
    mood: root.querySelector("[data-story-mood]"),
    when: root.querySelector("[data-story-when]"),
    act: root.querySelector("[data-story-act]"),
    where: root.querySelector("[data-story-where]"),
    inset: root.querySelector("[data-story-inset]"),
    roomLink: root.querySelector("[data-story-room-link]"),
    roomImg: root.querySelector("[data-story-room-img]"),
    roomLabel: root.querySelector("[data-story-room-label]"),
    curtain: root.querySelector("[data-story-curtain]"),
    endScreen: root.querySelector("[data-story-end]"),
    startBtn: root.querySelector("[data-story-start]"),
    replayBtn: root.querySelector("[data-story-replay]"),
    step: root.querySelector("[data-story-step]"),
    headline: root.querySelector("[data-story-headline]"),
    text: root.querySelector("[data-story-text]"),
    explore: root.querySelector("[data-story-explore]"),
    prevBtn: root.querySelector("[data-story-prev]"),
    nextBtn: root.querySelector("[data-story-next]"),
    toggleBtn: root.querySelector("[data-story-toggle]"),
    speedBtn: root.querySelector("[data-story-speed]"),
    muteBtn: root.querySelector("[data-story-mute]"),
    scrubber: root.querySelector("[data-story-scrubber]"),
    progress: root.querySelector("[data-story-progress]"),
    ticks: root.querySelector("[data-story-ticks]"),
    acts: root.querySelector("[data-story-acts]"),
    cast: root.querySelector("[data-story-cast]"),
  };

  const SVG_NS = "http://www.w3.org/2000/svg";
  const SPEEDS = [1, 1.5, 2];
  let data = null;
  let playing = false;
  let started = false;
  let speedIdx = 0;
  let currentTimeMs = 0;
  let lastFrameTs = null;
  let renderedBeatIdx = -1;
  let rafId = null;
  let muted = false;
  let audioBeatIdx = -1;
  const audioEl = new Audio();
  audioEl.preload = "auto";
  const preloadEl = new Audio();
  preloadEl.preload = "auto";

  function syncAudioForBeat(idx, localOffsetSec, shouldPlay) {
    const b = data.beats[idx];
    if (!b || !b.audio_url) {
      audioEl.pause();
      return;
    }
    if (audioBeatIdx !== idx) {
      audioBeatIdx = idx;
      audioEl.src = b.audio_url;
      audioEl.currentTime = Math.max(0, localOffsetSec);
      const next = data.beats[idx + 1];
      if (next && next.audio_url) {
        preloadEl.src = next.audio_url;
      }
    } else if (Math.abs((audioEl.currentTime || 0) - localOffsetSec) > 0.45) {
      try {
        audioEl.currentTime = Math.max(0, localOffsetSec);
      } catch (_) {}
    }
    audioEl.muted = muted;
    audioEl.playbackRate = SPEEDS[speedIdx];
    if (shouldPlay && !muted) {
      if (audioEl.paused && !audioEl.ended) {
        audioEl.play().catch(() => {});
      }
    } else {
      audioEl.pause();
    }
  }

  const easeInOut = (t) => (t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2);
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

  function quadPoint(p0, p1, p2, t) {
    const mt = 1 - t;
    return {
      x: mt * mt * p0.x + 2 * mt * t * p1.x + t * t * p2.x,
      y: mt * mt * p0.y + 2 * mt * t * p1.y + t * t * p2.y,
    };
  }

  function controlPoint(a, b) {
    const mx = (a.x + b.x) / 2;
    const my = (a.y + b.y) / 2;
    const dist = Math.hypot(b.x - a.x, b.y - a.y);
    const lift = Math.min(8, dist * 0.22);
    return { x: mx, y: my - lift };
  }

  function beatAtTime(ms) {
    const beats = data.beats;
    for (let i = beats.length - 1; i >= 0; i--) {
      if (ms >= beats[i].start_ms) return i;
    }
    return 0;
  }

  function setPlaying(next) {
    playing = next;
    els.toggleBtn.innerHTML = playing ? "&#10074;&#10074; Pause" : "&#9654; Play";
    if (playing) {
      started = true;
      els.curtain.hidden = true;
      els.endScreen.hidden = true;
      const idx = beatAtTime(currentTimeMs);
      const b = data.beats[idx];
      syncAudioForBeat(idx, (currentTimeMs - b.start_ms) / 1000, true);
      lastFrameTs = performance.now();
      if (!rafId) rafId = requestAnimationFrame(tick);
    } else {
      audioEl.pause();
      lastFrameTs = null;
    }
  }

  function jumpToBeat(idx, autoPlay) {
    const clamped = clamp(idx, 0, data.beats.length - 1);
    currentTimeMs = data.beats[clamped].start_ms;
    started = true;
    els.curtain.hidden = true;
    els.endScreen.hidden = true;
    renderFrame(currentTimeMs, true);
    if (autoPlay !== undefined) setPlaying(autoPlay);
  }

  function buildStaticPins() {
    els.pins.innerHTML = "";
    data.pins.forEach((pin) => {
      const a = document.createElement("a");
      a.className = "cw-story-pin";
      a.href = pin.url;
      a.target = "_blank";
      a.rel = "noopener";
      a.dataset.geo = pin.slug;
      a.title = pin.modern_ref ? `${pin.name} (${pin.modern_ref})` : pin.name;
      a.style.left = `${pin.x}%`;
      a.style.top = `${pin.y}%`;
      a.innerHTML = `<span class="cw-story-pin-dot"></span><span class="cw-story-pin-label">${pin.name}</span>`;
      a.addEventListener("click", () => setPlaying(false));
      els.pins.appendChild(a);
    });
  }

  function buildTimelineChrome() {
    els.ticks.innerHTML = "";
    data.beats.forEach((b, i) => {
      const tick = document.createElement("span");
      tick.className = "cw-story-tick";
      tick.style.left = `${(b.start_ms / data.total_duration_ms) * 100}%`;
      tick.title = `${b.season}, ${b.year}: ${b.headline}`;
      tick.dataset.index = String(i);
      els.ticks.appendChild(tick);
    });

    els.acts.innerHTML = "";
    data.acts.forEach((a) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "cw-story-act-btn";
      btn.dataset.act = String(a.act);
      btn.textContent = `Act ${a.act}: ${a.title}`;
      btn.addEventListener("click", () => jumpToBeat(a.start_index, true));
      els.acts.appendChild(btn);
    });
  }

  function updateBeatContent(idx) {
    renderedBeatIdx = idx;
    const b = data.beats[idx];
    const total = data.beats.length;

    els.when.textContent = `${b.season}, ${b.year}`;
    els.act.textContent = `Act ${b.act} · ${b.act_title}`;
    els.where.innerHTML = `<a href="${b.focus.url}" target="_blank" rel="noopener">${b.focus.name}</a> &rarr; <a href="${b.room.url}" target="_blank" rel="noopener">${b.room.label}</a>`;
    els.where.querySelectorAll("a").forEach((a) => a.addEventListener("click", () => setPlaying(false)));

    els.mood.className = `cw-story-mood is-${b.mood}`;

    // Architectural inset + clean in-room cast strip
    els.inset.className = `cw-story-inset is-${b.inset_side}`;
    els.roomLink.href = b.room.url;
    els.roomImg.src = b.room.plate;
    els.roomImg.alt = b.room.label;
    els.roomLabel.textContent = b.room.label;

    let roomCastBar = els.inset.querySelector("[data-story-room-cast]");
    if (!roomCastBar) {
      roomCastBar = document.createElement("div");
      roomCastBar.className = "cw-story-inset-cast";
      roomCastBar.setAttribute("data-story-room-cast", "");
      els.inset.appendChild(roomCastBar);
    }
    const focusCast = b.cast.filter((c) => c.state === "active" || c.state === "moving").slice(0, 4);
    roomCastBar.innerHTML = focusCast
      .map(
        (c) =>
          `<a class="cw-inset-chip is-${c.faction}" href="${c.url}" target="_blank" rel="noopener" title="${c.name}"><span class="cw-inset-chip-av"><img src="${c.image}" alt="${c.name}"></span><span>${c.name}</span></a>`
      )
      .join("");
    roomCastBar.querySelectorAll("a").forEach((a) => a.addEventListener("click", () => setPlaying(false)));

    els.step.textContent = `${String(idx + 1).padStart(2, "0")} / ${total}`;
    els.headline.textContent = b.headline;
    els.text.innerHTML = b.commentary_html;
    els.text.querySelectorAll("a").forEach((a) => a.addEventListener("click", () => setPlaying(false)));

    els.explore.innerHTML = "";
    b.explore.forEach((item) => {
      const a = document.createElement("a");
      a.className = "cw-story-pill";
      a.href = item.url;
      a.target = "_blank";
      a.rel = "noopener";
      a.innerHTML = `<span>${item.kind}:</span> ${item.label} &#8599;`;
      a.addEventListener("click", () => setPlaying(false));
      els.explore.appendChild(a);
    });

    // Highlight ONLY the focus city pin (other pins stay quiet micro-dots until hovered)
    const relevantGeos = new Set([b.focus.slug]);
    b.movements.forEach((m) => {
      relevantGeos.add(m.from.slug);
      relevantGeos.add(m.to.slug);
    });
    els.pins.querySelectorAll(".cw-story-pin").forEach((el) => {
      const g = el.dataset.geo;
      el.classList.toggle("is-focus", g === b.focus.slug);
      el.classList.toggle("is-endpoint", g !== b.focus.slug && relevantGeos.has(g));
    });

    els.acts.querySelectorAll(".cw-story-act-btn").forEach((btn) => {
      btn.classList.toggle("is-active", Number(btn.dataset.act) === b.act);
    });

    document.querySelectorAll(".cw-story-table tbody tr").forEach((tr) => {
      tr.classList.toggle("is-current", Number(tr.dataset.storyJump) === idx);
    });

    // Render restrained SVG territory washes, focus beacon, and animated travel arcs
    els.svg.innerHTML = "";
    b.washes.forEach((w) => {
      const ell = document.createElementNS(SVG_NS, "ellipse");
      ell.setAttribute("cx", String(w.x * 10));
      ell.setAttribute("cy", String(w.y * 5.625));
      ell.setAttribute("rx", String(w.rx * 10));
      ell.setAttribute("ry", String(w.ry * 5.625));
      ell.setAttribute("class", `cw-wash is-${w.faction}`);
      els.svg.appendChild(ell);
    });

    const ring = document.createElementNS(SVG_NS, "circle");
    ring.setAttribute("cx", String(b.focus.x * 10));
    ring.setAttribute("cy", String(b.focus.y * 5.625));
    ring.setAttribute("r", "12");
    ring.setAttribute("class", "cw-focus-ring");
    els.svg.appendChild(ring);

    b.movements.forEach((mv, mi) => {
      const p0 = { x: mv.from.x * 10, y: mv.from.y * 5.625 };
      const p2 = { x: mv.to.x * 10, y: mv.to.y * 5.625 };
      const p1 = controlPoint(p0, p2);
      const path = document.createElementNS(SVG_NS, "path");
      path.setAttribute("d", `M ${p0.x} ${p0.y} Q ${p1.x} ${p1.y} ${p2.x} ${p2.y}`);
      path.setAttribute("class", `cw-arc is-${mv.faction} is-${mv.style}`);
      path.dataset.moveIndex = String(mi);
      els.svg.appendChild(path);
      const len = path.getTotalLength();
      path.style.strokeDasharray = `${len}`;
      path.style.strokeDashoffset = `${len}`;
      path.dataset.len = String(len);
    });

    // Classy Map Tokens:
    // 1. Moving characters glide solo along their Bezier arc (crisp circular face, label on hover only)
    // 2. Stationary characters at each city collapse into a neat, tight editorial avatar stack (max 3 avatars, zero colliding text bars)
    els.tokens.innerHTML = "";
    const movingSlugs = new Set(b.movements.map((m) => m.slug));

    // Group non-moving active/background characters by city (only show active city + at most 1 secondary city)
    const byCity = {};
    b.cast.forEach((c) => {
      if (movingSlugs.has(c.slug)) return;
      if (c.state === "fallen") return;
      if (c.at !== b.focus.slug && c.state !== "active") return;
      (byCity[c.at] = byCity[c.at] || []).push(c);
    });

    Object.entries(byCity).forEach(([citySlug, members]) => {
      const anchor = members[0];
      const stack = document.createElement("div");
      stack.className = "cw-token-stack";
      stack.dataset.geo = citySlug;
      stack.style.left = `${anchor.x}%`;
      stack.style.top = `${anchor.y}%`;

      members.slice(0, 3).forEach((c) => {
        const a = document.createElement("a");
        a.className = `cw-token-dot is-${c.faction} is-${c.state}`;
        a.href = c.url;
        a.target = "_blank";
        a.rel = "noopener";
        a.dataset.slug = c.slug;
        a.title = `${c.name} (${c.at_name})`;
        a.innerHTML = `<span class="cw-token-face"><img src="${c.image}" alt="${c.name}"></span><span class="cw-token-tip">${c.name}</span>`;
        a.addEventListener("click", () => setPlaying(false));
        stack.appendChild(a);
      });
      els.tokens.appendChild(stack);
    });

    // Moving tokens (gliding along Bezier arcs)
    b.movements.forEach((mv) => {
      const a = document.createElement("a");
      a.className = `cw-token-dot is-moving is-${mv.faction}`;
      a.href = mv.url;
      a.target = "_blank";
      a.rel = "noopener";
      a.dataset.slug = mv.slug;
      a.dataset.moving = "1";
      a.title = `${mv.name}: ${mv.from.name} to ${mv.to.name}`;
      a.style.left = `${mv.from.x}%`;
      a.style.top = `${mv.from.y}%`;
      a.innerHTML = `<span class="cw-token-face"><img src="${mv.image}" alt="${mv.name}"></span><span class="cw-token-tip is-pinned">${mv.name}</span>`;
      a.addEventListener("click", () => setPlaying(false));
      els.tokens.appendChild(a);
    });

    // Bottom active cast rail (all names cleanly legible, zero overlap)
    els.cast.innerHTML = "";
    b.cast.forEach((c) => {
      const card = document.createElement("a");
      card.className = `cw-story-cast-card is-${c.faction} is-${c.state}`;
      card.href = c.url;
      card.target = "_blank";
      card.rel = "noopener";
      const locLabel = c.state === "fallen" ? "Fallen" : c.state === "moving" ? `To ${c.at_name}` : c.at_name;
      card.innerHTML = `
        <span class="cw-story-cast-avatar"><img src="${c.image}" alt="${c.name}"></span>
        <span class="cw-story-cast-meta">
          <strong>${c.name}</strong>
          <small>${locLabel}</small>
        </span>
      `;
      card.addEventListener("mouseenter", () => {
        const tok = els.tokens.querySelector(`[data-slug="${c.slug}"]`);
        if (tok) tok.classList.add("is-hovered");
      });
      card.addEventListener("mouseleave", () => {
        const tok = els.tokens.querySelector(`[data-slug="${c.slug}"]`);
        if (tok) tok.classList.remove("is-hovered");
      });
      card.addEventListener("click", () => setPlaying(false));
      els.cast.appendChild(card);
    });
  }

  function renderFrame(ms, forceBeat) {
    const idx = beatAtTime(ms);
    const beatChanged = forceBeat || idx !== renderedBeatIdx;
    if (beatChanged) {
      updateBeatContent(idx);
    }

    const b = data.beats[idx];
    if (beatChanged) {
      syncAudioForBeat(idx, (ms - b.start_ms) / 1000, playing);
    }
    const prev = idx > 0 ? data.beats[idx - 1] : b;
    const localT = clamp((ms - b.start_ms) / b.duration_ms, 0, 1);

    // Smooth camera pan/zoom (capped at refined 1.95x max so map typography stays crisp)
    const camT = easeInOut(clamp(localT / 0.34, 0, 1));
    const prevZ = Math.min(prev.camera.zoom, 1.95);
    const nextZ = Math.min(b.camera.zoom, 1.95);
    const camX = prev.camera.x + (b.camera.x - prev.camera.x) * camT;
    const camY = prev.camera.y + (b.camera.y - prev.camera.y) * camT;
    const camZ = prevZ + (nextZ - prevZ) * camT;

    const halfViewX = 50 / camZ;
    const halfViewY = 50 / camZ;
    const cx = clamp(camX, halfViewX, 100 - halfViewX);
    const cy = clamp(camY, halfViewY, 100 - halfViewY);
    const tx = 50 - cx * camZ;
    const ty = 50 - cy * camZ;
    els.camera.style.transform = `translate3d(${tx}%, ${ty}%, 0) scale(${camZ})`;
    // Inverse zoom factor so pins, labels, and avatar circles stay crisp constant screen size
    els.camera.style.setProperty("--inv-zoom", String((1 / camZ).toFixed(4)));

    const moveT = easeInOut(clamp(localT / 0.5, 0, 1));
    b.movements.forEach((mv, mi) => {
      const path = els.svg.querySelector(`path[data-move-index="${mi}"]`);
      if (path) {
        const len = Number(path.dataset.len || 0);
        path.style.strokeDashoffset = String(len * (1 - moveT));
      }
      const tok = els.tokens.querySelector(`[data-slug="${mv.slug}"][data-moving="1"]`);
      if (tok) {
        const p0 = { x: mv.from.x, y: mv.from.y };
        const p2 = { x: mv.to.x, y: mv.to.y };
        const p1 = controlPoint(p0, p2);
        const pt = quadPoint(p0, p1, p2, moveT);
        tok.style.left = `${pt.x}%`;
        tok.style.top = `${pt.y}%`;
      }
    });

    const showInset = localT >= 0.16 || !playing;
    els.inset.classList.toggle("is-visible", showInset);

    const pct = clamp((ms / data.total_duration_ms) * 100, 0, 100);
    els.progress.style.width = `${pct}%`;
    els.scrubber.setAttribute("aria-valuenow", String(Math.round(pct)));
  }

  function tick(now) {
    if (!playing) {
      rafId = null;
      return;
    }
    if (lastFrameTs !== null) {
      const dt = Math.min(100, now - lastFrameTs) * SPEEDS[speedIdx];
      currentTimeMs += dt;
    }
    lastFrameTs = now;

    if (currentTimeMs >= data.total_duration_ms) {
      currentTimeMs = data.total_duration_ms;
      renderFrame(currentTimeMs, false);
      setPlaying(false);
      els.endScreen.hidden = false;
      rafId = null;
      return;
    }

    renderFrame(currentTimeMs, false);
    rafId = requestAnimationFrame(tick);
  }

  function wireControls() {
    els.startBtn.addEventListener("click", () => {
      currentTimeMs = 0;
      renderFrame(0, true);
      setPlaying(true);
    });
    els.replayBtn.addEventListener("click", () => {
      currentTimeMs = 0;
      renderFrame(0, true);
      setPlaying(true);
    });
    els.toggleBtn.addEventListener("click", () => {
      if (!started || currentTimeMs >= data.total_duration_ms) {
        currentTimeMs = 0;
        renderFrame(0, true);
        setPlaying(true);
      } else {
        setPlaying(!playing);
      }
    });
    els.prevBtn.addEventListener("click", () => jumpToBeat(renderedBeatIdx - 1));
    els.nextBtn.addEventListener("click", () => jumpToBeat(renderedBeatIdx + 1));
    els.speedBtn.addEventListener("click", () => {
      speedIdx = (speedIdx + 1) % SPEEDS.length;
      els.speedBtn.textContent = `${SPEEDS[speedIdx]}x`;
      audioEl.playbackRate = SPEEDS[speedIdx];
    });
    if (els.muteBtn) {
      els.muteBtn.addEventListener("click", () => {
        muted = !muted;
        audioEl.muted = muted;
        els.muteBtn.innerHTML = muted ? "&#128263;" : "&#128266;";
        if (playing && !muted) {
          const idx = beatAtTime(currentTimeMs);
          syncAudioForBeat(idx, (currentTimeMs - data.beats[idx].start_ms) / 1000, true);
        } else if (muted) {
          audioEl.pause();
        }
      });
    }

    els.roomLink.addEventListener("click", () => setPlaying(false));

    const scrubToEvent = (ev) => {
      const rect = els.scrubber.getBoundingClientRect();
      const ratio = clamp((ev.clientX - rect.left) / rect.width, 0, 1);
      currentTimeMs = ratio * data.total_duration_ms;
      started = true;
      els.curtain.hidden = true;
      els.endScreen.hidden = true;
      renderFrame(currentTimeMs, true);
    };
    let dragging = false;
    els.scrubber.addEventListener("pointerdown", (ev) => {
      dragging = true;
      els.scrubber.setPointerCapture(ev.pointerId);
      scrubToEvent(ev);
    });
    els.scrubber.addEventListener("pointermove", (ev) => {
      if (dragging) scrubToEvent(ev);
    });
    els.scrubber.addEventListener("pointerup", () => {
      dragging = false;
    });

    document.querySelectorAll("[data-story-jump]").forEach((el) => {
      if (el.tagName === "BUTTON") {
        el.addEventListener("click", () => {
          jumpToBeat(Number(el.dataset.storyJump), true);
          root.scrollIntoView({ behavior: "smooth", block: "start" });
        });
      }
    });

    document.addEventListener("keydown", (ev) => {
      if (ev.target && ["INPUT", "TEXTAREA"].includes(ev.target.tagName)) return;
      if (ev.code === "Space") {
        ev.preventDefault();
        els.toggleBtn.click();
      } else if (ev.code === "ArrowRight") {
        jumpToBeat(renderedBeatIdx + 1);
      } else if (ev.code === "ArrowLeft") {
        jumpToBeat(renderedBeatIdx - 1);
      }
    });
  }

  fetch(src)
    .then((r) => r.json())
    .then((json) => {
      data = json;
      buildStaticPins();
      buildTimelineChrome();
      wireControls();
      const params = new URLSearchParams(window.location.search);
      const reqScene = Number(params.get("scene"));
      if (reqScene >= 1 && reqScene <= data.beats.length) {
        if (els.curtain) els.curtain.hidden = true;
        jumpToBeat(reqScene - 1, false);
      } else {
        renderFrame(0, true);
      }
    })
    .catch((err) => {
      console.error("Failed to load Chanakya story data:", err);
    });
})();
