#!/usr/bin/env python3
"""Install the Signal Room masthead on every dtbrief.com page
(originally Nov 14, 2026; Dec 4, 2026 fix pass: the shared header is now
the homepage's Signal Room masthead itself — Signal tile + DTBrief
wordmark, tagline, the page's date/section slot, the Dark/Light pill in
the markup, and the homepage's mono nav row — with the section nav
(Today / AI / Chips & Hardware / Big Tech / Business & Markets /
Security & Privacy / Learn / Events / Breaking + Listen dropdown) kept
as a secondary mono row under it. The old centered "Tech Briefing."
masthead is removed wherever it still stands. The homepage is NOT
covered here — it carries its own Signal Room masthead from
tools/build-homepage-v3.py.

The block (marked <!-- site-topnav --> ... <!-- /site-topnav -->) carries
its own <style> and <script>: the masthead styles reuse the .sr-*
component rules in /assets/v3.css (colors from the --sr-* variables);
the block adds only the inner-page container, the secondary section nav
and the Listen dropdown. The search button expands a search row driving
search-index.json from any page (depth-correct relative fetch + result
links). The Dark/Light pill is part of the markup; /assets/v3.js wires
it (localStorage "dtb-theme").

The masthead's right-hand slot carries the page's own strong/sub lines,
carried over from the old .masthead-meta (or from the previous block's
.sr-mast-date on re-runs), so per-page dates and section names survive
regeneration — generators swap that text before calling apply_to_html
(build-events.py, build-breaking-archive.py, build-sections.py swap the
<strong> line; build-lesson.py rewrites the whole .sr-mast-date div).

Idempotent: a page already carrying the new block gets it regenerated
in place; a re-run changes 0 files.

Active state per page: posts -> their topic from tools/topics.json;
lessons + learn/index -> Learn; archive.html -> Latest; breaking/ ->
Breaking; section pages -> their section; everything else -> none.
The primary nav row mirrors it where it has an item (Learn -> Learning
Center, Events -> Events, Latest -> Archive).

Generators (build-lesson.py, build-sections.py, build-breaking-archive.py,
build-events.py) import apply_to_html() from this file so rebuilt pages
keep the header. Run from anywhere:  python3 tools/set-topnav.py

Sitewide strips (Pepe, Dec 29, 2026): header_block() appends BOTH
bands directly under the masthead, inside the layout width and the
marked block — the red Breaking band (tools/breaking_strip.py, only
for a live item inside its 12-hour window) above the blue CES 2027
band (tools/ces_strip.py variant="blue", date-gated Dec 17, 2026–
Jan 9, 2027, label switches to "Live coverage" Jan 4) — so every
page carrying this header, and every builder importing
apply_to_html, keeps them through daily rebuilds. Inline scripts
remove each band after its window even on never-rebuilt pages.
When a breaking item goes live/changes/expires, re-run this file
(tools/set-topnav.py) plus tools/apply-strips.py and push the
changed pages so the band appears/disappears sitewide.

Note: the search-result card's kicker class is "pkicker", not "kicker" —
build-lesson.py swaps the first <span class="kicker"> in the template,
and the header script must never be that first match.
"""
import datetime
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
START = "<!-- site-topnav -->"
END = "<!-- /site-topnav -->"

def _load_tool(name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _strips_html(prefix):
    """Sitewide bands under the masthead (Pepe, Dec 29, 2026): red
    Breaking band above blue CES 2027 band, inside the layout width
    (.srm-inner, same container as the masthead). Loaded by path so
    builders importing this file from anywhere keep working."""
    breaking = _load_tool("breaking_strip").strip_html(prefix, indent="")
    ces = _load_tool("ces_strip").strip_html(prefix, indent="",
                                             variant="blue")
    bands = "\n".join(b for b in (breaking, ces) if b)
    if not bands:
        return ""
    return '<div class="srm-inner">\n' + bands + "\n</div>"


SPOTIFY = "https://open.spotify.com/show/2ssu27PcFaDaeQkVqPz9ls"
APPLE = "https://podcasts.apple.com/us/podcast/daily-tech-briefing/id6822945922"
SUBSCRIBE = "/subscribe/"

NAV_ITEMS = [
    ("latest", "Today", "archive.html"),
    ("ai", "AI", "sections/ai.html"),
    ("chips", "Chips & Hardware", "sections/chips.html"),
    ("big-tech", "Big Tech", "sections/big-tech.html"),
    ("business", "Business & Markets", "sections/business.html"),
    ("security", "Security & Privacy", "sections/security.html"),
    ("learn", "Learn", "learn/"),
    ("events", "Events", "events/"),
    ("source", "From the Source", "from-the-source/"),
    ("breaking", "Breaking", "breaking/"),
]

CSS = """<style>
  /* Signal Room masthead, inner pages (v3 fix pass, Dec 4, 2026): the
     homepage masthead — tile + wordmark, tagline, date slot, Dark/Light
     pill, mono nav rows — reusing the .sr-* rules in /assets/v3.css.
     Only the inner-page container, the secondary section nav and the
     Listen dropdown are styled here. Colors come from the --sr-*
     variables in /assets/v3.css (dark values as fallbacks). */
  .srm-inner { max-width: 1080px; margin: 0 auto; padding: 0 24px; }
  /* CES 2027 strip (Dec 18, 2026): same .sr-statusbar band as the
     homepage strip, inner row at the homepage strip's 1180px geometry so the band stays one line on desktop. */
  .ces-strip-inner { max-width: 1180px; margin: 0 auto; padding: 9px 20px; display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }
  @media (max-width: 620px) {
    .ces-strip-inner { flex-wrap: nowrap; overflow-x: auto; gap: 10px; padding: 7px 16px; scrollbar-width: none; }
    .ces-strip-inner::-webkit-scrollbar { display: none; }
    .ces-strip-inner span, .ces-strip-inner a { white-space: nowrap; }
  }
  .srm-secnav { display: flex; align-items: center; gap: 2px; flex-wrap: wrap; border-bottom: 1px solid var(--sr-line, rgba(0, 194, 255, .22)); }
  .srm-secnav > a, .sitehdr-listen-label { font-family: "IBM Plex Mono", monospace; font-size: 11.5px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: var(--sr-air-faint, #6E7B99); text-decoration: none; padding: 10px 9px; border-bottom: 2px solid transparent; white-space: nowrap; }
  .srm-secnav > a:hover, .sitehdr-listen-label:hover { color: var(--sr-signal, #00C2FF); }
  .srm-secnav > a.active { color: var(--sr-signal, #00C2FF); border-bottom-color: var(--sr-signal, #00C2FF); }
  .sitehdr-dot { display: inline-block; width: 7px; height: 7px; border-radius: 50%; background: #FF5A3C; margin-right: 6px; vertical-align: 2px; animation: sitehdr-pulse 1.6s ease-in-out infinite; }
  @keyframes sitehdr-pulse { 0%, 100% { opacity: 1; } 50% { opacity: .25; } }
  @media (prefers-reduced-motion: reduce) { .sitehdr-dot { animation: none; } }
  .sitehdr-listen { position: relative; display: inline-block; }
  .sitehdr-listen-label { cursor: pointer; display: inline-block; }
  .sitehdr-drop { display: none; position: absolute; top: 100%; left: 0; min-width: 190px; background: var(--sr-panel, #101830); border: 1px solid var(--sr-line, rgba(0, 194, 255, .22)); border-radius: 12px; box-shadow: 0 10px 30px rgba(10, 15, 30, .14); padding: 8px; z-index: 60; }
  .sitehdr-listen:hover .sitehdr-drop, .sitehdr-listen:focus-within .sitehdr-drop { display: block; }
  .sitehdr-drop a { display: block; font-family: "IBM Plex Sans", system-ui, sans-serif; font-size: 14.5px; font-weight: 600; color: var(--sr-air, #EDF1F8); text-decoration: none; padding: 9px 11px; border-radius: 8px; white-space: nowrap; text-transform: none; letter-spacing: 0; }
  .sitehdr-drop a:hover { background: var(--sr-step-on-bg, rgba(0, 194, 255, .1)); color: var(--sr-signal, #00C2FF); }
  .sr-search-empty { color: var(--sr-air-dim, #A9B4CC); font-size: 14.5px; padding: 6px 2px 2px; }
  .sr-search-empty p { margin: 6px 0; }
  .sr-chip { font: inherit; font-size: 13.5px; font-weight: 600; color: var(--sr-signal, #00C2FF); background: var(--sr-step-on-bg, rgba(0, 194, 255, .1)); border: 1px solid var(--sr-line, rgba(0, 194, 255, .22)); border-radius: 999px; padding: 5px 13px; margin: 2px 2px; cursor: pointer; }
  .sr-chip:hover { border-color: var(--sr-signal, #00C2FF); }
  @media (max-width: 620px) {
    .srm-inner { padding: 0 16px; }
    .sitehdr-drop { position: static; border: none; box-shadow: none; background: none; padding: 0 0 4px 16px; min-width: 0; }
    .sitehdr-listen:hover .sitehdr-drop, .sitehdr-listen:focus-within .sitehdr-drop { display: block; }
  }
</style>"""

SEARCH_SVG = ('<svg width="15" height="15" viewBox="0 0 24 24" fill="none" '
              'aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.8" '
              'stroke="currentColor" stroke-width="2.2"/><path '
              'd="m20.5 20.5 -4.6-4.6" stroke="currentColor" '
              'stroke-width="2.2" stroke-linecap="round"/></svg>')
TILE_SVG = ('<svg width="27" height="27" viewBox="0 0 24 24" fill="none" '
            'aria-hidden="true"><path d="M7 4.8v14.4c0 .9 1 1.5 1.8 1L20 '
            '13a1.25 1.25 0 0 0 0-2L8.8 3.9C8 3.4 7 4 7 4.8Z" '
            'fill="#0A0F1E"/></svg>')
MOON_SVG = ('<svg width="13" height="13" viewBox="0 0 24 24" fill="none" '
            'aria-hidden="true"><path d="M20.6 14.2A8.5 8.5 0 0 1 9.8 '
            '3.4a.6.6 0 0 0-.8-.8 10.5 10.5 0 1 0 12.4 12.4.6.6 0 0 '
            '0-.8-.8Z" fill="currentColor"/></svg>')
SUN_SVG = ('<svg width="14" height="14" viewBox="0 0 24 24" fill="none" '
           'aria-hidden="true"><circle cx="12" cy="12" r="4.2" '
           'fill="currentColor"/><path d="M12 2.5v2.4M12 19.1v2.4M2.5 '
           '12h2.4M19.1 12h2.4M4.9 4.9l1.7 1.7M17.4 17.4l1.7 1.7M19.1 '
           '4.9l-1.7 1.7M6.6 17.4l-1.7 1.7" stroke="currentColor" '
           'stroke-width="2" stroke-linecap="round"/></svg>')

SCRIPT = """<script>
    /*__DTB_SEARCH_CORE__*/
    (function () {
      var hdr = document.currentScript.previousElementSibling;
      if (!hdr) return;
      var PREFIX = "__PREFIX__";
      var row = hdr.querySelector('.sitehdr-searchrow');
      var toggles = hdr.querySelectorAll('.sitehdr-searchbtn');
      var input = hdr.querySelector('#hdr-search');
      var meta = hdr.querySelector('#hdr-search-meta');
      var resultsBox = hdr.querySelector('#hdr-search-results');
      var index = null, loaded = false, loading = false;
      function esc(s) {
        return String(s == null ? '' : s).replace(/&/g, '&amp;')
          .replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
      }
      function emptyHtml(query, suggestion) {
        var h = '<div class="sr-search-empty"><p>No results for \u201c' + esc(query) + '\u201d. Try fewer words.</p>';
        if (suggestion) h += '<p>Did you mean <button type="button" class="sr-chip" data-dtb-q="' + esc(suggestion) + '">' + esc(suggestion) + '</button>?</p>';
        h += '<p>Popular: ' + DTB_POPULAR.map(function (p) {
          return '<button type="button" class="sr-chip" data-dtb-q="' + esc(p) + '">' + esc(p) + '</button>';
        }).join(' ') + '</p></div>';
        return h;
      }
      function render() {
        var query = (input.value || '').trim();
        if (!query) { resultsBox.innerHTML = ''; meta.textContent = ''; return; }
        if (!loaded) { meta.textContent = 'Search is still loading\u2026'; return; }
        var out = dtbSearch(index, query, 30);
        meta.textContent = out.total === 0 ? '0 results for \u201c' + query + '\u201d'
          : (out.total > out.results.length
              ? 'Showing ' + out.results.length + ' of ' + out.total + ' results'
              : out.total + (out.total === 1 ? ' result' : ' results')) +
            ' for \u201c' + query + '\u201d';
        if (!out.total) { resultsBox.innerHTML = emptyHtml(query, out.suggestion); return; }
        var html = '';
        out.results.forEach(function (item) {
          html += '<a class="pcard" href="' + esc(PREFIX + item.url) + '">' +
            '<span class="pkicker">' + esc(item.type || 'Top Story') + '</span>' +
            '<h3>' + esc(item.title) + '</h3>' +
            '<p>' + esc(item.excerpt) + '</p>' +
            '<span class="meta">' + esc(item.date) + (item.episode ? ' &middot; Episode ' + esc(item.episode) : '') + '</span></a>';
        });
        resultsBox.innerHTML = html;
      }
      resultsBox.addEventListener('click', function (e) {
        var b = e.target.closest ? e.target.closest('[data-dtb-q]') : null;
        if (!b) return;
        input.value = b.getAttribute('data-dtb-q');
        loadIndex(); render(); input.focus();
      });
      function loadIndex() {
        if (loaded || loading) return;
        loading = true;
        fetch(PREFIX + 'search-index.json')
          .then(function (r) { if (!r.ok) throw new Error('index HTTP ' + r.status); return r.json(); })
          .then(function (data) { index = data; loaded = true; loading = false; render(); })
          .catch(function () { loading = false; meta.textContent = 'Search is unavailable right now.'; });
      }
      function setOpen(show) {
        row.hidden = !show;
        toggles.forEach(function (t) {
          t.setAttribute('aria-expanded', show ? 'true' : 'false');
        });
        if (show) { loadIndex(); input.focus(); }
      }
      toggles.forEach(function (t) {
        t.addEventListener('click', function () { setOpen(row.hidden); });
      });
      input.addEventListener('input', function () { loadIndex(); render(); });
      document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && !row.hidden) setOpen(false);
      });
      document.addEventListener('click', function (e) {
        if (!row.hidden && !hdr.contains(e.target)) setOpen(false);
      });
    })();
    </script>"""
SCRIPT = SCRIPT.replace("/*__DTB_SEARCH_CORE__*/",
                        _load_tool("search_core").SEARCH_JS)


# --- Approved nav (Pepe, Dec 21, 2026; preview dtbrief-nav-preview) ---
# Desktop/tablet: six items + dropdowns; mobile: tab row + hamburger.
NAV_ACTIVE = {"latest": "archive", "ai": "briefing", "chips": "briefing",
              "big-tech": "briefing", "business": "briefing",
              "security": "briefing", "breaking": "archive"}

def _a(p, href, label, key, active, cls=""):
    on = (key == active)
    c = (cls + (" sr-active" if on else "")).strip()
    return '<a href="%s%s"%s%s>%s</a>' % (
        p, href, (' class="%s"' % c) if c else "",
        ' aria-current="page"' if on else "", label)

def nav_html(p, active, search_id):
    """Approved Dec 21 nav: desktop row + secondary links + mobile tab
    row + hamburger menu. active: normalized key or None."""
    active = NAV_ACTIVE.get(active, active)
    def dd(label, key, items):
        on = any(k == active for k, _, _ in items) or key == active
        links = "".join(_a(p, h, l, k, active, "dtb-drop-link")
                        for k, l, h in items)
        return ('<span class="dtb-dd"><button type="button" '
                'class="dtb-navitem dtb-dd-btn%s" aria-expanded="false" '
                'aria-haspopup="true">%s <span aria-hidden="true">&#9662;</span>'
                '</button><span class="dtb-drop" hidden>%s</span></span>'
                % (" sr-active" if on else "", label, links))
    desktop = (
        _a(p, "index.html", "Briefing", "briefing", active, "dtb-navitem")
        + _a(p, "shows/", "Shows", "shows", active, "dtb-navitem")
        + dd("Learn", "learn", [("learn", "Learning Center", "learn/"),
                                ("paths", "Learning Paths", "paths/"),
                                ("python", "Python for AI",
                                 "learn/python-ai/"),
                                ("atlas", "60-Second AI Atlas", "atlas/"),
                                ("glossary", "Glossary", "glossary/")])
        + dd("Editor&rsquo;s Take", "takes",
             [("takes", "Editor&rsquo;s Take", "takes/"),
              ("leaders", "The Leaders&rsquo; Desk", "leaders/")])
        + dd("Events", "events", [("ces", "CES 2027", "ces-2027/"),
                                  ("events", "All events", "events/")])
        + _a(p, "newsroom/", "Newsroom", "newsroom", active, "dtb-navitem")
        + '<button class="dtb-navitem sr-searchbtn sitehdr-searchbtn" '
          'type="button" aria-expanded="false" aria-controls="%s" '
          'aria-label="Search">%s</button>' % (search_id, SEARCH_SVG)
        + '<a class="dtb-subscribe" href="%ssubscribe/">Subscribe</a>' % p)
    secondary = (
        _a(p, "archive.html", "Archive", "archive", active)
        + _a(p, "from-the-source/", "From the Source", "source", active)
        + _a(p, "breaking/", "Breaking", "breaking", active))
    tabs = (
        _a(p, "index.html", "Briefing", "briefing", active, "dtb-tab")
        + _a(p, "shows/", "Shows", "shows", active, "dtb-tab")
        + _a(p, "learn/", "Learn", "learn", active, "dtb-tab")
        + _a(p, "takes/", "Takes", "takes", active, "dtb-tab"))
    def group(title, items):
        return ('<div class="dtb-menu-group"><h3>%s</h3>%s</div>'
                % (title, "".join(_a(p, h, l, k, active, "dtb-menu-link")
                                   for k, l, h in items)))
    menu = (
        group("Read", [("source", "From the Source", "from-the-source/"),
                       ("archive", "Archive", "archive.html"),
                       ("leaders", "The Leaders&rsquo; Desk", "leaders/"),
                       ("breaking", "Breaking", "breaking/")])
        + group("Explore", [("events", "Events", "events/"),
                            ("ces", "CES 2027", "ces-2027/"),
                            ("glossary", "Glossary", "glossary/"),
                            ("paths", "Learning Paths", "paths/"),
                            ("python", "Python for AI",
                             "learn/python-ai/"),
                            ("atlas", "60-Second AI Atlas", "atlas/")])
        + group("About", [("newsroom", "Newsroom", "newsroom/"),
                          ("standards", "Standards", "standards.html"),
                          ("ethics", "Editor&rsquo;s Code of Ethics", "ethics.html"),
                          ("advertise", "Advertise", "advertise.html"),
                          ("press", "Press", "press/")])
        + '<div class="dtb-menu-group"><h3>Listen</h3>'
          '<a class="dtb-menu-link" href="%s" target="_blank" rel="noopener">Spotify</a>'
          '<a class="dtb-menu-link" href="%s" target="_blank" rel="noopener">Apple Podcasts</a></div>'
          % (SPOTIFY, APPLE)
        + '<div class="dtb-menu-group dtb-menu-theme"><h3>Theme</h3>'
          '<div class="sr-theme-toggle" role="group" aria-label="Color theme">'
          '<button type="button" data-theme-btn="dark" aria-pressed="true">%sDark</button>'
          '<button type="button" data-theme-btn="light" aria-pressed="false">%sLight</button>'
          '</div></div>' % (MOON_SVG, SUN_SVG)
        + '<a class="dtb-subscribe dtb-menu-sub" href="%ssubscribe/">Subscribe</a>' % p)
    return (
        '<nav class="dtb-nav" aria-label="Site">%s</nav>'
        '      <nav class="dtb-secondary" aria-label="More sections">%s</nav>'
        '      <nav class="dtb-tabrow" aria-label="Main">%s</nav>'
        '      <div class="dtb-menu" id="dtb-menu" hidden>%s</div>'
        % (desktop, secondary, tabs, menu))

def mobile_actions(search_id):
    return ('<span class="dtb-mobile-actions">'
            '<button class="dtb-iconbtn sr-searchbtn sitehdr-searchbtn" '
            'type="button" aria-expanded="false" aria-controls="%s" '
            'aria-label="Search">%s</button>'
            '<button class="dtb-iconbtn dtb-burger" type="button" '
            'aria-expanded="false" aria-controls="dtb-menu" '
            'aria-label="Menu"><span aria-hidden="true">&#9776;</span></button>'
            '</span>' % (search_id, SEARCH_SVG))


MAINNAV = [
    ("main-briefing", "Briefing", "index.html"),
    ("main-shows", "Shows", "shows/"),
    ("main-learn", "Learning Center", "learn/"),
    ("main-takes", "Editor's Take", "takes/"),
    ("main-newsroom", "Newsroom", "newsroom/"),
    ("main-source", "From the Source", "from-the-source/"),
    ("main-leaders", "The Leaders' Desk", "leaders/"),
    ("main-ces", "CES 2027", "ces-2027/"),
    ("main-events", "Events", "events/"),
    ("main-glossary", "Glossary", "glossary/"),
    ("main-archive", "Archive", "archive.html"),
]
PRIMARY_ACTIVE = {"shows": "main-shows", "learn": "main-learn", "glossary": "main-glossary", "events": "main-events",
                  "source": "main-source", "leaders": "main-leaders", "ces": "main-ces",
                  "takes": "main-takes",
                  "latest": "main-archive"}

DEFAULT_META = ("Daily Tech Briefing",
                "Your daily dose of tech news — signal, not noise.")
NEW_META_RE = re.compile(
    r'<div class="sr-mast-date"><strong>(.*?)</strong>'
    r'<span>(.*?)</span></div>', re.S)
OLD_META_RE = re.compile(
    r'<div class="masthead-meta">\s*<strong>(.*?)</strong><br />\s*'
    r'(.*?)\s*</div>', re.S)
MASTHEAD_RE = re.compile(r'    <header class="masthead">.*?</header>\n',
                         re.S)


def extract_meta(html):
    """The page's masthead strong/sub lines, from the new block's date
    slot if present, else from the old .masthead-meta, else the site
    default. Generators swap this text before calling apply_to_html."""
    m = NEW_META_RE.search(html) or OLD_META_RE.search(html)
    if m:
        return m.group(1), m.group(2)
    return DEFAULT_META


def header_block(prefix, active, meta=DEFAULT_META):
    """The full marked header block: the Signal Room masthead (same
    markup family as the homepage's, from tools/build-homepage-v3.py)
    plus the section nav as a secondary mono row. prefix: '' or '../'
    (per page depth); active: a NAV_ITEMS key or None; meta: the
    (strong, sub) lines for the masthead's right-hand slot."""
    p = prefix
    strong, sub = meta
    nav = nav_html(p, active, "sitehdr-searchrow")
    script = SCRIPT.replace("__PREFIX__", p)
    strips = _strips_html(p)
    ces_block = (strips + "\n") if strips else ""
    return f"""{START}
{CSS}
    <header class="sr-masthead">
      <div class="srm-inner">
      <div class="sr-mast-top">
        <a class="sr-brand" href="{p}index.html" aria-label="Daily Tech Briefing home">
          <span class="sr-brand-tile" aria-hidden="true">{TILE_SVG}</span>
          <span>
            <span class="sr-brand-name">DT<span>Brief</span></span>
            <span class="sr-brand-tag">Your daily dose of tech news — signal, not noise.</span>
          </span>
        </a>
        {mobile_actions("sitehdr-searchrow")}
        <div class="sr-mast-right">
          <div class="sr-mast-date"><strong>{strong}</strong><span>{sub}</span></div>
          <div class="sr-theme-toggle" role="group" aria-label="Color theme">
            <button type="button" data-theme-btn="dark" aria-pressed="true">{MOON_SVG}Dark</button>
            <button type="button" data-theme-btn="light" aria-pressed="false">{SUN_SVG}Light</button>
          </div>
        </div>
      </div>
      {nav}
      <div class="sr-searchrow sitehdr-searchrow" id="sitehdr-searchrow" hidden>
        <div class="sr-searchinner">
          <input id="hdr-search" class="sr-searchbox" type="search" placeholder="Search everything &mdash; try &ldquo;packaging&rdquo; or &ldquo;Anthropic&rdquo;" autocomplete="off" aria-label="Search the briefing" />
          <p id="hdr-search-meta" class="sr-searchmeta" aria-live="polite"></p>
          <div id="hdr-search-results" class="sr-search-results"></div>
        </div>
      </div>
      </div>
    </header>
{script}
{ces_block}{END}"""


OLD_NAV_CSS = re.compile(
    r"\n      /\* ---------- Sticky section nav ---------- \*/.*?\n      \}\n",
    re.S)
OLD_NAV_HTML = re.compile(
    r'    <nav class="topnav" aria-label="Sections">.*?</nav>\n', re.S)
BLOCK_RE = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)


def _png_favicon(html):
    """PNG favicon + apple-touch-icon (Dec 14, 2026 Google News fix:
    Google News uses the favicon as the publication logo; SVG alone
    is not enough). Idempotent."""
    if "favicon-512.png" in html:
        return html
    return re.sub(r'(<link rel="icon" type="image/svg\+xml" href="[^"]*favicon\.svg" />)',
                  r'\1\n    <link rel="icon" type="image/png" sizes="512x512" href="/favicon-512.png" />'
                  r'\n    <link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png" />',
                  html, count=1)


def meta_for(html, rel=None):
    """Masthead slot, with leak guards (Dec 22, 2026 Claude audit):
    a dated post always stamps its own publish date (template copies
    carried Dec 11 onto Dec 14-22 posts), and the Newsroom never
    inherits the Learning Center slot from its template page."""
    if rel:
        parts = rel.split(os.sep)
        if parts[0] == "newsroom":
            return ("Newsroom", "How the briefing is made, run by run")
        if parts[0] == "posts":
            m = re.match(r"(\d{4})-(\d{2})-(\d{2})-", parts[-1])
            if m:
                d = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                strong = d.strftime("%A, %B ") + str(d.day) + d.strftime(", %Y")
                return (strong, extract_meta(html)[1])
    return extract_meta(html)


def apply_to_html(html, prefix, active, rel=None):
    html = _png_favicon(html)
    """Return html carrying the new masthead block for (prefix, active).

    Handles all starting states: the new or old marked block already
    present (regenerate in place), the old centered .masthead still
    standing (remove it — the block replaces it, or takes its place),
    the pre-Nov-14 .topnav (remove its CSS + markup, insert after the
    masthead </header>), or none of them (insert fresh). The page's
    masthead strong/sub lines are carried into the new block's date
    slot (see extract_meta)."""
    block = header_block(prefix, active, meta_for(html, rel))
    if START in html:
        new, n = BLOCK_RE.subn(lambda _: block, html, count=1)
        assert n == 1, "topnav block replace failed"
        # The old centered masthead goes away wherever it still stands
        # (it sat directly above the block on pre-fix-pass pages).
        new = MASTHEAD_RE.sub("", new, count=1)
        return new
    if MASTHEAD_RE.search(html):
        new, n = MASTHEAD_RE.subn(lambda _: block + "\n", html, count=1)
        assert n == 1, "masthead replace failed"
        return new
    new = html
    if 'class="topnav"' in new:
        new, n = OLD_NAV_CSS.subn("", new, count=1)
        assert n == 1, "old topnav CSS not found exactly once"
        new, n = OLD_NAV_HTML.subn("", new, count=1)
        assert n == 1, "old topnav markup not found exactly once"
    if "    </header>\n" in new:
        return new.replace("    </header>\n",
                           "    </header>\n" + block + "\n", 1)
    # Standalone pages (es/): insert right after <body...>
    new2, n = re.subn(r"(<body[^>]*>\n)", r"\1" + block.replace("\\", "\\\\") + "\n", new, count=1)
    assert n == 1, "no </header> or <body> anchor"
    return new2


def homepage_cleanup(html):
    """Homepage only: drop the sections pill strip and the mid-page search
    block (both jobs moved into the header) plus the now-dead search.js
    include. Asserts each anchor exists exactly once."""
    new, n = re.subn(
        r'        <h2 class="section-label">Sections</h2>\n'
        r'        <div class="sections-strip">.*?</div>\n', "", html,
        count=1, flags=re.S)
    assert n == 1, "homepage sections strip not found"
    html = new
    new, n = re.subn(
        r'        <h2 class="section-label">Search</h2>\n'
        r'        <input id="site-search".*?'
        r'<div id="search-results" class="search-results"></div>\n', "",
        html, count=1, flags=re.S)
    assert n == 1, "homepage search block not found"
    html = new
    assert html.count('  <script src="search.js" defer></script>\n') == 1, \
        "homepage search.js include not found"
    html = html.replace('  <script src="search.js" defer></script>\n', "", 1)
    return html


DEAD_HOMEPAGE_CSS = re.compile(
    r"\n      \.search-box \{.*?\n      \}\n"
    r"      \.search-box:focus \{[^}]*\}\n"
    r"      \.search-meta \{.*?\n      \}\n"
    r"      \.search-results \{[^}]*\}\n"
    r"      \.search-results \.post-card:last-child \{[^}]*\}\n", re.S)
DEAD_PILL_CSS = re.compile(
    r"\n      \.sections-strip \{[^}]*\}\n"
    r"      \.section-pill \{.*?\n      \}\n"
    r"      \.section-pill:hover \{[^}]*\}\n", re.S)


def homepage_dead_css(html):
    """Homepage only, safe on every run: strip the CSS rules that belonged
    to the removed pill strip and mid-page search block (the masthead
    dateline rules in the same chunk stay — the dateline is still live)."""
    html = DEAD_HOMEPAGE_CSS.sub("", html, count=1)
    html = DEAD_PILL_CSS.sub("", html, count=1)
    return html


def load_topics():
    with open(os.path.join(HERE, "topics.json"), encoding="utf-8") as f:
        return json.load(f)


def active_for(rel, topics):
    parts = rel.split(os.sep)
    if rel == "index.html":
        return None
    if rel == "archive.html":
        return "latest"
    if parts[0] == "posts":
        return topics.get(parts[1])
    if parts[0] == "atlas":
        return "atlas"
    if parts[0] in ("learn", "paths"):
        return "learn"
    if parts[0] == "glossary":
        return "glossary"
    if parts[0] == "breaking":
        return "breaking"
    if parts[0] == "events":
        return "events"
    if parts[0] == "from-the-source":
        return "source"
    if parts[0] == "shows":
        return "shows"
    if parts[0] == "leaders":
        return "leaders"
    if parts[0] == "ces-2027":
        return "ces"
    if parts[0] == "takes":
        return "takes"
    if parts[0] == "sections":
        key = parts[1][:-len(".html")]
        return key if key in dict((k, None) for k, _, _ in NAV_ITEMS) else None
    return None


def targets():
    out = []
    for pat in ["*.html", "breaking/*.html", "es/index.html", "posts/*.html",
                "learn/*.html", "sections/*.html", "events/*.html",
                "takes/*.html", "from-the-source/*.html", "leaders/*.html", "shows/*.html", "ces-2027/*.html",
                "glossary/index.html",
                "newsroom/*.html", "plans/*.html",
                "paths/index.html", "paths/week-*/index.html",
                "paths/agentic-ai/index.html", "learn/python-ai/index.html",
                "atlas/index.html",
                "subscribe/index.html", "press/index.html",
                "system/index.html", "kit/index.html"]:
        out.extend(glob.glob(os.path.join(ROOT, pat)))
    # 404.html is a standalone page (no masthead/nav) — same exclusion as
    # tools/add-footer.py.
    return sorted(set(p for p in out
                      if os.path.basename(p) != "404.html"))


def main():
    topics = load_topics()
    changed, unchanged = [], []
    for path in targets():
        rel = os.path.relpath(path, ROOT)
        if rel == "index.html":
            # The homepage carries its own Signal Room masthead, emitted by
            # tools/build-homepage-v3.py (Dec 4, 2026 fidelity pass) — the
            # shared header does not apply there.
            continue
        depth = len(rel.split(os.sep)) - 1
        prefix = "../" * depth
        html = open(path, encoding="utf-8").read()
        new = apply_to_html(html, prefix, active_for(rel, topics), rel=rel)
        if new != html:
            open(path, "w", encoding="utf-8").write(new)
            changed.append(rel)
        else:
            unchanged.append(rel)
    print("changed:", len(changed))
    for c in changed:
        print("  ", c)
    print("unchanged:", len(unchanged))
    return 0


if __name__ == "__main__":
    sys.exit(main())
