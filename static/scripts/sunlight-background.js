(function () {
  const VERT_SRC = `
attribute vec2 aPos;
varying vec2 vUv;
void main() {
  vUv = aPos * 0.5 + 0.5;
  gl_Position = vec4(aPos, 0.0, 1.0);
}
`;

  const FRAG_SRC = `
precision highp float;

varying vec2 vUv;
uniform vec2 uRes;
uniform float uHour;   // 0.0 .. 24.0
uniform float uDark;   // 0.0 = pure white + subtle neutral gray sunlight, 1.0 = Tokyo Night dark mode
uniform float uScroll; // gentle vertical parallax

float hash21(vec2 p) {
  p = fract(p * vec2(127.1, 311.7));
  p += dot(p, p + 34.23);
  return fract(p.x * p.y);
}

// ---------------------------------------------------------------------------
// 24-Hour Solar / Lunar Arc
// ---------------------------------------------------------------------------
vec3 getSkyArc(float hour, float dark) {
  float dayPhase = clamp((hour - 6.0) / 12.5, 0.0, 1.0) * 2.0 - 1.0;
  float nightHour = hour < 6.0 ? hour + 24.0 : hour;
  float nightPhase = clamp((nightHour - 18.5) / 11.5, 0.0, 1.0) * 2.0 - 1.0;

  float phase = mix(dayPhase, nightPhase, dark);
  float elevNorm = cos(phase * 1.5707963);
  float afternoon = smoothstep(-0.15, 0.85, dayPhase);
  return vec3(phase, elevNorm, afternoon);
}

// ---------------------------------------------------------------------------
// Architectural Window Sunlight (Clean Matte Gallery Surface)
// Pure #FFFFFF reading space + subtle neutral-gray window squares moving over 24h.
// Returns vec3(skySquareMask [0..1], sashMullion [0..1], softAtmosphericGlow [0..1])
// ---------------------------------------------------------------------------
vec3 sampleModernSunlight(vec2 uv, float aspect, vec3 arc) {
  float phase = arc.x;      // -1 = Morning (East/Right), 0 = Noon, +1 = Afternoon (West/Left)
  float elevNorm = arc.y;

  vec2 p = vec2((uv.x - 0.5) * aspect, uv.y - 0.5);
  p.y -= uScroll * 0.12;

  // Natural physical slant & elongation across the gallery wall
  float slant = phase * 0.38;
  float stretchY = mix(1.56, 1.0, elevNorm);

  // Staged toward the right so primary reading typography stays serene pure white
  float beamCenterX = (0.24 - phase * 0.28) * aspect;
  float wx = (p.x - beamCenterX) - p.y * slant;
  float wy = p.y / stretchY;

  // Ultra-clean optical penumbra: crisp near top architectural reveal, silky diffused below
  float penumbra = mix(0.044, 0.020, elevNorm) + (1.0 - uv.y) * 0.042;

  // Grand 2x2 architectural skylight / studio window aperture
  float halfW = mix(0.56, 0.70, elevNorm);
  float halfH = 0.58;
  float winX = 1.0 - smoothstep(halfW - penumbra * 1.4, halfW + penumbra * 1.4, abs(wx));
  float winY = 1.0 - smoothstep(halfH - penumbra * 1.6, halfH + penumbra * 1.6, abs(wy - 0.06));
  float windowOpen = clamp(winX * winY, 0.0, 1.0);

  // Calm hero typography protection (left upper reading area stays pure white)
  float heroCopyMask = smoothstep(0.32, 0.56, uv.x) + smoothstep(0.44, 0.16, uv.y) * 0.85;
  windowOpen *= clamp(heroCopyMask, 0.0, 1.0);

  // Clean minimalist architectural mullion & transom bars
  float vMullion = 1.0 - smoothstep(0.014, 0.028 + penumbra * 0.45, abs(wx));
  float hTransom = 1.0 - smoothstep(0.012, 0.025 + penumbra * 0.45, abs(wy - 0.16));
  float sashBar  = clamp(max(vMullion, hTransom) * 0.92, 0.0, 1.0);

  // Broad, silky ambient glow around the window edges
  float glowX = 1.0 - smoothstep(halfW * 0.7, halfW * 1.45, abs(wx));
  float glowY = 1.0 - smoothstep(halfH * 0.7, halfH * 1.45, abs(wy - 0.06));
  float ambientGlow = clamp(glowX * glowY * clamp(heroCopyMask, 0.0, 1.0), 0.0, 1.0);

  float skySquares = clamp(windowOpen * (1.0 - sashBar), 0.0, 1.0);
  float sashMask   = clamp(windowOpen * sashBar, 0.0, 1.0);
  return vec3(skySquares, sashMask, ambientGlow);
}

void main() {
  float aspect = uRes.x / max(uRes.y, 1.0);
  vec3 arc = getSkyArc(uHour, uDark);
  float elevNorm = arc.y;
  float afternoon = arc.z;

  vec3 light = sampleModernSunlight(vUv, aspect, arc);
  float skySquares  = light.x;
  float sashMask    = light.y;
  float ambientGlow = light.z;

  float skyGrad = smoothstep(0.0, 1.0, vUv.y);
  float grain = (hash21(gl_FragCoord.xy * 0.9) - 0.5);

  // -------------------------------------------------------------------------
  // LIGHT MODE: Pure white (#FFFFFF) with a crisp neutral-gray sunlight cast (~25/100)
  // -------------------------------------------------------------------------
  vec3 pureWhite = vec3(1.000, 1.000, 1.000);

  vec3 morningPane   = mix(vec3(0.912, 0.912, 0.912), vec3(0.862, 0.862, 0.862), skyGrad);
  vec3 noonPane      = mix(vec3(0.905, 0.905, 0.905), vec3(0.852, 0.852, 0.852), skyGrad);
  vec3 afternoonPane = mix(vec3(0.915, 0.914, 0.912), vec3(0.866, 0.865, 0.862), skyGrad);
  vec3 skyPaneCol    = mix(mix(morningPane, afternoonPane, afternoon), noonPane, elevNorm * 0.72);

  vec3 lightCol = mix(pureWhite, vec3(0.955, 0.955, 0.955), ambientGlow * 0.45);
  lightCol = mix(lightCol, skyPaneCol, skySquares * mix(0.90, 1.0, elevNorm));
  lightCol = mix(lightCol, pureWhite, sashMask);
  lightCol += grain * 0.003;

  // -------------------------------------------------------------------------
  // DARK MODE: Tokyo Night (#1a1b26) with a neutral-slate moonlight cast (~25/100)
  // -------------------------------------------------------------------------
  vec3 darkBase   = vec3(0.102, 0.106, 0.149); // #1a1b26
  vec3 darkGlow   = vec3(0.140, 0.146, 0.200);
  vec3 darkSquare = mix(vec3(0.185, 0.193, 0.258), vec3(0.225, 0.235, 0.308), skyGrad);

  vec3 darkCol = mix(darkBase, darkGlow, ambientGlow * 0.50);
  darkCol = mix(darkCol, darkSquare, skySquares * 0.90);
  darkCol = mix(darkCol, darkBase, sashMask);
  darkCol += grain * 0.0045;

  vec3 finalCol = mix(lightCol, darkCol, smoothstep(0.0, 1.0, uDark));
  gl_FragColor = vec4(clamp(finalCol, 0.0, 1.0), 1.0);
}
`;

  function compileShader(gl, type, source) {
    const shader = gl.createShader(type);
    if (!shader) return null;
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
      console.warn('Sunlight shader error:', gl.getShaderInfoLog(shader));
      gl.deleteShader(shader);
      return null;
    }
    return shader;
  }

  function getLocalHour() {
    const d = new Date();
    return d.getHours() + d.getMinutes() / 60 + d.getSeconds() / 3600;
  }

  function getInitialHour() {
    const param = new URLSearchParams(window.location.search).get('hour');
    if (param !== null) {
      const parsed = Number.parseFloat(param);
      if (Number.isFinite(parsed)) return ((parsed % 24) + 24) % 24;
    }
    return getLocalHour();
  }

  function hourToDark(hour) {
    const h = ((hour % 24) + 24) % 24;
    if (h >= 5.25 && h <= 6.75) {
      const t = (h - 5.25) / 1.5;
      return 1 - t * t * (3 - 2 * t);
    }
    if (h > 6.75 && h < 18.0) return 0;
    if (h >= 18.0 && h <= 19.5) {
      const t = (h - 18.0) / 1.5;
      return t * t * (3 - 2 * t);
    }
    return 1;
  }

  function formatHour(hour) {
    const h = ((hour % 24) + 24) % 24;
    const hh = String(Math.floor(h)).padStart(2, '0');
    const mm = String(Math.floor((h % 1) * 60)).padStart(2, '0');
    return `${hh}:${mm}`;
  }

  function getTargetDark(isTimelapse, hour) {
    if (isTimelapse) {
      return hourToDark(hour);
    }
    return document.documentElement.dataset.theme === 'dark' ? 1.0 : 0.0;
  }

  const hasUrlHour = new URLSearchParams(window.location.search).has('hour');
  const dayState = {
    playing: false,
    paused: hasUrlHour,
    hour: getInitialHour(),
  };

  let requestRender = () => {};

  function emitDayState() {
    window.dispatchEvent(new CustomEvent('parrikh:sun-state', { detail: { ...dayState } }));
    requestRender();
  }

  function togglePlayDay() {
    if (!dayState.playing && !dayState.paused) {
      dayState.hour = 6.0;
      dayState.playing = true;
      dayState.paused = false;
    } else if (dayState.playing) {
      dayState.playing = false;
      dayState.paused = true;
    } else {
      dayState.playing = true;
      dayState.paused = false;
    }
    emitDayState();
  }

  function mountPlayButton() {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'sunlight-play-btn';
    btn.setAttribute('aria-label', 'Play 24-hour sunlight timelapse');
    btn.title = 'Play 24h sunlight in 30s (P)';
    btn.setAttribute('aria-pressed', 'false');
    btn.textContent = hasUrlHour ? `▶ ${formatHour(dayState.hour)}` : '▶';
    btn.addEventListener('click', togglePlayDay);

    window.addEventListener('parrikh:sun-state', (ev) => {
      const { playing, paused, hour } = ev.detail;
      btn.setAttribute('aria-pressed', String(playing));
      const clock = formatHour(hour);
      btn.textContent = playing ? `⏸ ${clock}` : paused ? `▶ ${clock}` : '▶';
    });

    window.addEventListener('keydown', (e) => {
      const tag = e.target && e.target.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || e.metaKey || e.ctrlKey || e.altKey) return;
      if (e.key === 'p' || e.key === 'P') {
        e.preventDefault();
        togglePlayDay();
      }
    });

    document.body.append(btn);
  }

  function mountSunlight() {
    const canvas = document.createElement('canvas');
    canvas.id = 'sunlight-canvas';
    canvas.setAttribute('aria-hidden', 'true');

    const gl = canvas.getContext('webgl', {
      alpha: false,
      antialias: false,
      powerPreference: 'low-power',
    });
    if (!gl) return;

    const vs = compileShader(gl, gl.VERTEX_SHADER, VERT_SRC);
    const fs = compileShader(gl, gl.FRAGMENT_SHADER, FRAG_SRC);
    if (!vs || !fs) return;

    const program = gl.createProgram();
    if (!program) return;

    gl.attachShader(program, vs);
    gl.attachShader(program, fs);
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return;

    gl.useProgram(program);
    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(
      gl.ARRAY_BUFFER,
      new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]),
      gl.STATIC_DRAW
    );
    const aPos = gl.getAttribLocation(program, 'aPos');
    gl.enableVertexAttribArray(aPos);
    gl.vertexAttribPointer(aPos, 2, gl.FLOAT, false, 0, 0);

    const uRes = gl.getUniformLocation(program, 'uRes');
    const uHour = gl.getUniformLocation(program, 'uHour');
    const uDark = gl.getUniformLocation(program, 'uDark');
    const uScroll = gl.getUniformLocation(program, 'uScroll');

    document.body.prepend(canvas);

    let currentDark = getTargetDark(false, dayState.hour);
    let scrollNorm = 0;
    let rafId = null;
    let lastFrame = performance.now();

    let syncingTheme = false;

    const drawFrame = () => {
      if (dayState.playing || dayState.paused) {
        const desiredTheme = currentDark > 0.5 ? 'dark' : 'light';
        if (document.documentElement.dataset.theme !== desiredTheme) {
          syncingTheme = true;
          document.documentElement.dataset.theme = desiredTheme;
          syncingTheme = false;
        }
      }

      gl.uniform2f(uRes, canvas.width, canvas.height);
      gl.uniform1f(uHour, dayState.hour);
      gl.uniform1f(uDark, currentDark);
      gl.uniform1f(uScroll, scrollNorm);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      if (!canvas.classList.contains('is-ready')) {
        canvas.classList.add('is-ready');
      }
    };

    const step = (now) => {
      rafId = null;
      const dt = Math.min(0.1, (now - lastFrame) * 0.001);
      lastFrame = now;

      if (dayState.playing) {
        // 24 hours in 30 seconds = 0.8 hours per second
        dayState.hour = (dayState.hour + dt * 0.8) % 24;
        window.dispatchEvent(new CustomEvent('parrikh:sun-state', { detail: { ...dayState } }));
      } else if (!dayState.paused) {
        dayState.hour = getLocalHour();
      }

      const targetDark = getTargetDark(dayState.playing || dayState.paused, dayState.hour);
      const diff = targetDark - currentDark;
      if (Math.abs(diff) < 0.002) {
        currentDark = targetDark;
      } else {
        currentDark += diff * 0.14;
      }

      drawFrame();

      if (dayState.playing || Math.abs(targetDark - currentDark) >= 0.002) {
        rafId = requestAnimationFrame(step);
      }
    };

    requestRender = () => {
      if (rafId === null) {
        lastFrame = performance.now();
        rafId = requestAnimationFrame(step);
      }
    };

    const resize = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
      canvas.width = Math.floor(window.innerWidth * dpr);
      canvas.height = Math.floor(window.innerHeight * dpr);
      gl.viewport(0, 0, canvas.width, canvas.height);
      requestRender();
    };

    const updateScroll = () => {
      const maxScroll = Math.max(
        1,
        document.documentElement.scrollHeight - window.innerHeight
      );
      scrollNorm = Math.min(1, Math.max(0, window.scrollY / maxScroll));
      requestRender();
    };

    window.addEventListener('resize', resize, { passive: true });
    window.addEventListener('scroll', updateScroll, { passive: true });

    // Sync with manual theme toggle changes
    const observer = new MutationObserver(() => {
      if (syncingTheme) return;
      if (dayState.playing || dayState.paused) {
        const isDark = document.documentElement.dataset.theme === 'dark';
        dayState.hour = isDark ? 21.5 : 9.25;
        dayState.playing = false;
        dayState.paused = false;
        emitDayState();
        return;
      }
      requestRender();
    });
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ['data-theme'],
    });

    // Update sunlight position every 1 minute throughout the day
    window.setInterval(() => {
      if (!dayState.playing && !dayState.paused) {
        requestRender();
      }
    }, 60_000);

    resize();
    updateScroll();
  }

  const scheduleIdle = (cb) => {
    if (typeof window.requestIdleCallback === 'function') {
      window.requestIdleCallback(cb, { timeout: 200 });
    } else {
      window.setTimeout(cb, 0);
    }
  };

  mountPlayButton();
  scheduleIdle(mountSunlight);
})();
