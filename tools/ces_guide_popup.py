"""Exit-intent CES guide popup for lesson pages (Layer 2, Pepe Dec 17, 2026).

Inline style+markup+script injected by tools/build-lesson.py into every
lesson page (no shared-asset change, so no v3 token bump). Existing lesson
HTML files get it via tools/apply-ces-popup.py. Triggers: desktop
mouseleave to top; touch scroll-up after 50% depth, or 45s. Once per
visitor: localStorage key, 30-day expiry. Form reuses data-nl-form wiring
in assets/v3.js (posts to the newsletter Worker /subscribe; the free CES
2027 guide arrives in the welcome email after confirmation).
"""

MARKER = "<!-- ces-guide-popup -->"

POPUP_HTML = MARKER + """
    <style>
      .ces-pop-backdrop{position:fixed;inset:0;z-index:1200;background:rgba(4,8,18,.66);
        display:flex;align-items:center;justify-content:center;padding:18px}
      .ces-pop-backdrop[hidden]{display:none}
      .ces-pop,.ces-pop *{box-sizing:border-box}
      .ces-pop{position:relative;max-width:460px;width:100%;border-radius:18px;
        background:var(--sr-panel,#101830);color:var(--sr-air,#EDF1F8);
        border:1px solid var(--sr-line,rgba(0,194,255,.35));
        border-top:4px solid var(--sr-signal,#00C2FF);
        box-shadow:0 24px 60px rgba(0,0,0,.45);padding:30px 28px 24px;
        font-family:"Sora",system-ui,sans-serif}
      .ces-pop-kicker{font-family:"IBM Plex Mono",monospace;font-size:11.5px;
        font-weight:700;letter-spacing:.12em;text-transform:uppercase;
        color:var(--sr-volt-text,#FFC800);margin:0 0 10px}
      .ces-pop h2{font-family:"Sora",system-ui,sans-serif;font-size:26px;font-weight:800;letter-spacing:0;text-transform:none;line-height:1.2;margin:0 0 10px;color:var(--sr-air,#EDF1F8)}
      .ces-pop p{font-size:15.5px;line-height:1.6;color:var(--sr-air-dim,#A9B4CC);margin:0 0 18px}
      .ces-pop form{display:flex;flex-wrap:wrap;gap:10px}
      .ces-pop input[type=email]{flex:1 1 220px;min-width:0;padding:13px 16px;
        border-radius:999px;border:1px solid var(--sr-line,rgba(0,194,255,.4));
        background:var(--sr-ink2,#0E1528);color:var(--sr-air,#EDF1F8);font-size:16px}
      .ces-pop input[type=email]:focus-visible{outline:2px solid var(--sr-signal,#00C2FF);outline-offset:2px}
      .ces-pop button[type=submit]{padding:13px 24px;border-radius:999px;border:none;
        background:var(--sr-signal,#00C2FF);color:var(--sr-on-signal,#0A0F1E);
        font-weight:700;font-size:15px;cursor:pointer}
      .ces-pop button[type=submit]:focus-visible,.ces-pop-close:focus-visible{
        outline:2px solid var(--sr-signal,#00C2FF);outline-offset:2px}
      .ces-pop .nl-msg{flex-basis:100%;font-size:14px;line-height:1.5;
        color:var(--sr-air-dim,#A9B4CC);margin:4px 0 0}
      .ces-pop-fine{font-size:12.5px!important;color:var(--sr-air-faint,#6E7B99)!important;margin:14px 0 0!important}
      .ces-pop-close{position:absolute;top:10px;right:12px;width:38px;height:38px;
        border-radius:50%;border:1px solid var(--sr-line-soft,rgba(237,241,248,.2));
        background:transparent;color:var(--sr-air-dim,#A9B4CC);font-size:20px;
        line-height:1;cursor:pointer}
      @media (prefers-reduced-motion:no-preference){
        .ces-pop{animation:ces-pop-in .25s ease-out}
        @keyframes ces-pop-in{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
      }
    </style>
    <div class="ces-pop-backdrop" id="ces-guide-popup" hidden>
      <div class="ces-pop" role="dialog" aria-modal="true"
           aria-labelledby="ces-pop-title" aria-describedby="ces-pop-desc">
        <button type="button" class="ces-pop-close" aria-label="Close">&times;</button>
        <p class="ces-pop-kicker">Free guide &middot; CES 2027 &middot; Jan 4&ndash;9</p>
        <h2 id="ces-pop-title">Get the free CES 2027 guide + the daily briefing</h2>
        <p id="ces-pop-desc"><em>CES 2027: The 10 Announcements That Will
          Matter</em> &mdash; what to watch at Media Days January 4&ndash;5
          and the show floor January 6&ndash;9, from credentialed media
          coverage. Confirm your email and the PDF arrives with your
          welcome email, then the briefing weekday mornings by 7 AM ET.</p>
        <form class="nl-form" data-nl-form>
          <input type="email" name="email" required placeholder="you@example.com"
                 aria-label="Email address" autocomplete="email">
          <button type="submit" class="nl-btn">Send my free guide</button>
          <p class="nl-msg" role="status" aria-live="polite"></p>
        </form>
        <p class="ces-pop-fine">Free, no spam, unsubscribe anytime. Shown once.</p>
      </div>
    </div>
    <script>
    (function () {
      "use strict";
      var KEY = "dtb-ces-guide-popup-v1", DAYS = 30;
      var root = document.getElementById("ces-guide-popup");
      if (!root) return;
      try {
        var seen = parseInt(localStorage.getItem(KEY) || "0", 10);
        if (seen && Date.now() - seen < DAYS * 864e5) return;
      } catch (e) {}
      var shown = false, lastFocus = null;
      function mark() { try { localStorage.setItem(KEY, String(Date.now())); } catch (e) {} }
      function show() {
        if (shown) return; shown = true; mark();
        lastFocus = document.activeElement;
        root.hidden = false;
        var input = root.querySelector('input[type="email"]');
        if (input) input.focus();
      }
      function hide() {
        root.hidden = true; mark();
        if (lastFocus && lastFocus.focus) lastFocus.focus();
      }
      root.querySelector(".ces-pop-close").addEventListener("click", hide);
      root.addEventListener("click", function (e) { if (e.target === root) hide(); });
      document.addEventListener("keydown", function (e) {
        if (root.hidden) return;
        if (e.key === "Escape") { hide(); return; }
        if (e.key === "Tab") {
          var f = root.querySelectorAll("button, input");
          var first = f[0], last = f[f.length - 1];
          if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
          else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
        }
      });
      var form = root.querySelector("form[data-nl-form]");
      if (form) form.addEventListener("submit", mark);
      var fine = window.matchMedia && window.matchMedia("(pointer:fine)").matches;
      if (fine) {
        document.addEventListener("mouseleave", function (e) {
          if (!e.relatedTarget && e.clientY <= 8) show();
        });
      } else {
        var maxY = 0, deep = false;
        window.addEventListener("scroll", function () {
          var y = window.scrollY || 0;
          var h = document.documentElement.scrollHeight - window.innerHeight;
          if (h > 0 && y / h >= 0.5) deep = true;
          if (y > maxY) maxY = y;
          if (deep && maxY - y > 140) show();
        }, { passive: true });
        setTimeout(show, 45000);
      }
      window.__cesGuidePopupShow = show; /* test hook */
    })();
    </script>
<!-- /ces-guide-popup -->"""


def apply_to_html(html):
    """Insert popup before </body>; idempotent. Returns (html, changed)."""
    if MARKER in html:
        return html, False
    assert "</body>" in html, "no </body> in lesson page"
    return html.replace("</body>", POPUP_HTML + "\n</body>", 1), True
