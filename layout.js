/** Legacy entry point: all portals use the canonical shared layout engine. */
(function () {
  'use strict';
  if (window.__NGIS_SIDEBAR_V2__ || document.querySelector('script[src*="assets/js/layout.js"]')) return;
  var script = document.createElement('script');
  script.src = new URL('assets/js/layout.js', document.currentScript && document.currentScript.src || window.location.href).href;
  script.async = false;
  document.head.appendChild(script);
})();
