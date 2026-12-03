/* ImmiLane shared page script: anonymous page-view count.
 *
 * ImmiLane shows no advertising since December 4, 2026; every other check and
 * notice that used to live in this file was removed then. What is left is the
 * page-view count: one anonymous beacon per page view to ImmiLane's own
 * Worker, same address, same payload and same transport as before (b = 0,
 * s = []). No cookies, no identifiers, no IP storage.
 *
 * After editing this file run: python3 scripts/insert_session_check.py
 * (it refreshes the ?v= version stamp on every page).
 */
(function () {
  'use strict';
  try {
    if (window.__ilSessionCheck) return;
    window.__ilSessionCheck = 1;

    var SEND_MS = 550;   // after the page is ready (the old beacon went out after 0.2 s + 0.35 s of checks)

    var h = location.hostname;
    var IS_PROD = (h === 'immilane.com' || h === 'www.immilane.com');
    var API = IS_PROD
      ? 'https://immilane-api.younusahamad.workers.dev'
      : 'https://immilane-api-staging.younusahamad.workers.dev';

    function page() { return (location.pathname || '/').slice(0, 64); }
    function device() { return (window.matchMedia && matchMedia('(pointer:coarse)').matches) ? 'm' : 'd'; }

    var sent = false;
    function send() {
      if (sent) return;
      sent = true;
      try {
        var payload = JSON.stringify({ b: 0, s: [], p: page(), dv: device() });
        var url = API + '/api/session-check';
        if (!(navigator.sendBeacon && navigator.sendBeacon(url, payload))) {
          fetch(url, { method: 'POST', body: payload, keepalive: true }).catch(function () {});
        }
      } catch (e) {}
    }

    function kick() { setTimeout(send, SEND_MS); }
    if (document.readyState === 'complete' || document.readyState === 'interactive') { kick(); }
    else { document.addEventListener('DOMContentLoaded', kick); }
  } catch (e) {}
})();

/* Maintenance banner (2026-10-31, Pi outage). Thin dismissible bar at the top
 * of every page; dismissal remembered in localStorage per BANNER_ID.
 * REMOVE: set BANNER_ON = false (or delete this block), then run
 * python3 scripts/insert_session_check.py and push. */
(function () {
  'use strict';
  var BANNER_ON = false;
  var BANNER_ID = 'il-maint-2026-10-31b';
  var BANNER_TEXT = 'Scheduled maintenance: some data may be out of date until Tuesday, Nov 3.';
  try {
    if (!BANNER_ON) return;
    try { if (localStorage.getItem('il-banner-closed') === BANNER_ID) return; } catch (e) {}
    function show() {
      if (document.getElementById('il-maint')) return;
      var bar = document.createElement('div');
      bar.id = 'il-maint';
      bar.setAttribute('role', 'status');
      bar.style.cssText = 'position:relative;z-index:2147483000;background:#fff4d6;color:#5c4400;border-bottom:1px solid #f0d58a;font:12.5px/1.4 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif;padding:5px 34px 5px 12px;text-align:center;margin:0;';
      var txt = document.createElement('span');
      txt.textContent = BANNER_TEXT;
      var x = document.createElement('button');
      x.type = 'button';
      x.setAttribute('aria-label', 'Dismiss');
      x.textContent = '×';
      x.style.cssText = 'position:absolute;right:6px;top:50%;transform:translateY(-50%);background:none;border:0;color:#5c4400;font-size:17px;line-height:1;cursor:pointer;padding:2px 6px;';
      x.onclick = function () {
        try { localStorage.setItem('il-banner-closed', BANNER_ID); } catch (e) {}
        if (bar.parentNode) bar.parentNode.removeChild(bar);
      };
      bar.appendChild(txt);
      bar.appendChild(x);
      document.body.insertBefore(bar, document.body.firstChild);
    }
    if (document.body) show();
    else document.addEventListener('DOMContentLoaded', show);
  } catch (e) {}
})();
