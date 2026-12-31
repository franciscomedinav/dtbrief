#!/usr/bin/env python3
"""404 page (approved Dec 30, 2026, live same day): Standards layout shell
taken verbatim from standards.html, then EVERY relative href/src rewritten
root-absolute and header-search PREFIX set to "/" so the page works when
GitHub Pages serves it at deep addresses (e.g. /learn/test123). Real search
box + latest three Briefing stories load client-side from the absolute
search-index.json, both degrading gracefully. noindex kept. Idempotent."""
import pathlib, re

ROOT = pathlib.Path.home() / "workspace/dtbrief-blog"
OUT = ROOT / "404.html"
s = (ROOT / "standards.html").read_text()

s = s.replace("<title>Standards — Daily Tech Briefing</title>",
              "<title>Page not found — Daily Tech Briefing</title>")
s = s.replace('content="Standards — Daily Tech Briefing"',
              'content="Page not found — Daily Tech Briefing"')
s = s.replace('<meta property="og:url" content="https://dtbrief.com/standards.html" />',
              '<meta property="og:url" content="https://dtbrief.com/404.html" />')
s = s.replace('<link rel="canonical" href="https://dtbrief.com/standards.html" />',
              '<link rel="canonical" href="https://dtbrief.com/404.html" />\n'
              '    <meta name="robots" content="noindex" />')
desc = ("That page isn't here — Daily Tech Briefing. Head back to today's "
        "briefing, search the site, or browse the archive and Learning Center.")
s = re.sub(r'(<meta name="description" content=")[^"]*(")',
           lambda m: m.group(1) + desc + m.group(2), s)
s = re.sub(r'(<meta property="og:description" content=")[^"]*(")',
           lambda m: m.group(1) + desc + m.group(2), s)

CONTENT = """<!-- notfound-content -->
<div class="std">
  <div class="std-head">
    <p class="std-brandline">Daily Tech Briefing <span class="dot">&#9679;</span> dtbrief.com</p>
    <h1>That page isn&rsquo;t here.</h1>
    <p class="std-lede">It may have moved, or the link may be wrong. The briefing, meanwhile, is right where it always is.</p>
    <p style="margin:22px 0 6px"><a class="std-btn" href="/">Read today&rsquo;s briefing</a></p>
  </div>

  <section id="search">
    <div class="std-sec-head"><span class="std-sec-num">01</span><h2>Search the site</h2></div>
    <style>
      .nf-search { background: var(--panel); border: 1px solid var(--line-soft); border-radius: 18px; padding: 24px; margin: 24px 0 8px; }
      .nf-search label { display: block; font-family: "IBM Plex Mono", monospace; font-size: 12px; font-weight: 600; letter-spacing: .1em; text-transform: uppercase; color: var(--ink-3); margin: 0 0 7px; }
      .nf-search input[type="search"] { width: 100%; font: inherit; color: var(--ink); background: var(--bg-raise); border: 1px solid var(--line); border-radius: 12px; padding: 12px 14px; }
      .nf-msg { color: var(--ink-2); margin: 14px 0 0; }
      .nf-results { list-style: none; margin: 14px 0 0; padding: 0; }
      .nf-results li { border-top: 1px solid var(--line-soft); padding: 12px 0; }
      .nf-results a { font-weight: 700; }
      .nf-meta { display: block; font-family: "IBM Plex Mono", monospace; font-size: 12px; color: var(--ink-3); margin-top: 3px; }
      .nf-excerpt { display: block; color: var(--ink-2); font-size: 15px; margin-top: 3px; }
      .nf-links { display: flex; flex-wrap: wrap; gap: 10px; margin: 26px 0 0; padding: 0; list-style: none; }
      .nf-links a { font-family: "IBM Plex Mono", monospace; font-size: 14px; font-weight: 600; color: var(--ink); background: var(--panel); border: 1px solid var(--line); border-radius: 999px; padding: 11px 20px; }
      .nf-links a:hover { border-color: var(--accent); color: var(--accent); text-decoration: none; }
    </style>
    <div class="nf-search">
      <label for="nf-q">Search briefings, lessons and more</label>
      <input type="search" id="nf-q" placeholder="Try &ldquo;model weights&rdquo; or &ldquo;CES&rdquo;" autocomplete="off" />
      <p class="nf-msg" id="nf-msg" role="status" aria-live="polite"></p>
      <ul class="nf-results" id="nf-results"></ul>
    </div>
    <ul class="nf-links">
      <li><a href="/archive.html">Archive</a></li>
      <li><a href="/learn/">Learning Center</a></li>
      <li><a href="/breaking/">Breaking News</a></li>
      <li><a href="/contact.html#suggest">Report a broken link</a></li>
    </ul>
  </section>

  <section id="latest" hidden>
    <div class="std-sec-head"><span class="std-sec-num">02</span><h2>Latest briefings</h2></div>
    <ul class="nf-results" id="nf-latest"></ul>
  </section>

  <div class="std-foot"><span><span class="nm">Page not found</span> &middot; Daily Tech Briefing</span><span>editor@dtbrief.com</span></div>
</div>
<script>
(function () {
  var INDEX_URL = 'https://dtbrief.com/search-index.json';
  var q = document.getElementById('nf-q');
  var msg = document.getElementById('nf-msg');
  var results = document.getElementById('nf-results');
  var latestSection = document.getElementById('latest');
  var latestList = document.getElementById('nf-latest');
  var index = null, loadFailed = false;

  function esc(t) {
    return String(t == null ? '' : t).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function absUrl(u) {
    u = String(u || '');
    if (/^https?:\\/\\//i.test(u)) return u;
    return '/' + u.replace(/^\\/+/, '');
  }
  function itemHtml(item) {
    var meta = [item.type, item.date].filter(Boolean).join(' \\u00b7 ');
    return '<li><a href="' + esc(absUrl(item.url)) + '">' + esc(item.title) + '</a>' +
      (meta ? '<span class="nf-meta">' + esc(meta) + '</span>' : '') +
      (item.excerpt ? '<span class="nf-excerpt">' + esc(item.excerpt) + '</span>' : '') +
      '</li>';
  }
  function renderLatest() {
    if (!index) return;
    var briefings = index.filter(function (i) { return i && i.type === 'Briefing' && i.url && i.title; }).slice(0, 3);
    if (!briefings.length) return;
    latestList.innerHTML = briefings.map(itemHtml).join('');
    latestSection.hidden = false;
  }
  function runSearch() {
    var term = q.value.trim().toLowerCase();
    results.innerHTML = '';
    if (!term) { msg.textContent = ''; return; }
    if (loadFailed) { msg.textContent = 'Search is unavailable right now. Try the Archive or Learning Center above.'; return; }
    if (!index) { msg.textContent = 'Loading search\\u2026'; return; }
    var hits = index.filter(function (i) {
      if (!i || !i.url || !i.title) return false;
      var hay = [i.title, i.excerpt, i.date, i.type].join(' ').toLowerCase();
      return term.split(/\\s+/).every(function (w) { return hay.indexOf(w) !== -1; });
    }).slice(0, 8);
    msg.textContent = hits.length ? hits.length + (hits.length === 1 ? ' result' : ' results') : 'Nothing matched \\u201c' + q.value.trim() + '\\u201d. Try fewer words.';
    results.innerHTML = hits.map(itemHtml).join('');
  }
  fetch(INDEX_URL).then(function (r) {
    if (!r.ok) throw new Error('index');
    return r.json();
  }).then(function (data) {
    index = Array.isArray(data) ? data : [];
    renderLatest();
    runSearch();
  }).catch(function () {
    loadFailed = true;
    if (q.value.trim()) runSearch();
  });
  q.addEventListener('input', runSearch);
})();
</script>
<!-- /notfound-content -->"""

s = re.sub(r"<!-- standards-content -->.*?<!-- /standards-content -->",
           lambda m: CONTENT, s, flags=re.S)

s = s.replace("Melody and Ted discuss the week.",
              "Melody and Ted (both AI voices) discuss the week.")
s = s.replace("</article>\n    </div>\n\n    <!-- site-footer -->",
              "</article>\n\n    <!-- site-footer -->", 1)

# Deep-address safety: header search must fetch from root, and every
# relative href/src (nav, CES strip, footer, favicon) becomes root-absolute.
s = s.replace('var PREFIX = "";', 'var PREFIX = "/";')
s = re.sub(r'\b(href|src)="(?![a-z][a-z0-9+.-]*:|//|/|#)([^"]+)"',
           r'\1="/\2"', s)

OUT.write_text(s)
print("404.html", len(s))
