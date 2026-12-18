"""Delayed homepage subscribe popup (Pepe approved Dec 17, 2026 7:52 PM EST).

Homepage only, injected inline by tools/build-homepage-v3.py (no shared
v3.css/v3.js change, so no asset-token bump). Fires after 25s on page OR
50% scroll, whichever first. Small card slides up from the bottom-right
corner (mobile: full-width bottom sheet, safe-area aware) — never a
center modal, never blocks the player or headlines. One-tap dismiss;
localStorage suppression 30 days on dismiss or subscribe; never shows if
the subscribed flag is present. Form reuses data-nl-form wiring in
assets/v3.js with data-source="home-popup" (attribution counted
separately). Reduced motion respected.
"""

POPUP_HTML = """  <!-- home-subscribe-popup -->
  <style>
    .home-pop,.home-pop *{box-sizing:border-box}
    .home-pop{position:fixed;right:18px;bottom:18px;z-index:1100;width:min(380px,calc(100vw - 36px));
      border-radius:16px;background:var(--sr-panel,#101830);color:var(--sr-air,#EDF1F8);
      border:1px solid var(--sr-line,rgba(0,194,255,.35));
      border-top:4px solid var(--sr-signal,#00C2FF);
      box-shadow:0 20px 50px rgba(0,0,0,.45);padding:20px 20px 16px;
      font-family:"Sora",system-ui,sans-serif}
    .home-pop[hidden]{display:none}
    .home-pop-kicker{font-family:"IBM Plex Mono",monospace;font-size:11px;font-weight:700;
      letter-spacing:.12em;text-transform:uppercase;color:var(--sr-volt-text,#FFC800);margin:0 34px 8px 0}
    .home-pop h2{font-family:"Sora",system-ui,sans-serif;font-size:20px;font-weight:800;
      letter-spacing:0;text-transform:none;line-height:1.25;margin:0 34px 8px 0;color:var(--sr-air,#EDF1F8)}
    .home-pop p{font-size:14.5px;line-height:1.55;color:var(--sr-air-dim,#A9B4CC);margin:0 0 14px}
    .home-pop form{display:flex;flex-wrap:wrap;gap:8px}
    .home-pop input[type=email]{flex:1 1 180px;min-width:0;padding:12px 15px;border-radius:999px;
      border:1px solid var(--sr-line,rgba(0,194,255,.4));
      background:var(--sr-ink2,#0E1528);color:var(--sr-air,#EDF1F8);font-size:16px}
    .home-pop input[type=email]:focus-visible{outline:2px solid var(--sr-signal,#00C2FF);outline-offset:2px}
    .home-pop button[type=submit]{padding:12px 20px;border-radius:999px;border:none;
      background:var(--sr-signal,#00C2FF);color:var(--sr-on-signal,#0A0F1E);
      font-weight:700;font-size:14.5px;cursor:pointer}
    .home-pop button[type=submit]:focus-visible,.home-pop-close:focus-visible{
      outline:2px solid var(--sr-signal,#00C2FF);outline-offset:2px}
    .home-pop .nl-msg{flex-basis:100%;font-size:13.5px;line-height:1.5;
      color:var(--sr-air-dim,#A9B4CC);margin:2px 0 0}
    .home-pop-fine{font-size:12px!important;color:var(--sr-air-faint,#6E7B99)!important;margin:10px 0 0!important}
    .home-pop-close{position:absolute;top:10px;right:10px;width:36px;height:36px;border-radius:50%;
      border:1px solid var(--sr-line-soft,rgba(237,241,248,.2));background:transparent;
      color:var(--sr-air-dim,#A9B4CC);font-size:19px;line-height:1;cursor:pointer}
    @media (max-width:640px){
      .home-pop{left:0;right:0;bottom:0;width:100%;border-radius:16px 16px 0 0;
        padding:18px 18px calc(14px + env(safe-area-inset-bottom,0px))}
    }
    @media (prefers-reduced-motion:no-preference){
      .home-pop{animation:home-pop-in .3s ease-out}
      @keyframes home-pop-in{from{opacity:0;transform:translateY(24px)}to{opacity:1;transform:none}}
    }
  </style>
  <div class="home-pop" id="home-subscribe-popup" hidden
       role="dialog" aria-labelledby="home-pop-title" aria-describedby="home-pop-desc">
    <button type="button" class="home-pop-close" aria-label="Close">&times;</button>
    <p class="home-pop-kicker">Free guide &middot; CES 2027 &middot; Jan 4&ndash;9</p>
    <h2 id="home-pop-title">Get the free CES 2027 guide + the briefing by 7 AM</h2>
    <p id="home-pop-desc"><em>CES 2027: The 10 Announcements That Will
      Matter</em> (free PDF in your welcome email) plus the weekday
      briefing &mdash; the tech stories that matter, plain English,
      about 4 minutes.</p>
    <form class="nl-form" data-nl-form data-source="home-popup">
      <input type="email" name="email" required placeholder="you@example.com"
             aria-label="Email address" autocomplete="email">
      <button type="submit" class="nl-btn">Send my free guide</button>
      <p class="nl-msg" role="status" aria-live="polite"></p>
    </form>
    <p class="home-pop-fine">Free, no spam, unsubscribe anytime. Shown once.</p>
  </div>
  <script>
  (function () {
    "use strict";
    var KEY = "dtb-home-popup-v1", SUB_KEY = "dtb-subscribed", DAYS = 30;
    var root = document.getElementById("home-subscribe-popup");
    if (!root) return;
    try {
      if (localStorage.getItem(SUB_KEY)) return;
      var seen = parseInt(localStorage.getItem(KEY) || "0", 10);
      if (seen && Date.now() - seen < DAYS * 864e5) return;
    } catch (e) {}
    var shown = false;
    function mark() { try { localStorage.setItem(KEY, String(Date.now())); } catch (e) {} }
    function show() {
      if (shown) return; shown = true;
      root.hidden = false;
    }
    function hide() { root.hidden = true; mark(); }
    root.querySelector(".home-pop-close").addEventListener("click", hide);
    document.addEventListener("keydown", function (e) {
      if (!root.hidden && e.key === "Escape") hide();
    });
    var form = root.querySelector("form[data-nl-form]");
    if (form) form.addEventListener("submit", function () {
      mark();
      try { localStorage.setItem(SUB_KEY, String(Date.now())); } catch (e) {}
    });
    setTimeout(show, 25000);
    function onScroll() {
      var h = document.documentElement.scrollHeight - window.innerHeight;
      if (h > 0 && (window.scrollY || 0) / h >= 0.5) {
        window.removeEventListener("scroll", onScroll);
        show();
      }
    }
    window.addEventListener("scroll", onScroll, { passive: true });
    window.__homePopupShow = show; /* test hook */
  })();
  </script>
  <!-- /home-subscribe-popup -->"""
