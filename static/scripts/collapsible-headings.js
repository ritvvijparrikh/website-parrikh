(function () {
  var HEADING_RE = /^H([2-6])$/;

  function getLevel(el) {
    if (!el || el.nodeType !== 1) return 0;
    var m = HEADING_RE.exec(el.tagName);
    return m ? parseInt(m[1], 10) : 0;
  }

  function buildTree(container) {
    var nodes = Array.prototype.slice.call(container.childNodes);
    var root = document.createDocumentFragment();
    var stack = [{ level: 1, body: root }];
    var counters = [0, 0, 0, 0, 0]; // H2..H6

    nodes.forEach(function (node) {
      var level = getLevel(node);
      if (level > 0) {
        var idx = level - 2; // 0 for H2, 1 for H3, ...
        counters[idx] += 1;
        for (var j = idx + 1; j < counters.length; j++) {
          counters[j] = 0;
        }
        var parts = [];
        for (var k = 0; k <= idx; k++) {
          parts.push(counters[k] > 0 ? counters[k] : 1);
        }
        var numSpan = document.createElement('span');
        numSpan.className = 'fold-num';
        numSpan.textContent = parts.join('.') + ' ';
        node.insertBefore(numSpan, node.firstChild);

        while (stack.length > 1 && stack[stack.length - 1].level >= level) {
          stack.pop();
        }

        var section = document.createElement('div');
        section.className = 'fold-section';
        section.setAttribute('data-level', String(level));

        var headRow = document.createElement('div');
        headRow.className = 'fold-heading fold-level-' + level;

        var toggle = document.createElement('button');
        toggle.type = 'button';
        toggle.className = 'fold-toggle';
        toggle.setAttribute('aria-expanded', 'true');
        toggle.setAttribute('aria-label', 'Toggle section');
        toggle.innerHTML = '&#9656;';

        var levelCtl = document.createElement('button');
        levelCtl.type = 'button';
        levelCtl.className = 'fold-level-ctl';
        levelCtl.textContent = 'Collapse all below';

        var body = document.createElement('div');
        body.className = 'fold-body';

        headRow.appendChild(toggle);
        headRow.appendChild(node);
        headRow.appendChild(levelCtl);
        section.appendChild(headRow);
        section.appendChild(body);

        stack[stack.length - 1].body.appendChild(section);
        stack.push({ level: level, body: body });
      } else {
        stack[stack.length - 1].body.appendChild(node);
      }
    });

    container.appendChild(root);
  }

  function setCollapsed(section, collapsed) {
    section.classList.toggle('is-collapsed', collapsed);
    var toggle = section.querySelector(':scope > .fold-heading > .fold-toggle');
    if (toggle) {
      toggle.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
    }
    if (!collapsed) {
      window.dispatchEvent(new Event('resize'));
    }
  }

  function hasAnyOpenBelow(section) {
    var descendants = section.querySelectorAll('.fold-section');
    for (var i = 0; i < descendants.length; i++) {
      if (!descendants[i].classList.contains('is-collapsed')) return true;
    }
    return false;
  }

  function updateAllLabels(container) {
    container.querySelectorAll('.fold-section').forEach(function (section) {
      var btn = section.querySelector(':scope > .fold-heading > .fold-level-ctl');
      if (!btn) return;
      var descendants = section.querySelectorAll('.fold-section');
      if (descendants.length === 0) {
        btn.style.display = 'none';
        return;
      }
      btn.textContent = hasAnyOpenBelow(section) ? 'Collapse all below' : 'Expand all below';
    });
  }

  function buildToc(container) {
    var trigger = document.getElementById('doc-toc-trigger');
    if (!trigger) return;

    var headings = Array.prototype.slice.call(
      container.querySelectorAll('.fold-heading > h2, .fold-heading > h3, .fold-heading > h4')
    );
    if (headings.length === 0) return;

    headings.forEach(function (h, i) {
      if (!h.id) h.id = 'toc-h-' + (i + 1);
    });

    var overlay = document.createElement('div');
    overlay.id = 'doc-toc-overlay';
    overlay.className = 'doc-toc-overlay';

    var panel = document.createElement('aside');
    panel.className = 'doc-toc-panel';
    panel.setAttribute('role', 'dialog');
    panel.setAttribute('aria-modal', 'true');
    panel.setAttribute('aria-label', 'Table of contents');

    var panelHead = document.createElement('div');
    panelHead.className = 'doc-toc-head';
    panelHead.innerHTML = '<span class="doc-toc-title">Vasu (Detailed)</span>';

    var closeBtn = document.createElement('button');
    closeBtn.type = 'button';
    closeBtn.className = 'doc-toc-close';
    closeBtn.setAttribute('aria-label', 'Close table of contents');
    closeBtn.innerHTML = '&times;';
    panelHead.appendChild(closeBtn);

    var nav = document.createElement('nav');
    nav.className = 'doc-toc-list';

    var items = headings.map(function (h) {
      var level = getLevel(h);
      var a = document.createElement('a');
      a.className = 'doc-toc-item doc-toc-l' + level;
      a.href = '#' + h.id;
      a.textContent = h.textContent.trim();
      nav.appendChild(a);
      return { heading: h, link: a };
    });

    panel.appendChild(panelHead);
    panel.appendChild(nav);
    overlay.appendChild(panel);
    document.body.appendChild(overlay);

    function findActiveIndex() {
      var offset = 120;
      var activeIdx = 0;
      for (var i = 0; i < items.length; i++) {
        var rect = items[i].heading.getBoundingClientRect();
        if (rect.top <= offset) {
          activeIdx = i;
        } else {
          break;
        }
      }
      return activeIdx;
    }

    function isOpen() {
      return overlay.classList.contains('is-open');
    }

    function openToc() {
      var activeIdx = findActiveIndex();
      items.forEach(function (item, idx) {
        item.link.classList.toggle('is-active', idx === activeIdx);
      });
      overlay.classList.add('is-open');
      trigger.setAttribute('aria-expanded', 'true');
      document.body.style.overflow = 'hidden';

      var activeLink = items[activeIdx] && items[activeIdx].link;
      if (activeLink) {
        activeLink.scrollIntoView({ block: 'center', behavior: 'instant' });
      }
    }

    function closeToc() {
      overlay.classList.remove('is-open');
      trigger.setAttribute('aria-expanded', 'false');
      document.body.style.overflow = '';
    }

    trigger.addEventListener('click', function () {
      if (!isOpen()) openToc();
      else closeToc();
    });

    closeBtn.addEventListener('click', closeToc);

    overlay.addEventListener('click', function (e) {
      if (e.target === overlay) closeToc();
    });

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && isOpen()) closeToc();
    });

    nav.addEventListener('click', function (e) {
      var link = e.target.closest('.doc-toc-item');
      if (!link) return;
      e.preventDefault();
      var targetId = link.getAttribute('href').slice(1);
      var target = document.getElementById(targetId);
      closeToc();
      if (!target) return;

      // Expand any collapsed ancestor sections so the heading is visible
      var parent = target.closest('.fold-section');
      while (parent) {
        setCollapsed(parent, false);
        parent = parent.parentElement ? parent.parentElement.closest('.fold-section') : null;
      }
      updateAllLabels(container);

      var y = target.getBoundingClientRect().top + window.scrollY - 64;
      window.scrollTo({ top: Math.max(0, y), behavior: 'smooth' });
    });

    // Live scroll breadcrumb: Vasu (Detailed) / 1 Features / 1.1 Export / ...
    var crumbEl = document.getElementById('doc-scroll-crumb');
    if (crumbEl) {
      var lastKey = '';
      var ticking = false;

      function updateCrumb() {
        ticking = false;
        var offset = 84;
        var trail = [];
        for (var i = 0; i < items.length; i++) {
          var h = items[i].heading;
          var lvl = getLevel(h);
          if (lvl > 3) continue;
          var rect = h.getBoundingClientRect();
          if (rect.top <= offset) {
            while (trail.length > 0 && getLevel(trail[trail.length - 1]) >= lvl) {
              trail.pop();
            }
            trail.push(h);
          } else {
            break;
          }
        }

        var key = trail.map(function (h) { return h.id; }).join('|');
        if (key === lastKey) return;
        lastKey = key;

        crumbEl.innerHTML = '';
        trail.forEach(function (h) {
          var sep = document.createElement('span');
          sep.className = 'doc-crumb-sep';
          sep.textContent = '/';
          crumbEl.appendChild(sep);

          var a = document.createElement('a');
          a.className = 'doc-crumb-link';
          a.href = '#' + h.id;
          a.textContent = h.textContent.trim();
          a.addEventListener('click', function (ev) {
            ev.preventDefault();
            var y = h.getBoundingClientRect().top + window.scrollY - 68;
            window.scrollTo({ top: Math.max(0, y), behavior: 'smooth' });
          });
          crumbEl.appendChild(a);
        });
      }

      window.addEventListener('scroll', function () {
        if (!ticking) {
          ticking = true;
          window.requestAnimationFrame(updateCrumb);
        }
      }, { passive: true });
      updateCrumb();
    }
  }

  function applyDefaultFoldState(container) {
    container.querySelectorAll('.fold-section').forEach(function (section) {
      var level = parseInt(section.getAttribute('data-level'), 10);
      var hasChildren = section.querySelector('.fold-section') !== null;
      if (level >= 5 || !hasChildren) {
        setCollapsed(section, true);
      }
    });
  }

  function init() {
    var containers = document.querySelectorAll('.doc-section');
    containers.forEach(function (container) {
      buildTree(container);
      applyDefaultFoldState(container);
      updateAllLabels(container);
      buildToc(container);

      container.addEventListener('click', function (e) {
        var levelBtn = e.target.closest('.fold-level-ctl');
        if (levelBtn && container.contains(levelBtn)) {
          e.stopPropagation();
          var section = levelBtn.closest('.fold-section');
          if (!section) return;
          var descendants = section.querySelectorAll('.fold-section');
          if (descendants.length === 0) return;
          var shouldCollapse = hasAnyOpenBelow(section);

          setCollapsed(section, false);
          descendants.forEach(function (desc) {
            setCollapsed(desc, shouldCollapse);
          });

          updateAllLabels(container);
          return;
        }

        var toggleBtn = e.target.closest('.fold-toggle');
        if (toggleBtn && container.contains(toggleBtn)) {
          var section = toggleBtn.closest('.fold-section');
          if (!section) return;
          setCollapsed(section, !section.classList.contains('is-collapsed'));
          updateAllLabels(container);
        }
      });
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
