(function () {
  function initSwitcher(root) {
    var img = root.querySelector('[data-switcher-img]');
    var caption = root.querySelector('[data-switcher-caption]');
    var buttons = Array.prototype.slice.call(root.querySelectorAll('.location-angle-btn'));
    if (!img || !buttons.length) return;

    // Quietly preload alternate angles so switching feels instant.
    buttons.forEach(function (btn) {
      var src = btn.getAttribute('data-angle-src');
      if (src && src !== img.getAttribute('src')) {
        var pre = new Image();
        pre.src = src;
      }
    });

    function activate(btn) {
      var src = btn.getAttribute('data-angle-src');
      var alt = btn.getAttribute('data-angle-alt') || '';
      var cap = btn.getAttribute('data-angle-caption') || alt;

      if (src) img.setAttribute('src', src);
      img.setAttribute('alt', alt);
      if (caption) caption.textContent = cap;

      buttons.forEach(function (b) {
        var active = b === btn;
        b.classList.toggle('is-active', active);
        b.setAttribute('aria-selected', active ? 'true' : 'false');
        b.setAttribute('tabindex', active ? '0' : '-1');
      });
    }

    buttons.forEach(function (btn, idx) {
      btn.setAttribute('tabindex', btn.classList.contains('is-active') ? '0' : '-1');
      btn.addEventListener('click', function () {
        activate(btn);
      });
      btn.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
          e.preventDefault();
          var nextIdx = e.key === 'ArrowRight'
            ? (idx + 1) % buttons.length
            : (idx - 1 + buttons.length) % buttons.length;
          activate(buttons[nextIdx]);
          buttons[nextIdx].focus();
        }
      });
    });
  }

  function boot() {
    var switchers = document.querySelectorAll('[data-location-switcher]');
    for (var i = 0; i < switchers.length; i++) {
      initSwitcher(switchers[i]);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
