(function (global) {
  'use strict';

  /* =====================================================================
     SINGLE SOURCE OF TRUTH: 10-Stage Vasu Production Harness
     ===================================================================== */
  var DEPENDENCY_MAP = {
    nodes: [
      {
        id: 'research',
        num: '01',
        title: 'Source & Research',
        sub: 'Facts, proof & data, citations',
        slot: 'tier:research',
        modes: ['Web Research', 'Article / Blog', 'PDF / Book', 'Data', 'Off'],
        defaultMode: 'Web Research',
        visual: function () {
          return '<svg viewBox="0 0 120 76" role="img" aria-label="Source and Research">' +
            '<rect width="120" height="76" fill="#fafafa"/>' +
            '<rect x="10" y="9" width="58" height="58" rx="4" fill="#fff" stroke="#d5d5d5"/>' +
            '<rect x="17" y="17" width="28" height="4" rx="2" fill="#111"/>' +
            '<rect x="17" y="26" width="44" height="3" rx="1.5" fill="#d5d5d5"/>' +
            '<rect x="16" y="34" width="46" height="10" rx="2" fill="#eaf2ff" stroke="#b5d2ff"/>' +
            '<rect x="20" y="38" width="34" height="2.5" rx="1.2" fill="#0064ff"/>' +
            '<rect x="17" y="50" width="38" height="3" rx="1.5" fill="#d5d5d5"/>' +
            '<rect x="75" y="12" width="35" height="24" rx="4" fill="#fff" stroke="#d5d5d5"/>' +
            '<text x="92" y="28" font-family="Inter,sans-serif" font-size="11" font-weight="700" fill="#111" text-anchor="middle">84%</text>' +
            '<rect x="75" y="42" width="35" height="24" rx="4" fill="#fff" stroke="#111"/>' +
            '<circle cx="84" cy="54" r="3" fill="#0064ff"/>' +
            '<rect x="90" y="52.5" width="15" height="3" rx="1.5" fill="#111"/>' +
          '</svg>';
        }
      },
      {
        id: 'script',
        num: '02',
        title: 'Script',
        sub: 'Spoken script & captions',
        slot: 'tier:script',
        visual: function () {
          return '<svg viewBox="0 0 120 76" role="img" aria-label="Script">' +
            '<rect width="120" height="76" fill="#fafafa"/>' +
            '<rect x="18" y="8" width="84" height="60" rx="4" fill="#fff" stroke="#d5d5d5"/>' +
            '<rect x="26" y="16" width="24" height="5" rx="2.5" fill="#111"/>' +
            '<rect x="26" y="26" width="68" height="3" rx="1.5" fill="#444"/>' +
            '<rect x="26" y="33" width="58" height="3" rx="1.5" fill="#888"/>' +
            '<rect x="26" y="41" width="38" height="9" rx="4.5" fill="#eaf2ff" stroke="#0064ff"/>' +
            '<text x="45" y="47.5" font-family="Inter,sans-serif" font-size="5.5" font-weight="600" fill="#0064ff" text-anchor="middle">PAUSE</text>' +
            '<rect x="26" y="55" width="62" height="3" rx="1.5" fill="#444"/>' +
          '</svg>';
        }
      },
      {
        id: 'voice',
        num: '03',
        title: 'A-Roll: Voice',
        sub: '',
        subNoModes: 'Video recording, mic, voice clone or AI',
        slot: 'tier:voice',
        modes: ['Video Recording', 'Human Mic', 'Voice Clone', 'AI TTS'],
        defaultMode: 'Human Mic',
        visual: function () {
          var bars = [10, 22, 32, 16, 36, 26, 6, 4, 24, 38, 28, 18, 34, 12, 5, 26, 30, 16];
          var rects = bars.map(function (h, i) {
            var x = 40 + i * 4.2;
            return '<rect x="' + x.toFixed(1) + '" y="' + (38 - h / 2).toFixed(1) + '" width="2.6" height="' + h + '" rx="1.3" fill="' + (h <= 6 ? '#99c2ff' : '#111') + '"/>';
          }).join('');
          return '<svg viewBox="0 0 120 76" role="img" aria-label="Voice waveform">' +
            '<rect width="120" height="76" fill="#fafafa"/>' +
            '<rect x="12" y="20" width="13" height="24" rx="6.5" fill="#fff" stroke="#111" stroke-width="1.5"/>' +
            '<path d="M9 36 C9 47 28 47 28 36" fill="none" stroke="#111" stroke-width="1.5"/>' +
            '<line x1="18.5" y1="45" x2="18.5" y2="55" stroke="#111" stroke-width="1.5"/>' +
            '<line x1="12" y1="55" x2="25" y2="55" stroke="#111" stroke-width="1.5" stroke-linecap="round"/>' +
            rects +
          '</svg>';
        }
      },
      {
        id: 'flow',
        num: '04',
        title: 'Edit Flow',
        sub: 'Times host shots, cuts & graphics to audio',
        slot: 'tier:flow',
        visual: function () {
          return '<svg viewBox="0 0 120 76" role="img" aria-label="Edit flow ruler">' +
            '<rect width="120" height="76" fill="#fafafa"/>' +
            '<line x1="10" y1="20" x2="110" y2="20" stroke="#111" stroke-width="1.3"/>' +
            '<line x1="18" y1="16" x2="18" y2="24" stroke="#111" stroke-width="1.3"/>' +
            '<line x1="48" y1="16" x2="48" y2="24" stroke="#0064ff" stroke-width="1.8"/>' +
            '<line x1="82" y1="16" x2="82" y2="24" stroke="#111" stroke-width="1.3"/>' +
            '<rect x="14" y="30" width="30" height="10" rx="2.5" fill="#111"/>' +
            '<rect x="48" y="44" width="46" height="10" rx="2.5" fill="#eaf2ff" stroke="#0064ff"/>' +
            '<rect x="74" y="58" width="36" height="10" rx="2.5" fill="#fff" stroke="#999"/>' +
          '</svg>';
        }
      },
      {
        id: 'music',
        num: '05',
        title: 'Music & Mix',
        sub: 'Score, ducking & levels',
        slot: 'col:music',
        verticalCard: true,
        visual: function () {
          return '<svg viewBox="0 0 180 46" role="img" aria-label="Audio mix tracks">' +
            '<rect width="180" height="46" fill="#fafafa"/>' +
            '<rect x="12" y="7" width="156" height="8" rx="2" fill="#111"/>' +
            '<path d="M12 29 V22 H52 L62 27 H116 L126 19 H168 V29 Z" fill="#eaf2ff" stroke="#0064ff" stroke-width="1"/>' +
            '<rect x="54" y="33" width="16" height="7" rx="2" fill="#cfcfcf"/>' +
            '<rect x="118" y="33" width="20" height="7" rx="2" fill="#0064ff"/>' +
          '</svg>';
        }
      },
      {
        id: 'host',
        num: '06',
        title: 'A-Roll: Host',
        sub: '',
        subNoModes: 'Shoot, clips or avatar',
        slot: 'col:host',
        verticalCard: true,
        modes: ['Full Shoot', 'Studio Clips', 'AI Avatar', 'Off'],
        defaultMode: 'Studio Clips',
        visual: function () {
          return '<svg viewBox="0 0 180 46" role="img" aria-label="Host camera framing">' +
            '<rect width="180" height="46" fill="#fafafa"/>' +
            '<rect x="38" y="4" width="104" height="38" rx="3.5" fill="#fff" stroke="#d5d5d5"/>' +
            '<path d="M47 13 V9 H51 M133 13 V9 H129 M47 33 V37 H51 M133 33 V37 H129" fill="none" stroke="#111" stroke-width="1.2"/>' +
            '<circle cx="90" cy="20" r="7" fill="#ececec" stroke="#111" stroke-width="1.2"/>' +
            '<path d="M74 39 C74 30 106 30 106 39" fill="#ececec" stroke="#111" stroke-width="1.2"/>' +
            '<circle cx="125" cy="12" r="2.2" fill="#0064ff"/>' +
          '</svg>';
        }
      },
      {
        id: 'cutaways',
        num: '07',
        title: 'Cutaways',
        sub: 'B-Roll & graphics',
        slot: 'col:cutaways',
        verticalCard: true,
        visual: null
      },
      {
        id: 'sfx',
        num: '08',
        title: 'SFX',
        sub: 'Sound effects',
        slot: 'col:cutaways',
        compactSub: true,
        visual: function () {
          return '<svg viewBox="0 0 88 46" role="img" aria-label="SFX transient">' +
            '<rect width="88" height="46" fill="#fafafa"/>' +
            '<path d="M6 23 H24 L31 10 L37 36 L44 6 L51 38 L58 16 L64 29 L70 23 H82" fill="none" stroke="#111" stroke-width="1.8" stroke-linejoin="round"/>' +
            '<circle cx="44" cy="6" r="2.8" fill="#0064ff"/>' +
          '</svg>';
        }
      },
      {
        id: 'overlays',
        num: '09',
        title: 'Overlays',
        sub: 'Captions & citations',
        slot: 'col:overlays',
        verticalCard: true,
        visual: function () {
          return '<svg viewBox="0 0 180 46" role="img" aria-label="Overlays frame">' +
            '<rect width="180" height="46" fill="#fafafa"/>' +
            '<rect x="16" y="4" width="148" height="38" rx="3.5" fill="#fff" stroke="#d5d5d5"/>' +
            '<rect x="114" y="8" width="44" height="8" rx="2" fill="#f2f2f2" stroke="#d8d8d8"/>' +
            '<rect x="24" y="19" width="52" height="9" rx="2" fill="#111"/>' +
            '<rect x="36" y="31" width="108" height="7" rx="2" fill="#eaf2ff" stroke="#0064ff"/>' +
          '</svg>';
        }
      },
      {
        id: 'final',
        num: '10',
        title: 'Final Video & QA',
        sub: 'Final master + broadcast quality checks',
        slot: 'tier:final',
        modes: ['16:9 + 9:16', 'Shorts & Trailer', 'Quick Share', 'Pro NLE (XML/WAV)'],
        defaultMode: '16:9 + 9:16',
        visual: function () {
          return '<svg viewBox="0 0 120 76" role="img" aria-label="Final video master">' +
            '<rect width="120" height="76" fill="#fafafa"/>' +
            '<rect x="10" y="9" width="100" height="44" rx="4" fill="#111"/>' +
            '<polygon points="54,23 54,39 68,31" fill="#fff"/>' +
            '<rect x="18" y="46" width="84" height="2.5" rx="1.2" fill="#333"/>' +
            '<rect x="18" y="46" width="56" height="2.5" rx="1.2" fill="#0064ff"/>' +
            '<rect x="10" y="58" width="22" height="10" rx="5" fill="#eaf2ff" stroke="#0064ff"/>' +
            '<rect x="36" y="58" width="22" height="10" rx="5" fill="#fff" stroke="#cfcfcf"/>' +
            '<rect x="62" y="58" width="22" height="10" rx="5" fill="#fff" stroke="#cfcfcf"/>' +
            '<rect x="88" y="58" width="22" height="10" rx="5" fill="#111"/>' +
          '</svg>';
        }
      }
    ],

    edges: [
      /* Primary tree skeleton (always visible at rest on interactive diagram) */
      { id: 'e-res-scr', from: 'research', to: 'script',   label: 'facts',          route: 'spine',      skeleton: true },
      { id: 'e-scr-voi', from: 'script',   to: 'voice',    label: 'script',         route: 'spine',      skeleton: true },
      { id: 'e-voi-flw', from: 'voice',    to: 'flow',     label: 'audio timing',   route: 'spine',      skeleton: true },
      { id: 'e-flw-hst', from: 'flow',     to: 'host',     label: 'host cues',      route: 'fan-down',   skeleton: true },
      { id: 'e-flw-cut', from: 'flow',     to: 'cutaways', label: 'cut cues',       route: 'fan-down',   skeleton: true },
      { id: 'e-flw-ovl', from: 'flow',     to: 'overlays', label: 'overlay cues',   route: 'fan-down',   skeleton: true },
      { id: 'e-cut-sfx', from: 'cutaways', to: 'sfx',      label: 'visual cues',    route: 'spine',      skeleton: true },
      { id: 'e-mus-fin', from: 'music',    to: 'final',    label: 'master mix',     route: 'down-final', skeleton: true },
      { id: 'e-hst-fin', from: 'host',     to: 'final',    label: 'host video',     route: 'down-final', skeleton: true },
      { id: 'e-cut-fin', from: 'cutaways', to: 'final',    label: 'cutaways',       route: 'cut-final',  skeleton: true },
      { id: 'e-ovl-fin', from: 'overlays', to: 'final',    label: 'overlays',       route: 'down-final', skeleton: true },

      /* Secondary cross-cutting rails (revealed on hover/click, Show all rails, or active preset path) */
      { id: 'e-flw-mus', from: 'flow',     to: 'music',    label: 'edit cuts',      route: 'fan-down',   feed: true },
      { id: 'e-voi-mus', from: 'voice',    to: 'music',    label: 'voice track',    route: 'left-1',     feed: true },
      { id: 'e-voi-hst', from: 'voice',    to: 'host',     label: 'voice sync',     route: 'left-inner', feed: true },
      { id: 'e-voi-ovl', from: 'voice',    to: 'overlays', label: 'transcript',     route: 'right-inner',feed: true },
      { id: 'e-res-cut', from: 'research', to: 'cutaways', label: 'source visuals', route: 'right-1',    feed: true },
      { id: 'e-res-ovl', from: 'research', to: 'overlays', label: 'sources',        route: 'right-2',    feed: true },
      { id: 'e-scr-ovl', from: 'script',   to: 'overlays', label: 'captions',       route: 'right-3',    feed: true },
      { id: 'e-sfx-mus', from: 'sfx',      to: 'music',    label: 'sfx track',      route: 'bridge-bot', feed: true },
      { id: 'e-cut-mus', from: 'cutaways', to: 'music',    label: 'pacing cues',    route: 'bridge-top', feed: true }
    ]
  };

  var SVG_NS = 'http://www.w3.org/2000/svg';
  var instanceCounter = 0;

  function svgCreate(tag, attrs) {
    var el = document.createElementNS(SVG_NS, tag);
    Object.keys(attrs || {}).forEach(function (k) { el.setAttribute(k, attrs[k]); });
    return el;
  }

  function orthoPath(pts, radius) {
    if (pts.length < 2) return '';
    var d = 'M ' + pts[0][0].toFixed(1) + ' ' + pts[0][1].toFixed(1);
    for (var i = 1; i < pts.length - 1; i++) {
      var p0 = pts[i - 1], p1 = pts[i], p2 = pts[i + 1];
      var dx1 = p1[0] - p0[0], dy1 = p1[1] - p0[1];
      var dx2 = p2[0] - p1[0], dy2 = p2[1] - p1[1];
      var l1 = Math.hypot(dx1, dy1), l2 = Math.hypot(dx2, dy2);
      if (!l1 || !l2) continue;
      var r = Math.min(radius, l1 / 2, l2 / 2);
      d += ' L ' + (p1[0] - (dx1 / l1) * r).toFixed(1) + ' ' + (p1[1] - (dy1 / l1) * r).toFixed(1);
      d += ' Q ' + p1[0].toFixed(1) + ' ' + p1[1].toFixed(1) + ' ' + (p1[0] + (dx2 / l2) * r).toFixed(1) + ' ' + (p1[1] + (dy2 / l2) * r).toFixed(1);
    }
    var last = pts[pts.length - 1];
    d += ' L ' + last[0].toFixed(1) + ' ' + last[1].toFixed(1);
    return d;
  }

  function mountStageMarkup(container) {
    container.innerHTML =
      '<svg class="flow-rails-svg" aria-hidden="true"></svg>' +
      '<div class="flow-layout">' +
        '<div class="flow-tier flow-tier-center" data-tier="research"></div>' +
        '<div class="flow-tier flow-tier-center" data-tier="script"></div>' +
        '<div class="flow-tier flow-tier-center" data-tier="voice"></div>' +
        '<div class="flow-tier flow-tier-center" data-tier="flow"></div>' +
        '<div class="flow-parallel-band">' +
          '<div class="flow-parallel-col" data-col="music"></div>' +
          '<div class="flow-parallel-col" data-col="host"></div>' +
          '<div class="flow-parallel-col flow-parallel-stack" data-col="cutaways"></div>' +
          '<div class="flow-parallel-col" data-col="overlays"></div>' +
        '</div>' +
        '<div class="flow-tier flow-tier-wide" data-tier="final"></div>' +
      '</div>' +
      '<div class="flow-mobile-skipped"></div>';
  }

  /**
   * Mounts a Vasu Production Flow diagram inside `stageEl`.
   *
   * opts:
   * - mode: 'interactive' (default) | 'preset'
   * - statusEl, allRailsBtn, resetBtn (interactive mode)
   * - activeNodes: string[] (preset mode)
   * - entryNodes: string[] (preset mode, highlighted blue)
   * - activeEdges: string[] (preset mode)
   * - modes: { research?, voice?, host?, final? }
   */
  function mountVasuFlow(stageEl, opts) {
    if (!stageEl) return null;
    opts = opts || {};
    var isPreset = opts.mode === 'preset';
    var showModes = opts.showModes !== false;
    var showSub = opts.showSub !== false;
    var showVisuals = opts.showVisuals !== false;
    var uid = 'vf-' + (++instanceCounter);

    stageEl.classList.add('flow-stage', isPreset ? 'is-preset' : 'is-interactive');
    if (!showSub && !showVisuals) {
      stageEl.classList.add('is-titles-only');
    }
    mountStageMarkup(stageEl);

    var svgEl = stageEl.querySelector('.flow-rails-svg');
    var layoutEl = stageEl.querySelector('.flow-layout');
    var skippedEl = stageEl.querySelector('.flow-mobile-skipped');

    var statusEl = opts.statusEl || null;
    var allRailsBtn = opts.allRailsBtn || null;
    var resetBtn = opts.resetBtn || null;
    var defaultStatusHTML = statusEl ? statusEl.innerHTML : '';

    var nodeById = {};
    var activeModes = {};
    DEPENDENCY_MAP.nodes.forEach(function (n) {
      nodeById[n.id] = n;
      if (n.modes) {
        if (opts.modes && opts.modes[n.id]) {
          activeModes[n.id] = opts.modes[n.id];
        } else if (isPreset) {
          activeModes[n.id] = n.defaultMode || n.modes[0];
        } else {
          activeModes[n.id] = null;
        }
      }
    });

    var presetNodeSet = {};
    var presetEntrySet = {};
    var presetEdgeSet = {};
    if (isPreset) {
      (opts.activeNodes || []).forEach(function (id) { presetNodeSet[id] = true; });
      (opts.entryNodes || []).forEach(function (id) { presetEntrySet[id] = true; });
      (opts.activeEdges || []).forEach(function (id) { presetEdgeSet[id] = true; });
    }

    var pinnedNodeId = null;
    var hoveredNodeId = null;
    var showAllRails = false;

    function isNodeDisabled(id) {
      if (isPreset) return !presetNodeSet[id];
      if (id === 'host' && activeModes.host === 'Off') return true;
      if (id === 'research' && activeModes.research === 'Off') return true;
      return false;
    }

    function isEdgeDisabled(edge) {
      if (isPreset) return !presetEdgeSet[edge.id];
      return isNodeDisabled(edge.from) || isNodeDisabled(edge.to);
    }

    function buildCard(node) {
      var card = document.createElement('div');
      var cls = 'flow-card';
      if (node.verticalCard) cls += ' is-vertical-card';
      if (node.compactSub) cls += ' is-compact-sub';
      card.className = cls;
      card.dataset.node = node.id;
      if (!isPreset) {
        card.setAttribute('tabindex', '0');
        card.setAttribute('role', 'button');
      }

      if (showVisuals && node.visual) {
        var visual = document.createElement('div');
        visual.className = 'flow-visual';
        visual.innerHTML = node.visual();
        card.appendChild(visual);
      }

      var body = document.createElement('div');
      body.className = 'flow-body';

      var head = document.createElement('div');
      head.className = 'flow-head';
      head.innerHTML = '<span class="flow-num">' + node.num + '</span><div class="flow-title">' + node.title + '</div>';
      body.appendChild(head);

      var subText = (!showModes && node.subNoModes) ? node.subNoModes : node.sub;
      if (showSub && subText) {
        var sub = document.createElement('div');
        sub.className = 'flow-sub';
        sub.textContent = subText;
        body.appendChild(sub);
      }

      if (showModes && node.modes) {
        var modesWrap = document.createElement('div');
        modesWrap.className = 'flow-modes';
        node.modes.forEach(function (label) {
          var btn = document.createElement('button');
          btn.type = 'button';
          btn.className = 'flow-mode-btn' + (activeModes[node.id] === label ? ' is-active' : '');
          btn.textContent = label;
          if (isPreset) {
            btn.setAttribute('tabindex', '-1');
            btn.setAttribute('aria-hidden', 'true');
          } else {
            btn.addEventListener('click', function (ev) {
              ev.stopPropagation();
              activeModes[node.id] = (activeModes[node.id] === label) ? null : label;
              modesWrap.querySelectorAll('.flow-mode-btn').forEach(function (b) {
                b.classList.toggle('is-active', activeModes[node.id] === b.textContent);
              });
              applyInteractiveState();
            });
          }
          modesWrap.appendChild(btn);
        });
        body.appendChild(modesWrap);
      }

      card.appendChild(body);

      if (!isPreset) {
        card.addEventListener('mouseenter', function () {
          hoveredNodeId = node.id;
          applyInteractiveState();
        });
        card.addEventListener('mouseleave', function () {
          hoveredNodeId = null;
          applyInteractiveState();
        });
        card.addEventListener('click', function () {
          pinnedNodeId = (pinnedNodeId === node.id) ? null : node.id;
          setResetVisible(Boolean(pinnedNodeId));
          applyInteractiveState();
        });
        card.addEventListener('keydown', function (ev) {
          if (ev.key === 'Enter' || ev.key === ' ') {
            ev.preventDefault();
            pinnedNodeId = (pinnedNodeId === node.id) ? null : node.id;
            setResetVisible(Boolean(pinnedNodeId));
            applyInteractiveState();
          }
        });
      }

      return card;
    }

    function renderCards() {
      DEPENDENCY_MAP.nodes.forEach(function (node) {
        var parts = node.slot.split(':');
        var sel = parts[0] === 'tier' ? '[data-tier="' + parts[1] + '"]' : '[data-col="' + parts[1] + '"]';
        var host = layoutEl.querySelector(sel);
        if (host) host.appendChild(buildCard(node));
      });

      if (isPreset && skippedEl) {
        var skippedNames = DEPENDENCY_MAP.nodes
          .filter(function (n) { return !presetNodeSet[n.id]; })
          .map(function (n) { return n.num + ' ' + n.title; });
        if (skippedNames.length) {
          skippedEl.textContent = 'Skipped in this path: ' + skippedNames.join(' · ');
          skippedEl.classList.add('has-skipped');
        }
      }
    }

    function renderRails() {
      if (window.innerWidth < 768) {
        svgEl.innerHTML = '';
        return;
      }

      var stageRect = stageEl.getBoundingClientRect();
      var w = stageRect.width;
      var h = stageRect.height;
      if (!w || !h) return;
      svgEl.setAttribute('viewBox', '0 0 ' + w + ' ' + h);
      svgEl.innerHTML = '';

      var arrMuted = uid + '-arr-muted';
      var arrOut = uid + '-arr-out';
      var arrIn = uid + '-arr-in';

      var defs = svgCreate('defs');
      [
        { id: arrMuted, color: '#bdbdbd' },
        { id: arrOut,   color: '#0064ff' },
        { id: arrIn,    color: '#111111' }
      ].forEach(function (m) {
        var mk = svgCreate('marker', {
          id: m.id, viewBox: '0 0 10 10', refX: '8', refY: '5',
          markerWidth: '5', markerHeight: '5', orient: 'auto-start-reverse'
        });
        mk.appendChild(svgCreate('path', { d: 'M 0 1.5 L 9 5 L 0 8.5 z', fill: m.color }));
        defs.appendChild(mk);
      });
      svgEl.appendChild(defs);

      var boxes = {};
      stageEl.querySelectorAll('.flow-card').forEach(function (el) {
        var r = el.getBoundingClientRect();
        boxes[el.dataset.node] = {
          left: r.left - stageRect.left,
          right: r.right - stageRect.left,
          top: r.top - stageRect.top,
          bottom: r.bottom - stageRect.top,
          cx: (r.left + r.right) / 2 - stageRect.left,
          cy: (r.top + r.bottom) / 2 - stageRect.top
        };
      });

      var pathsG = svgCreate('g');
      var pillsG = svgCreate('g');
      var bandTop = boxes.music ? boxes.music.top : 0;
      var bandBot = boxes.music ? boxes.music.bottom : 0;

      DEPENDENCY_MAP.edges.forEach(function (edge) {
        var a = boxes[edge.from];
        var b = boxes[edge.to];
        if (!a || !b) return;

        var pts = [];
        var lx = 0, ly = 0;

        if (edge.route === 'spine') {
          pts = [[a.cx, a.bottom], [a.cx, b.top - 3]];
          lx = a.cx;
          ly = (a.bottom + b.top) / 2;
        } else if (edge.route === 'fan-down') {
          var midY = a.bottom + 14;
          pts = [[a.cx, a.bottom], [a.cx, midY], [b.cx, midY], [b.cx, b.top - 3]];
          lx = b.cx;
          ly = midY;
        } else if (edge.route === 'left-1') {
          var rxL = Math.max(12, boxes.music.left - 24);
          pts = [[a.left, a.cy - 6], [rxL, a.cy - 6], [rxL, b.cy], [b.left - 3, b.cy]];
          lx = (rxL + a.left) / 2;
          ly = a.cy - 6;
        } else if (edge.route === 'left-inner') {
          var rxLi = Math.max(36, a.left - 44);
          var dropY = boxes.flow.bottom + (bandTop - boxes.flow.bottom) * 0.28;
          pts = [[a.left, a.cy + 10], [rxLi, a.cy + 10], [rxLi, dropY], [b.cx - 20, dropY], [b.cx - 20, b.top - 3]];
          lx = rxLi;
          ly = boxes.flow.cy;
        } else if (edge.route === 'right-inner') {
          var rxRi = b.cx + 18;
          pts = [[a.right, a.cy], [rxRi, a.cy], [rxRi, b.top - 3]];
          lx = rxRi;
          ly = boxes.flow.cy;
        } else if (edge.route === 'right-1') {
          var rxR1 = Math.min(w - 10, boxes.overlays.right + 14);
          var tapY1 = boxes.flow.bottom + (bandTop - boxes.flow.bottom) * 0.25;
          pts = [[a.right, a.cy - 5], [rxR1, a.cy - 5], [rxR1, tapY1], [b.cx + 18, tapY1], [b.cx + 18, b.top - 3]];
          lx = rxR1;
          ly = boxes.script.cy;
        } else if (edge.route === 'right-2') {
          var rxR2 = Math.min(w - 8, boxes.overlays.right + 26);
          pts = [[a.right, a.cy + 5], [rxR2, a.cy + 5], [rxR2, b.cy - 8], [b.right + 3, b.cy - 8]];
          lx = rxR2;
          ly = boxes.voice.cy;
        } else if (edge.route === 'right-3') {
          var rxR3 = Math.min(w - 6, boxes.overlays.right + 38);
          pts = [[a.right, a.cy], [rxR3, a.cy], [rxR3, b.cy + 8], [b.right + 3, b.cy + 8]];
          lx = rxR3;
          ly = boxes.flow.cy;
        } else if (edge.route === 'bridge-bot') {
          var yBot = bandBot + 10;
          pts = [[a.left, a.cy], [a.left - 6, a.cy], [a.left - 6, yBot], [b.cx + 22, yBot], [b.cx + 22, b.bottom + 3]];
          lx = boxes.host.right + 7;
          ly = yBot;
        } else if (edge.route === 'bridge-top') {
          var yTop = bandTop - 10;
          pts = [[a.cx - 18, a.top], [a.cx - 18, yTop], [b.cx + 22, yTop], [b.cx + 22, b.top - 3]];
          lx = boxes.host.right + 7;
          ly = yTop;
        } else if (edge.route === 'down-final') {
          pts = [[a.cx, a.bottom], [a.cx, b.top - 3]];
          lx = a.cx;
          ly = b.top - 16;
        } else if (edge.route === 'cut-final') {
          var rxC = a.right + 6;
          var yFin = b.top - 16;
          pts = [[a.right, a.cy + 4], [rxC, a.cy + 4], [rxC, yFin], [a.cx + 12, yFin], [a.cx + 12, b.top - 3]];
          lx = a.cx + 12;
          ly = yFin;
        }

        var path = svgCreate('path', {
          d: orthoPath(pts, 6),
          class: 'rail-path' + (edge.feed ? ' is-feed' : '') + (edge.skeleton ? '' : ' is-hidden-rest'),
          'marker-end': 'url(#' + arrMuted + ')',
          'data-edge-id': edge.id,
          'data-from': edge.from,
          'data-to': edge.to,
          'data-skeleton': edge.skeleton ? '1' : '0'
        });
        pathsG.appendChild(path);

        var pill = svgCreate('g', {
          class: 'rail-pill is-hidden',
          'data-edge-id': edge.id,
          'data-from': edge.from,
          'data-to': edge.to
        });
        var pw = Math.max(54, edge.label.length * 7.0 + 14);
        var ph = 20;
        var cx = Math.min(w - pw / 2 - 2, Math.max(pw / 2 + 2, lx));
        pill.appendChild(svgCreate('rect', {
          x: (cx - pw / 2).toFixed(1),
          y: (ly - ph / 2).toFixed(1),
          width: pw.toFixed(1),
          height: ph,
          rx: '7'
        }));
        var txt = svgCreate('text', { x: cx.toFixed(1), y: ly.toFixed(1) });
        txt.textContent = edge.label;
        pill.appendChild(txt);
        pillsG.appendChild(pill);
      });

      svgEl.appendChild(pathsG);
      svgEl.appendChild(pillsG);
      applyInteractiveState();
    }

    function updateStatus(focusId) {
      if (!statusEl) return;
      if (!focusId) {
        statusEl.innerHTML = defaultStatusHTML;
        return;
      }
      var n = nodeById[focusId];
      var ins = DEPENDENCY_MAP.edges.filter(function (e) { return e.to === focusId && !isEdgeDisabled(e); });
      var outs = DEPENDENCY_MAP.edges.filter(function (e) { return e.from === focusId && !isEdgeDisabled(e); });

      var parts = ['<strong>' + n.title + '</strong>'];
      if (ins.length) {
        parts.push('In: ' + ins.map(function (e) {
          return nodeById[e.from].title.replace('A-Roll: ', '') + ' (' + e.label + ')';
        }).join(', '));
      }
      if (outs.length) {
        parts.push('<span class="trace-out">Out: ' + outs.map(function (e) {
          return nodeById[e.to].title.replace('A-Roll: ', '') + ' (' + e.label + ')';
        }).join(', ') + '</span>');
      }
      statusEl.innerHTML = parts.join(' &middot; ');
    }

    function applyInteractiveState() {
      var arrMuted = uid + '-arr-muted';
      var arrOut = uid + '-arr-out';
      var arrIn = uid + '-arr-in';

      if (isPreset) {
        stageEl.querySelectorAll('.flow-card').forEach(function (card) {
          var id = card.dataset.node;
          var active = Boolean(presetNodeSet[id]);
          var entry = Boolean(presetEntrySet[id]);
          card.classList.toggle('is-preset-active', active);
          card.classList.toggle('is-preset-entry', entry);
          card.classList.toggle('is-dimmed', !active);
          card.classList.toggle('is-disabled', !active);
        });

        svgEl.querySelectorAll('.rail-path').forEach(function (path) {
          var edgeId = path.dataset.edgeId;
          var isSkeleton = path.dataset.skeleton === '1';
          var active = Boolean(presetEdgeSet[edgeId]);
          path.classList.toggle('is-active-out', active);
          path.classList.toggle('is-hidden-rest', !active && !isSkeleton);
          path.classList.toggle('is-dimmed', !active && isSkeleton);
          path.setAttribute('marker-end', active ? 'url(#' + arrOut + ')' : 'url(#' + arrMuted + ')');
        });

        svgEl.querySelectorAll('.rail-pill').forEach(function (pill) {
          var active = Boolean(presetEdgeSet[pill.dataset.edgeId]);
          pill.classList.toggle('is-active-out', active);
          pill.classList.toggle('is-hidden', !active);
        });
        return;
      }

      var focusId = pinnedNodeId || hoveredNodeId;
      var connected = {};

      if (focusId) {
        connected[focusId] = true;
        DEPENDENCY_MAP.edges.forEach(function (e) {
          if (isEdgeDisabled(e)) return;
          if (e.from === focusId) connected[e.to] = true;
          if (e.to === focusId) connected[e.from] = true;
        });
      }

      updateStatus(focusId);

      stageEl.querySelectorAll('.flow-card').forEach(function (card) {
        var id = card.dataset.node;
        var disabled = isNodeDisabled(id);
        card.classList.toggle('is-disabled', disabled);
        card.classList.toggle('is-selected', focusId === id);
        card.classList.toggle('is-connected', Boolean(focusId && focusId !== id && connected[id]));
        card.classList.toggle('is-dimmed', Boolean(focusId && !connected[id]));
      });

      svgEl.querySelectorAll('.rail-path').forEach(function (path) {
        var edge = DEPENDENCY_MAP.edges.find(function (e) { return e.id === path.dataset.edgeId; });
        var disabled = Boolean(edge && isEdgeDisabled(edge));
        var isSkeleton = path.dataset.skeleton === '1';
        var isOut = Boolean(focusId && !disabled && path.dataset.from === focusId);
        var isIn = Boolean(focusId && !disabled && path.dataset.to === focusId);

        path.classList.toggle('is-disabled', disabled);
        path.classList.toggle('is-active-out', isOut);
        path.classList.toggle('is-active-in', isIn);
        path.classList.toggle('is-hidden-rest', !isSkeleton && !showAllRails && !isOut && !isIn);
        path.classList.toggle('is-dimmed', Boolean(focusId && !isOut && !isIn && (isSkeleton || showAllRails)));

        if (isOut) path.setAttribute('marker-end', 'url(#' + arrOut + ')');
        else if (isIn) path.setAttribute('marker-end', 'url(#' + arrIn + ')');
        else path.setAttribute('marker-end', 'url(#' + arrMuted + ')');
      });

      svgEl.querySelectorAll('.rail-pill').forEach(function (pill) {
        var edge = DEPENDENCY_MAP.edges.find(function (e) { return e.id === pill.dataset.edgeId; });
        var disabled = Boolean(edge && isEdgeDisabled(edge));
        var isOut = Boolean(focusId && !disabled && pill.dataset.from === focusId);
        var isIn = Boolean(focusId && !disabled && pill.dataset.to === focusId);

        pill.classList.toggle('is-active-out', isOut);
        pill.classList.toggle('is-active-in', isIn);
        pill.classList.toggle('is-hidden', disabled || (!isOut && !isIn));
      });
    }

    function setResetVisible(visible) {
      if (!resetBtn) return;
      resetBtn.classList.toggle('is-invisible', !visible);
      resetBtn.tabIndex = visible ? 0 : -1;
    }

    if (!isPreset) {
      if (allRailsBtn) {
        allRailsBtn.addEventListener('click', function () {
          showAllRails = !showAllRails;
          allRailsBtn.setAttribute('aria-pressed', showAllRails ? 'true' : 'false');
          applyInteractiveState();
        });
      }
      if (resetBtn) {
        resetBtn.addEventListener('click', function () {
          pinnedNodeId = null;
          setResetVisible(false);
          applyInteractiveState();
        });
      }
      document.addEventListener('keydown', function (ev) {
        if (ev.key === 'Escape' && pinnedNodeId) {
          pinnedNodeId = null;
          setResetVisible(false);
          applyInteractiveState();
        }
      });
    }

    renderCards();
    renderRails();

    var raf = null;
    function scheduleRails() {
      if (raf) cancelAnimationFrame(raf);
      raf = requestAnimationFrame(renderRails);
    }

    window.addEventListener('resize', scheduleRails);
    if (typeof ResizeObserver !== 'undefined') {
      var ro = new ResizeObserver(scheduleRails);
      ro.observe(layoutEl);
    }
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(scheduleRails);
    }

    return {
      refresh: scheduleRails
    };
  }

  /* =====================================================================
     BESPOKE SCENARIO FLOWCHARTS (unique truthful flow per user journey)
     ===================================================================== */
  var SCENARIO_ICONS = {
    video: function () {
      return '<svg viewBox="0 0 120 76" role="img" aria-label="Video recording">' +
        '<rect width="120" height="76" fill="#fafafa"/>' +
        '<rect x="14" y="12" width="68" height="52" rx="5" fill="#fff" stroke="#111" stroke-width="1.5"/>' +
        '<polygon points="82,30 106,19 106,57 82,46" fill="#eaf2ff" stroke="#0064ff" stroke-width="1.5" stroke-linejoin="round"/>' +
        '<circle cx="26" cy="24" r="4" fill="#0064ff"/>' +
        '<rect x="24" y="46" width="32" height="4" rx="2" fill="#d5d5d5"/>' +
      '</svg>';
    },
    transcribe: function () {
      var bars = [12, 26, 18, 30, 14, 24];
      var rects = bars.map(function (h, i) {
        return '<rect x="' + (14 + i * 6.2).toFixed(1) + '" y="' + (38 - h / 2).toFixed(1) + '" width="3.5" height="' + h + '" rx="1.7" fill="' + (i === 3 ? '#0064ff' : '#111') + '"/>';
      }).join('');
      return '<svg viewBox="0 0 120 76" role="img" aria-label="Transcribe and analyze">' +
        '<rect width="120" height="76" fill="#fafafa"/>' +
        rects +
        '<rect x="58" y="14" width="48" height="48" rx="4" fill="#fff" stroke="#d5d5d5"/>' +
        '<rect x="65" y="23" width="34" height="3.5" rx="1.7" fill="#111"/>' +
        '<rect x="65" y="33" width="26" height="3.5" rx="1.7" fill="#0064ff"/>' +
        '<rect x="65" y="43" width="32" height="3.5" rx="1.7" fill="#888"/>' +
        '<rect x="65" y="52" width="20" height="3.5" rx="1.7" fill="#d5d5d5"/>' +
      '</svg>';
    },
    readCut: function () {
      return '<svg viewBox="0 0 120 76" role="img" aria-label="Edit script in text">' +
        '<rect width="120" height="76" fill="#fafafa"/>' +
        '<rect x="16" y="8" width="88" height="60" rx="4" fill="#fff" stroke="#111" stroke-width="1.3"/>' +
        '<rect x="24" y="18" width="48" height="4" rx="2" fill="#111"/>' +
        '<rect x="24" y="29" width="28" height="4" rx="2" fill="#999"/>' +
        '<rect x="56" y="27" width="38" height="8" rx="2.5" fill="#fee2e2" stroke="#dc2626"/>' +
        '<line x1="59" y1="31" x2="91" y2="31" stroke="#dc2626" stroke-width="1.5"/>' +
        '<rect x="24" y="42" width="66" height="4" rx="2" fill="#111"/>' +
        '<rect x="24" y="52" width="42" height="6" rx="3" fill="#eaf2ff" stroke="#0064ff"/>' +
      '</svg>';
    },
    research: function () { return DEPENDENCY_MAP.nodes[0].visual(); },
    script: function () { return DEPENDENCY_MAP.nodes[1].visual(); },
    voice: function () { return DEPENDENCY_MAP.nodes[2].visual(); },
    flow: function () { return DEPENDENCY_MAP.nodes[3].visual(); },
    music: function () { return DEPENDENCY_MAP.nodes[4].visual(); },
    host: function () { return DEPENDENCY_MAP.nodes[5].visual(); },
    sfx: function () { return DEPENDENCY_MAP.nodes[7].visual(); },
    overlays: function () { return DEPENDENCY_MAP.nodes[8].visual(); },
    final: function () { return DEPENDENCY_MAP.nodes[9].visual(); },
    cuts: function () {
      return '<svg viewBox="0 0 180 46" role="img" aria-label="Frame-locked cuts">' +
        '<rect width="180" height="46" fill="#fafafa"/>' +
        '<rect x="14" y="14" width="44" height="18" rx="3" fill="#111"/>' +
        '<rect x="64" y="14" width="46" height="18" rx="3" fill="#eaf2ff" stroke="#0064ff" stroke-width="1.3"/>' +
        '<rect x="116" y="14" width="50" height="18" rx="3" fill="#111"/>' +
        '<line x1="61" y1="8" x2="61" y2="38" stroke="#0064ff" stroke-width="1.5" stroke-dasharray="2 2"/>' +
        '<line x1="113" y1="8" x2="113" y2="38" stroke="#0064ff" stroke-width="1.5" stroke-dasharray="2 2"/>' +
      '</svg>';
    },
    trailer: function () {
      return '<svg viewBox="0 0 180 46" role="img" aria-label="Trailer and Shorts clips">' +
        '<rect width="180" height="46" fill="#fafafa"/>' +
        '<rect x="16" y="9" width="52" height="28" rx="3.5" fill="#eaf2ff" stroke="#0064ff" stroke-width="1.3"/>' +
        '<polygon points="38,17 38,29 48,23" fill="#0064ff"/>' +
        '<rect x="78" y="9" width="38" height="28" rx="3.5" fill="#fff" stroke="#111" stroke-width="1.2"/>' +
        '<rect x="124" y="9" width="38" height="28" rx="3.5" fill="#fff" stroke="#111" stroke-width="1.2"/>' +
        '<rect x="85" y="19" width="24" height="3" rx="1.5" fill="#111"/>' +
        '<rect x="131" y="19" width="24" height="3" rx="1.5" fill="#0064ff"/>' +
      '</svg>';
    },
    nle: function () {
      return '<svg viewBox="0 0 120 76" role="img" aria-label="Pro NLE timeline export">' +
        '<rect width="120" height="76" fill="#fafafa"/>' +
        '<rect x="10" y="12" width="100" height="52" rx="4" fill="#fff" stroke="#111" stroke-width="1.4"/>' +
        '<rect x="18" y="21" width="34" height="9" rx="2" fill="#111"/>' +
        '<rect x="55" y="21" width="46" height="9" rx="2" fill="#eaf2ff" stroke="#0064ff"/>' +
        '<rect x="18" y="34" width="60" height="9" rx="2" fill="#d9e7ff" stroke="#0064ff"/>' +
        '<rect x="18" y="47" width="82" height="8" rx="2" fill="#ececec"/>' +
      '</svg>';
    }
  };

  function mountScenarioFlow(stageEl, spec) {
    if (!stageEl || !spec) return null;
    var uid = 'vfs-' + (++instanceCounter);
    stageEl.classList.add('flow-stage', 'is-scenario');
    stageEl.innerHTML =
      '<svg class="flow-rails-svg" aria-hidden="true"></svg>' +
      '<div class="flow-layout"></div>';

    var svgEl = stageEl.querySelector('.flow-rails-svg');
    var layoutEl = stageEl.querySelector('.flow-layout');

    function buildScenarioCard(node, isVertical) {
      var card = document.createElement('div');
      var cls = 'flow-card';
      if (isVertical) cls += ' is-vertical-card';
      if (node.compactSub) cls += ' is-compact-sub';
      if (node.entry) cls += ' is-scenario-entry';
      card.className = cls;
      card.dataset.node = node.id;

      if (node.icon && SCENARIO_ICONS[node.icon]) {
        var visual = document.createElement('div');
        visual.className = 'flow-visual';
        visual.innerHTML = SCENARIO_ICONS[node.icon]();
        card.appendChild(visual);
      }

      var body = document.createElement('div');
      body.className = 'flow-body';

      var head = document.createElement('div');
      head.className = 'flow-head';
      head.innerHTML = '<span class="flow-num">' + node.step + '</span><div class="flow-title">' + node.title + '</div>';
      body.appendChild(head);

      if (node.sub) {
        var sub = document.createElement('div');
        sub.className = 'flow-sub';
        sub.textContent = node.sub;
        body.appendChild(sub);
      }

      if (node.modes && node.modes.length) {
        var modesWrap = document.createElement('div');
        modesWrap.className = 'flow-modes';
        node.modes.forEach(function (label) {
          var tag = document.createElement('span');
          tag.className = 'flow-mode-btn';
          tag.textContent = label;
          modesWrap.appendChild(tag);
        });
        body.appendChild(modesWrap);
      }

      card.appendChild(body);
      return card;
    }

    (spec.rows || []).forEach(function (row) {
      if (row.kind === 'single') {
        var t = document.createElement('div');
        t.className = 'flow-tier flow-tier-center';
        t.appendChild(buildScenarioCard(row.node, false));
        layoutEl.appendChild(t);
      } else if (row.kind === 'dual') {
        var d = document.createElement('div');
        d.className = 'flow-tier-dual';
        row.nodes.forEach(function (n) { d.appendChild(buildScenarioCard(n, false)); });
        layoutEl.appendChild(d);
      } else if (row.kind === 'parallel') {
        var band = document.createElement('div');
        band.className = 'flow-parallel-band cols-' + row.cols.length;
        row.cols.forEach(function (colDef) {
          var col = document.createElement('div');
          if (Array.isArray(colDef)) {
            col.className = 'flow-parallel-col flow-parallel-stack';
            colDef.forEach(function (n, idx) {
              col.appendChild(buildScenarioCard(n, idx === 0));
            });
          } else {
            col.className = 'flow-parallel-col';
            col.appendChild(buildScenarioCard(colDef, true));
          }
          band.appendChild(col);
        });
        layoutEl.appendChild(band);
      } else if (row.kind === 'wide') {
        var w = document.createElement('div');
        w.className = 'flow-tier flow-tier-wide';
        w.appendChild(buildScenarioCard(row.node, false));
        layoutEl.appendChild(w);
      }
    });

    function renderScenarioRails() {
      if (window.innerWidth < 768) {
        svgEl.innerHTML = '';
        return;
      }
      var stageRect = stageEl.getBoundingClientRect();
      var w = stageRect.width;
      var h = stageRect.height;
      if (!w || !h) return;
      svgEl.setAttribute('viewBox', '0 0 ' + w + ' ' + h);
      svgEl.innerHTML = '';

      var arrId = uid + '-arr';
      var defs = svgCreate('defs');
      var mk = svgCreate('marker', {
        id: arrId, viewBox: '0 0 10 10', refX: '8', refY: '5',
        markerWidth: '5', markerHeight: '5', orient: 'auto-start-reverse'
      });
      mk.appendChild(svgCreate('path', { d: 'M 0 1.5 L 9 5 L 0 8.5 z', fill: '#0064ff' }));
      defs.appendChild(mk);
      svgEl.appendChild(defs);

      var boxes = {};
      stageEl.querySelectorAll('.flow-card').forEach(function (el) {
        var r = el.getBoundingClientRect();
        boxes[el.dataset.node] = {
          left: r.left - stageRect.left,
          right: r.right - stageRect.left,
          top: r.top - stageRect.top,
          bottom: r.bottom - stageRect.top,
          cx: (r.left + r.right) / 2 - stageRect.left,
          cy: (r.top + r.bottom) / 2 - stageRect.top
        };
      });

      var pathsG = svgCreate('g');
      var pillsG = svgCreate('g');

      (spec.edges || []).forEach(function (edge) {
        var a = boxes[edge.from];
        var b = boxes[edge.to];
        if (!a || !b) return;

        var pts = [];
        var lx = 0, ly = 0;
        var route = edge.route || 'spine';

        if (route === 'spine') {
          pts = [[a.cx, a.bottom], [a.cx, b.top - 3]];
          lx = a.cx;
          ly = (a.bottom + b.top) / 2;
        } else if (route === 'converge') {
          var midC = (a.bottom + b.top) / 2;
          var targetX = b.cx + (edge.dx || 0);
          pts = [[a.cx, a.bottom], [a.cx, midC], [targetX, midC], [targetX, b.top - 3]];
          lx = a.cx;
          ly = midC;
        } else if (route === 'fan-down') {
          var midF = (a.bottom + b.top) / 2;
          pts = [[a.cx, a.bottom], [a.cx, midF], [b.cx, midF], [b.cx, b.top - 3]];
          lx = b.cx;
          ly = midF;
        } else if (route === 'down-final') {
          pts = [[a.cx, a.bottom], [a.cx, b.top - 3]];
          lx = a.cx;
          ly = (a.bottom + b.top) / 2;
        } else if (route === 'cut-final') {
          var rxC = a.right + 7;
          var yFin = b.top - 22;
          pts = [[a.right, a.cy + 4], [rxC, a.cy + 4], [rxC, yFin], [a.cx + 12, yFin], [a.cx + 12, b.top - 3]];
          lx = a.cx + 12;
          ly = yFin;
        }

        var path = svgCreate('path', {
          d: orthoPath(pts, 6),
          class: 'rail-path is-active-out',
          'marker-end': 'url(#' + arrId + ')'
        });
        pathsG.appendChild(path);

        if (edge.label) {
          var pill = svgCreate('g', { class: 'rail-pill is-active-out' });
          var pw = Math.max(54, edge.label.length * 6.8 + 14);
          var ph = 20;
          var cx = Math.min(w - pw / 2 - 2, Math.max(pw / 2 + 2, lx));
          pill.appendChild(svgCreate('rect', {
            x: (cx - pw / 2).toFixed(1),
            y: (ly - ph / 2).toFixed(1),
            width: pw.toFixed(1),
            height: ph,
            rx: '7'
          }));
          var txt = svgCreate('text', { x: cx.toFixed(1), y: ly.toFixed(1) });
          txt.textContent = edge.label;
          pill.appendChild(txt);
          pillsG.appendChild(pill);
        }
      });

      svgEl.appendChild(pathsG);
      svgEl.appendChild(pillsG);
    }

    renderScenarioRails();
    var raf = null;
    function scheduleScenarioRails() {
      if (raf) cancelAnimationFrame(raf);
      raf = requestAnimationFrame(renderScenarioRails);
    }
    window.addEventListener('resize', scheduleScenarioRails);
    if (typeof ResizeObserver !== 'undefined') {
      var ro = new ResizeObserver(scheduleScenarioRails);
      ro.observe(layoutEl);
    }
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(scheduleScenarioRails);
    }

    return { refresh: scheduleScenarioRails };
  }

  global.VasuFlow = {
    DEPENDENCY_MAP: DEPENDENCY_MAP,
    mount: mountVasuFlow,
    mountScenario: mountScenarioFlow
  };
})(window);
