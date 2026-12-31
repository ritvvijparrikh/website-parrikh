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
    captions: root.querySelector("[data-story-captions]"),
    text: root.querySelector("[data-story-text]"),
    curtain: root.querySelector("[data-story-curtain]"),
    endScreen: root.querySelector("[data-story-end]"),
    startBtn: root.querySelector("[data-story-start]"),
    replayBtn: root.querySelector("[data-story-replay]"),
    toggleBtn: root.querySelector("[data-story-toggle]"),
    nextBtn: root.querySelector("[data-story-next]"),
    muteBtn: root.querySelector("[data-story-mute]"),
    ccBtn: root.querySelector("[data-story-cc]"),
    speedBtn: root.querySelector("[data-story-speed]"),
    time: root.querySelector("[data-story-time]"),
    scrubber: root.querySelector("[data-story-scrubber]"),
    chapters: root.querySelector("[data-story-chapters]"),
    tip: root.querySelector("[data-story-tip]"),
    cast: root.querySelector("[data-story-cast]"),
  };

  const SVG_NS = "http://www.w3.org/2000/svg";
  const SPEEDS = [1, 1.5, 2];
  const BREATH_GAP_MS = 550;
  const IMG_ACHARYA = "/projects/starkodds/chanakya/images/acharya-vishnugupta-character-design.jpg";
  const IMG_CANAKYA = "/projects/starkodds/chanakya/images/canakya-stage3-character-design.jpg";

  let data = null;
  let playing = false;
  let started = false;
  let speedIdx = 0;
  let currentTimeMs = 0;
  let lastFrameTs = null;
  let renderedBeatIdx = -1;
  let rafId = null;
  let muted = false;
  let captionsOn = true;
  let audioBeatIdx = -1;
  let postAudioWaitMs = 0;
  let chapterRanges = [];

  const audioEl = new Audio();
  audioEl.preload = "auto";
  const preloadEl = new Audio();
  preloadEl.preload = "auto";

  const easeInOut = (t) => (t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2);
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

  function fmtTime(ms) {
    const s = Math.max(0, Math.floor(ms / 1000));
    return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
  }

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

  function syncAudioForBeat(idx, localOffsetSec, shouldPlay) {
    const b = data.beats[idx];
    if (!b || !b.audio_url) {
      audioEl.pause();
      return;
    }
    if (audioBeatIdx !== idx) {
      audioBeatIdx = idx;
      postAudioWaitMs = 0;
      audioEl.src = b.audio_url;
      audioEl.currentTime = Math.max(0, localOffsetSec);
      const next = data.beats[idx + 1];
      if (next && next.audio_url) preloadEl.src = next.audio_url;
    } else if (Math.abs((audioEl.currentTime || 0) - localOffsetSec) > 0.35) {
      try {
        audioEl.currentTime = Math.max(0, localOffsetSec);
      } catch (_) {}
    }
    audioEl.muted = muted;
    audioEl.playbackRate = SPEEDS[speedIdx];
    if (shouldPlay && !muted) {
      if (audioEl.paused && !audioEl.ended) audioEl.play().catch(() => {});
    } else {
      audioEl.pause();
    }
  }

  function setPlaying(next) {
    playing = next;
    els.toggleBtn.innerHTML = playing ? "&#10074;&#10074;" : "&#9654;";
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
    postAudioWaitMs = 0;
    started = true;
    els.curtain.hidden = true;
    els.endScreen.hidden = true;
    renderFrame(currentTimeMs, true);
    if (autoPlay !== undefined) {
      setPlaying(autoPlay);
    } else if (playing) {
      syncAudioForBeat(clamped, 0, true);
    }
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

  function buildYouTubeChapters() {
    els.chapters.innerHTML = "";
    chapterRanges = data.acts.map((a, i) => {
      const startMs = a.start_ms;
      const endMs = i + 1 < data.acts.length ? data.acts[i + 1].start_ms : data.total_duration_ms;
      const seg = document.createElement("div");
      seg.className = "cw-yt-chap-seg";
      seg.style.flexGrow = String(endMs - startMs);
      seg.innerHTML = '<div class="cw-yt-chap-fill"></div>';
      els.chapters.appendChild(seg);
      return { act: a.act, title: a.title, startMs, endMs, fillEl: seg.firstElementChild };
    });
  }

  function updateChapterBars(ms) {
    chapterRanges.forEach((ch) => {
      const ratio = clamp((ms - ch.startMs) / Math.max(1, ch.endMs - ch.startMs), 0, 1);
      ch.fillEl.style.width = `${ratio * 100}%`;
    });
    els.time.textContent = `${fmtTime(ms)} / ${fmtTime(data.total_duration_ms)}`;
  }

  function setCharacterImgEverywhere(slug, imgSrc) {
    root.querySelectorAll(`[data-slug="${slug}"] img`).forEach((im) => {
      im.src = imgSrc;
    });
  }

  function setCharacterFallenEverywhere(slug, isFallen) {
    root.querySelectorAll(`[data-slug="${slug}"]`).forEach((el) => {
      el.classList.toggle("is-fallen", isFallen);
    });
  }

  function applySubBeatTwist(b, localT) {
    if (b.id === "b05") {
      setCharacterImgEverywhere("vishnugupta", localT >= 0.54 ? IMG_CANAKYA : IMG_ACHARYA);
    } else if (b.id === "b15") {
      const fallen = localT >= 0.56;
      setCharacterFallenEverywhere("senapati-bhadrasala", fallen);
      setCharacterFallenEverywhere("dhanananda", fallen);
    } else if (b.id === "b16") {
      setCharacterFallenEverywhere("parvatesvara", localT >= 0.52);
    } else if (b.id === "b20") {
      setCharacterImgEverywhere("vishnugupta", localT >= 0.62 ? IMG_ACHARYA : IMG_CANAKYA);
    }
  }

  function updateBeatContent(idx) {
    renderedBeatIdx = idx;
    const b = data.beats[idx];

    els.when.textContent = `${b.season}, ${b.year}`;
    els.act.textContent = `Act ${b.act} · ${b.act_title}`;
    els.where.innerHTML = `<a href="${b.focus.url}" target="_blank" rel="noopener">${b.focus.name}</a>`;
    els.where.querySelectorAll("a").forEach((a) => a.addEventListener("click", () => setPlaying(false)));

    els.mood.className = `cw-story-mood is-${b.mood}`;

    els.inset.className = `cw-story-inset is-${b.inset_side}`;
    els.roomLink.href = b.room.url;
    els.roomImg.src = b.room.plate;
    els.roomImg.alt = b.room.label;
    els.roomLabel.textContent = b.room.label;

    els.text.innerHTML = b.spoken_html || b.commentary_html;
    els.text.querySelectorAll("a").forEach((a) => a.addEventListener("click", () => setPlaying(false)));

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

    document.querySelectorAll(".cw-yt-tr-row").forEach((row) => {
      row.classList.toggle("is-current", Number(row.dataset.storyJump) === idx);
    });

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

    els.tokens.innerHTML = "";
    const movingSlugs = new Set(b.movements.map((m) => m.slug));

    const byCity = {};
    b.cast.forEach((c) => {
      if (movingSlugs.has(c.slug)) return;
      if (c.state === "fallen" && b.id !== "b15" && b.id !== "b16") return;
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

    // Bottom character rail
    els.cast.innerHTML = "";
    b.cast.forEach((c) => {
      const card = document.createElement("a");
      card.className = `cw-story-cast-card is-${c.faction} is-${c.state}`;
      card.dataset.slug = c.slug;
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

    const camT = easeInOut(clamp(localT / 0.28, 0, 1));
    const pushT = easeInOut(clamp((localT - 0.28) / 0.72, 0, 1));
    const prevZ = Math.min(prev.camera.zoom, 1.9);
    const baseZ = Math.min(b.camera.zoom, 1.9);
    const endZ = b.id === "b20" ? 1.08 : Math.min(baseZ + 0.12, 1.98);
    const camX = prev.camera.x + (b.camera.x - prev.camera.x) * camT;
    const camY = prev.camera.y + (b.camera.y - prev.camera.y) * camT;
    const camZ = (prevZ + (baseZ - prevZ) * camT) + (endZ - baseZ) * pushT;

    const halfViewX = 50 / camZ;
    const halfViewY = 50 / camZ;
    const cx = clamp(camX, halfViewX, 100 - halfViewX);
    const cy = clamp(camY, halfViewY, 100 - halfViewY);
    const tx = 50 - cx * camZ;
    const ty = 50 - cy * camZ;
    els.camera.style.transform = `translate3d(${tx}%, ${ty}%, 0) scale(${camZ})`;
    els.camera.style.setProperty("--inv-zoom", String((1 / camZ).toFixed(4)));

    const moveT = easeInOut(clamp((localT - 0.06) / 0.46, 0, 1));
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

    els.inset.classList.toggle("is-visible", localT >= 0.22 || !playing);
    applySubBeatTwist(b, localT);
    updateChapterBars(ms);
    els.scrubber.setAttribute("aria-valuenow", String(Math.round((ms / data.total_duration_ms) * 100)));
  }

  function tick(now) {
    if (!playing) {
      rafId = null;
      return;
    }
    const dt = lastFrameTs !== null ? Math.min(100, now - lastFrameTs) * SPEEDS[speedIdx] : 0;
    lastFrameTs = now;

    const idx = beatAtTime(currentTimeMs);
    const b = data.beats[idx];
    const useAudioMaster = !muted && b && b.audio_url && audioBeatIdx === idx;

    if (useAudioMaster) {
      if (audioEl.ended) {
        postAudioWaitMs += dt;
        const audioDurMs = Number.isFinite(audioEl.duration) ? audioEl.duration * 1000 : b.duration_ms - BREATH_GAP_MS;
        currentTimeMs = b.start_ms + Math.min(b.duration_ms, audioDurMs + postAudioWaitMs);
        if (postAudioWaitMs >= BREATH_GAP_MS) {
          postAudioWaitMs = 0;
          currentTimeMs = idx + 1 < data.beats.length ? data.beats[idx + 1].start_ms : data.total_duration_ms;
        }
      } else if (!audioEl.paused && audioEl.readyState >= 2) {
        currentTimeMs = b.start_ms + Math.min(b.duration_ms - 50, audioEl.currentTime * 1000);
      }
    } else {
      currentTimeMs += dt;
    }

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
      audioBeatIdx = -1;
      postAudioWaitMs = 0;
      renderFrame(0, true);
      setPlaying(true);
    });
    els.replayBtn.addEventListener("click", () => {
      currentTimeMs = 0;
      audioBeatIdx = -1;
      postAudioWaitMs = 0;
      renderFrame(0, true);
      setPlaying(true);
    });
    els.toggleBtn.addEventListener("click", () => {
      if (!started || currentTimeMs >= data.total_duration_ms) {
        currentTimeMs = 0;
        audioBeatIdx = -1;
        postAudioWaitMs = 0;
        renderFrame(0, true);
        setPlaying(true);
      } else {
        setPlaying(!playing);
      }
    });
    els.nextBtn.addEventListener("click", () => jumpToBeat(renderedBeatIdx + 1));
    els.speedBtn.addEventListener("click", () => {
      speedIdx = (speedIdx + 1) % SPEEDS.length;
      els.speedBtn.textContent = `${SPEEDS[speedIdx]}x`;
      audioEl.playbackRate = SPEEDS[speedIdx];
    });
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
    els.ccBtn.addEventListener("click", () => {
      captionsOn = !captionsOn;
      els.ccBtn.classList.toggle("is-active", captionsOn);
      els.captions.hidden = !captionsOn;
    });

    els.roomLink.addEventListener("click", () => setPlaying(false));

    // YouTube-style scrubber with hover chapter preview tooltip
    const scrubToEvent = (ev) => {
      const rect = els.scrubber.getBoundingClientRect();
      const ratio = clamp((ev.clientX - rect.left) / rect.width, 0, 1);
      currentTimeMs = ratio * data.total_duration_ms;
      postAudioWaitMs = 0;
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
      const rect = els.scrubber.getBoundingClientRect();
      const ratio = clamp((ev.clientX - rect.left) / rect.width, 0, 1);
      const hoverMs = ratio * data.total_duration_ms;
      const hb = data.beats[beatAtTime(hoverMs)];
      els.tip.hidden = false;
      els.tip.style.left = `${clamp(ratio * 100, 10, 90)}%`;
      els.tip.textContent = `${fmtTime(hoverMs)} · Act ${hb.act}: ${hb.act_title}`;
      if (dragging) scrubToEvent(ev);
    });
    els.scrubber.addEventListener("pointerleave", () => {
      if (!dragging) els.tip.hidden = true;
    });
    els.scrubber.addEventListener("pointerup", () => {
      dragging = false;
      els.tip.hidden = true;
    });

    // Clickable transcript timestamps & chapter headers
    document.querySelectorAll("[data-story-jump]").forEach((el) => {
      if (el.tagName === "BUTTON" || el.classList.contains("cw-yt-tr-chapter")) {
        el.addEventListener("click", () => {
          jumpToBeat(Number(el.dataset.storyJump), true);
          root.scrollIntoView({ behavior: "smooth", block: "start" });
        });
      }
    });

    document.addEventListener("keydown", (ev) => {
      if (ev.target && ["INPUT", "TEXTAREA"].includes(ev.target.tagName)) return;
      if (ev.code === "Space" || ev.key === "k") {
        ev.preventDefault();
        els.toggleBtn.click();
      } else if (ev.code === "ArrowRight") {
        jumpToBeat(renderedBeatIdx + 1);
      } else if (ev.code === "ArrowLeft") {
        jumpToBeat(renderedBeatIdx - 1);
      } else if (ev.key === "m") {
        els.muteBtn.click();
      } else if (ev.key === "c") {
        els.ccBtn.click();
      }
    });
  }

  fetch(src)
    .then((r) => r.json())
    .then((json) => {
      data = json;
      buildStaticPins();
      buildYouTubeChapters();
      wireControls();
      const params = new URLSearchParams(window.location.search);
      const sceneParam = parseInt(params.get("scene") || "", 10);
      if (Number.isFinite(sceneParam) && sceneParam >= 1 && sceneParam <= data.beats.length) {
        jumpToBeat(sceneParam - 1, false);
      } else {
        renderFrame(0, true);
      }
    })
    .catch((err) => {
      console.error("Failed to load Chanakya story data:", err);
    });
})();
