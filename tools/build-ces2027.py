#!/usr/bin/env python3
"""Regenerate the CES 2027 hub (dtbrief.com/ces-2027/) from
tools/ces2027.json (Pepe approved Dec 17, 2026; sketch preview approved
same day). Credentialed-media online coverage Jan 4-9, 2027: Media Days
schedule, daily coverage plan, live updates (append to JSON, rebuild).
Inherits the archive.html shell like build-leaders.py; page-local CSS,
asset token untouched."""
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ROOT, "tools", "ces2027.json")
SHELL_SRC = os.path.join(ROOT, "archive.html")
OUT_DIR = os.path.join(ROOT, "ces-2027")


def _load_topnav():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "set_topnav", os.path.join(ROOT, "tools", "set-topnav.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TOPNAV = _load_topnav()

EXTRA_CSS = """
      .ces-badge {
        display: inline-block; border: 1px solid #B48A00; color: #7A5C00;
        border-radius: 999px; padding: 5px 13px; margin: 12px 8px 0 0;
        font-family: "IBM Plex Mono", monospace; font-size: 11.5px;
        font-weight: 600; letter-spacing: .06em; text-transform: uppercase;
      }
      html[data-theme="dark"] .ces-badge { border-color: #FFC800; color: #FFC800; }
      .ces-sec { margin: 34px 0 0; }
      .ces-sec h2 {
        font-family: "Sora", sans-serif; font-size: clamp(24px, 4vw, 34px);
        margin: 6px 0 8px; color: var(--ink);
      }
      .ces-sub { color: var(--ink-soft); line-height: 1.6; max-width: 720px; }
      .ces-table { width: 100%; border-collapse: collapse; margin-top: 14px; font-size: 15px; }
      .ces-table td, .ces-table th {
        padding: 10px 10px; border-bottom: 1px solid var(--rule);
        text-align: left; vertical-align: top; color: var(--ink-soft);
      }
      .ces-table th {
        font-family: "IBM Plex Mono", monospace; font-size: 11px;
        letter-spacing: .1em; text-transform: uppercase; color: var(--ink-faint);
      }
      .ces-table td:first-child {
        font-family: "IBM Plex Mono", monospace; font-size: 13px;
        color: #0090C8; white-space: nowrap; font-weight: 600;
      }
      @media (max-width: 560px) { .ces-table td:first-child { white-space: normal; } }
      .ces-grid {
        display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
        gap: 14px; margin-top: 18px;
      }
      .ces-card {
        border: 1px solid var(--rule); border-left: 4px solid #0090C8;
        background: var(--card); border-radius: 14px; padding: 18px 20px;
      }
      .ces-time {
        font-family: "IBM Plex Mono", monospace; font-size: 11.5px;
        font-weight: 600; letter-spacing: .08em; text-transform: uppercase;
        color: #7A5C00;
      }
      html[data-theme="dark"] .ces-time { color: #FFC800; }
      .ces-card h3 {
        font-family: "Sora", sans-serif; font-size: 19px;
        margin: 6px 0 8px; color: var(--ink);
      }
      .ces-card p { color: var(--ink-soft); line-height: 1.6; margin: 0; font-size: 15px; }
      .ces-live-dot {
        display: inline-block; width: 9px; height: 9px; border-radius: 50%;
        background: #FF3B30; margin-right: 8px;
        box-shadow: 0 0 0 0 rgba(255, 59, 48, .55);
        animation: ces-live-blink 1.4s ease-in-out infinite;
      }
      @keyframes ces-live-blink {
        0%, 100% { opacity: 1; box-shadow: 0 0 0 0 rgba(255, 59, 48, .55); }
        50% { opacity: .25; box-shadow: 0 0 0 7px rgba(255, 59, 48, 0); }
      }
      @media (prefers-reduced-motion: reduce) {
        .ces-live-dot { animation: none; }
      }
      .ces-update { border-left: 3px solid #0090C8; padding: 2px 0 2px 18px; margin: 20px 0; }
      .ces-update h3 { font-family: "Sora", sans-serif; margin: 4px 0; color: var(--ink); }
      .ces-update p { color: var(--ink-soft); line-height: 1.6; margin: 0 0 6px; }
      .ces-links { display: flex; flex-wrap: wrap; gap: 6px 18px; font-size: 14px; }
      .ces-links a { color: var(--accent); font-weight: 600; text-decoration: none; }
      .ces-note { color: var(--ink-faint); font-size: 13.5px; line-height: 1.6; margin-top: 26px; }
"""

BAND = """
        <div class="nl-band">
          <div class="nl-h nl-h-sm">Get the free CES 2027 guide + the daily briefing</div>
          <p class="nl-p"><em>CES 2027: The 10 Announcements That Will Matter</em> &mdash; our free PDF guide to Media Days January 4&ndash;5 and the show floor January 6&ndash;9, in your welcome email when you confirm &mdash; plus CES week in your inbox by 7 AM: the 8&ndash;10 tech stories that matter, plain English, signed by a real editor. Free, no spam, unsubscribe anytime.</p>
          <form class="nl-form" data-nl-form><input type="email" name="email" required placeholder="you@example.com" aria-label="Email address"><button type="submit" class="nl-btn">Send my free guide</button><p class="nl-msg" role="status" aria-live="polite"></p></form>
          <div class="nl-more"><a href="/subscribe/">See what you get &rarr;</a> &middot; <a href="/contact.html#suggest">Suggest a story or lesson</a></div>
        </div>
"""


def esc(s):
    return html.escape(s or "")


def shell(title, description, url):
    shell_html = open(SHELL_SRC, encoding="utf-8").read()
    marker = '    <div class="wrap">'
    assert marker in shell_html, "wrap marker not found in archive.html shell"
    top = shell_html.split(marker, 1)[0] + marker + "\n"
    swaps = [
        ("Archive \u2014 Daily Tech Briefing", title),
        ('content="Every story from every Daily Tech Briefing, newest first \u2014 each linked to the original reporting."',
         'content="%s"' % description),
        ('content="https://dtbrief.com/archive.html"', 'content="%s"' % url),
        ('<link rel="canonical" href="https://dtbrief.com/archive.html" />',
         '<link rel="canonical" href="%s" />' % url),
        ("<strong>Archive</strong>", "<strong>CES 2027</strong>"),
        ("Every story, newest first", "Special coverage, Jan 4\u20139"),
    ]
    for old, new in swaps:
        assert old in top, "shell anchor missing: %r" % old
        top = top.replace(old, new)
    top = top.replace('href="favicon.svg"', 'href="../favicon.svg"')
    top = TOPNAV.apply_to_html(top, "../", "ces")
    assert "</style>" in top
    top = top.replace("</style>", EXTRA_CSS + "    </style>", 1)
    fmark = "    <!-- site-footer -->"
    assert fmark in shell_html, "site footer not found in archive.html shell"
    tail = fmark + shell_html.split(fmark, 1)[1]
    tail = re.sub(r'href="(?!https?:|//|#|mailto:)([^"]+)"',
                  r'href="../\1"', tail)
    tail = tail.replace('  <script src="search.js" defer></script>\n', "")
    return top, tail


def index_page(reg):
    title = "CES 2027 \u2014 Daily Tech Briefing"
    desc = ("CES 2027 covered live online by credentialed media: Media Days "
            "January 4\u20135, show floor January 6\u20139, the announcements "
            "that matter explained in plain English.")
    top, tail = shell(title, desc, "https://dtbrief.com/ces-2027/")
    parts = [top]
    parts.append('      <article>\n')
    parts.append('        <div class="dateline-row">\n'
                 '          <span class="kicker" style="color:#0090C8;">'
                 'Special coverage &middot; Las Vegas + online</span>\n'
                 '        </div>\n')
    parts.append('        <h1>CES <span class="money">2027</span></h1>\n')
    parts.append('        <p class="deck">The world\'s biggest tech show, '
                 'condensed. Media Days January 4&ndash;5, show floor '
                 'January 6&ndash;9 &mdash; covered live online by the '
                 'Daily Tech Briefing, with the announcements that matter '
                 'explained in plain English. No noise. Just signal.</p>\n')
    parts.append('        <div><span class="ces-badge">Credentialed CES 2027 '
                 'media</span><span class="ces-badge">Jan 4&ndash;9, 2027'
                 '</span></div>\n')
    parts.append('        <div class="byline">\n'
                 '          <span class="who">Coverage by Francisco Medina, '
                 'editor</span>\n'
                 '          <span class="dot" aria-hidden="true"></span>\n'
                 '          <span>Daily Tech Briefing</span>\n'
                 '        </div>\n')

    # What to watch
    parts.append('        <section class="ces-sec" aria-label="What to watch">\n')
    parts.append('          <span class="kicker" style="color:#0090C8;">'
                 'What to watch</span>\n')
    parts.append('          <h2>Media Days: the announcements land first</h2>\n')
    parts.append('          <p class="ces-sub">Official CTA schedule, Pacific '
                 'Time. Press conferences are media-only; we monitor the '
                 'livestreams and releases and file what matters.</p>\n')
    parts.append('          <table class="ces-table">\n'
                 '            <tr><th>When (PT)</th><th>Event</th>'
                 '<th>Where</th></tr>\n')
    for row in reg.get("schedule", []):
        parts.append('            <tr><td>%s</td><td>%s</td><td>%s</td></tr>\n'
                     % (esc(row["when"]), esc(row["event"]),
                        esc(row["where"])))
    parts.append('          </table>\n        </section>\n')

    # Coverage plan
    parts.append('        <section class="ces-sec" aria-label="Coverage plan">\n')
    parts.append('          <span class="kicker" style="color:#0090C8;">'
                 'Daily coverage plan</span>\n')
    parts.append('          <h2>How DTBrief covers the week</h2>\n')
    parts.append('          <div class="ces-grid">\n')
    for card in reg.get("plan", []):
        parts.append('            <div class="ces-card">'
                     '<div class="ces-time">%s</div><h3>%s</h3>'
                     '<p>%s</p></div>\n'
                     % (esc(card["time"]), esc(card["title"]),
                        esc(card["body"])))
    parts.append('          </div>\n        </section>\n')

    # Live updates
    updates = reg.get("updates", [])
    parts.append('        <section class="ces-sec" aria-label="Live updates">\n')
    parts.append('          <span class="kicker" style="color:#0090C8;">'
                 '<span class="ces-live-dot" aria-hidden="true"></span>'
                 'Live updates</span>\n')
    if updates:
        parts.append('          <h2>From the show, as it lands</h2>\n')
        parts.append('          <p class="ces-sub">Newest first, '
                     'timestamped ET.</p>\n')
        for u in updates:
            links = "".join(
                '<a href="%s">%s</a>' % (html.escape(ln["href"], quote=True),
                                         esc(ln["label"]))
                for ln in u.get("links", []))
            parts.append('          <div class="ces-update">'
                         '<span class="ces-time">%s</span><h3>%s</h3>'
                         '<p>%s</p>%s</div>\n'
                         % (esc(u["ts_label"]), esc(u["headline"]),
                            esc(u["body"]),
                            ('<div class="ces-links">%s</div>' % links)
                            if links else ""))
    else:
        parts.append('          <h2>Coverage begins January 4</h2>\n')
        parts.append('          <p class="ces-sub">During show week this '
                     'page updates live &mdash; newest first, timestamped '
                     'ET, after each Media Days press-conference block and '
                     'through the show floor days. Bookmark it now; the '
                     'first entries land Monday, January 4.</p>\n')
    parts.append('        </section>\n')

    parts.append(BAND)
    parts.append('        <p class="ces-note">CES is a trademark of the '
                 'Consumer Technology Association. Coverage is independent; '
                 'announcements link to original sources.</p>\n')
    parts.append('      </article>\n    </div>\n\n')
    parts.append(tail)
    page = "".join(parts)
    assert "cloudflareinsights" in page, "analytics beacon missing"
    assert "ces-2027/" in page, "nav link missing"
    return page


def main():
    with open(REGISTRY, encoding="utf-8") as f:
        reg = json.load(f)
    os.makedirs(OUT_DIR, exist_ok=True)
    page = index_page(reg)
    out = os.path.join(OUT_DIR, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print("ces-2027/index.html:", len(reg.get("updates", [])),
          "updates,", len(page), "bytes")


if __name__ == "__main__":
    main()
