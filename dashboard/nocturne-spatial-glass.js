/* Chase Studio — Nocturne Atelier (Default) + Spatial Glass Switcher */
(function () {
  var STORAGE_KEY = 'chase_dash_theme';
  var root = document.documentElement;

  function applyTheme(theme) {
    var normalized = theme === 'spatial' ? 'spatial' : 'nocturne';
    root.setAttribute('data-dash-theme', normalized);
    try {
      localStorage.setItem(STORAGE_KEY, normalized);
    } catch (_) {}

    var metaTheme = document.querySelector('meta[name="theme-color"]');
    if (metaTheme) {
      metaTheme.setAttribute('content', normalized === 'spatial' ? '#0F172A' : '#0A0C11');
    }

    var btns = document.querySelectorAll('#ns-theme-switcher button');
    btns.forEach(function (btn) {
      btn.setAttribute('aria-pressed', btn.getAttribute('data-theme') === normalized ? 'true' : 'false');
    });
  }

  var initial = 'nocturne';
  try {
    var saved = localStorage.getItem(STORAGE_KEY);
    if (saved === 'spatial' || saved === 'nocturne') initial = saved;
  } catch (_) {}
  root.setAttribute('data-dash-theme', initial);

  function mountSwitcher() {
    if (document.getElementById('ns-theme-switcher')) return;
    var wrap = document.createElement('div');
    wrap.id = 'ns-theme-switcher';
    wrap.setAttribute('role', 'group');
    wrap.setAttribute('aria-label', 'Dashboard visual theme');

    var btnNoc = document.createElement('button');
    btnNoc.type = 'button';
    btnNoc.setAttribute('data-theme', 'nocturne');
    btnNoc.textContent = 'Nocturne Atelier';
    btnNoc.addEventListener('click', function () { applyTheme('nocturne'); });

    var btnSpa = document.createElement('button');
    btnSpa.type = 'button';
    btnSpa.setAttribute('data-theme', 'spatial');
    btnSpa.textContent = 'Spatial Glass';
    btnSpa.addEventListener('click', function () { applyTheme('spatial'); });

    wrap.appendChild(btnNoc);
    wrap.appendChild(btnSpa);
    document.body.appendChild(wrap);
    applyTheme(initial);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mountSwitcher);
  } else {
    mountSwitcher();
  }
})();
