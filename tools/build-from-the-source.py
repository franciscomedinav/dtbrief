#!/usr/bin/env python3
"""Regenerate From the Source v2 (scan first, read second; Pepe Dec 28, 2026).

Short intro, This week's three, company + type filters, feed grouped by
week (older weeks in a collapsed archive), collapsed cards with the
Number and Not said lines up front, stable anchor per entry. Signal Room
colors come from the shared --sr-* variables in /assets/v3.css (dark
#0A0F1E/#101830/#00C2FF/#FFC800; light Apple palette) — no page-local
palette. Data: tools/from-the-source.json; entry type/companies/featured
are optional, type is classified here when absent so the daily refresh
keeps working with the old schema.
"""
import html
import json
import os
import re
from collections import Counter, OrderedDict
from datetime import datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ROOT, "tools", "from-the-source.json")
SHELL_SRC = os.path.join(ROOT, "archive.html")
OUT_DIR = os.path.join(ROOT, "from-the-source")
# Fresh asset token for this page (never fetched before Dec 28, 2026):
# archive.html still references the stale 20261222-2 token.
ASSET_TOKEN = "20261228-2"

TYPES = OrderedDict([
    ("models", "Models"),
    ("products", "Products"),
    ("chips", "Chips & infrastructure"),
    ("money", "Money & deals"),
    ("policy", "Policy & safety"),
])

EXTRA_CSS = """
      article.fs-page { max-width: 920px; }
      .fs-intro { font-size: 19px; line-height: 1.55; color: var(--ink-soft); margin: 0 0 14px; }
      .fs-how { margin: 0 0 30px; color: var(--ink-soft); font-size: 15px; line-height: 1.6; }
      .fs-how summary { cursor: pointer; color: var(--sr-signal, #00C2FF); font-weight: 600; }
      .fs-section-h { font-family: "Sora", sans-serif; font-size: 24px; margin: 34px 0 6px; color: var(--ink); }
      .fs-section-sub { color: var(--ink-faint); margin: 0 0 16px; font-size: 14.5px; }
      .fs-filters { position: sticky; top: 0; z-index: 20; background: var(--paper);
        border-top: 1px solid var(--sr-line, rgba(0,194,255,.22));
        border-bottom: 1px solid var(--sr-line, rgba(0,194,255,.22));
        padding: 12px 0 10px; margin: 26px 0 8px; }
      .fs-filter-row { display: flex; gap: 8px; overflow-x: auto; padding: 3px 2px 8px;
        scrollbar-width: thin; -webkit-overflow-scrolling: touch; }
      .fs-filter-label { font-family: "IBM Plex Mono", monospace; font-size: 11px;
        letter-spacing: .14em; text-transform: uppercase; color: var(--ink-faint);
        align-self: center; flex: none; min-width: 62px; }
      .fs-chip-btn { flex: none; border: 1px solid var(--sr-line, rgba(0,194,255,.22));
        background: var(--sr-panel, #101830); color: var(--ink-soft);
        border-radius: 999px; padding: 7px 13px; font: inherit; font-size: 13.5px;
        font-weight: 600; cursor: pointer; min-height: 36px; }
      .fs-chip-btn:hover { border-color: var(--sr-signal, #00C2FF); color: var(--ink); }
      .fs-chip-btn[aria-pressed="true"] { background: var(--sr-signal, #00C2FF);
        color: var(--sr-on-signal, #0A0F1E); border-color: var(--sr-signal, #00C2FF); }
      .fs-chip-btn .n { opacity: .72; font-weight: 500; }
      .fs-count { font-family: "IBM Plex Mono", monospace; font-size: 12.5px;
        color: var(--ink-faint); margin: 8px 0 0; }
      .fs-week-h { font-family: "IBM Plex Mono", monospace; font-size: 13px;
        letter-spacing: .14em; text-transform: uppercase; color: var(--sr-signal, #00C2FF);
        margin: 30px 0 14px; padding-bottom: 8px;
        border-bottom: 1px solid var(--sr-line-soft, rgba(237,241,248,.09)); }
      .fs-archive > summary { cursor: pointer; font-family: "IBM Plex Mono", monospace;
        font-size: 13px; letter-spacing: .14em; text-transform: uppercase;
        color: var(--sr-signal, #00C2FF); margin: 30px 0 14px; padding-bottom: 8px;
        border-bottom: 1px solid var(--sr-line-soft, rgba(237,241,248,.09)); }
      .fs-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
      .fs-grid.fs-featured { grid-template-columns: repeat(3, 1fr); }
      @media (max-width: 760px) { .fs-grid, .fs-grid.fs-featured { grid-template-columns: 1fr; } }
      .fs-item { border: 1px solid var(--sr-line-soft, rgba(237,241,248,.09));
        border-left: 4px solid var(--sr-signal, #00C2FF);
        background: var(--sr-panel, #101830); border-radius: var(--sr-radius, 14px);
        box-shadow: var(--sr-card-shadow, none); padding: 16px 18px; scroll-margin-top: 130px; }
      .fs-item:target { border-color: var(--sr-volt, #FFC800); }
      .fs-meta { display: flex; flex-wrap: wrap; gap: 6px 10px; align-items: center;
        font-family: "IBM Plex Mono", monospace; font-size: 11px;
        letter-spacing: .12em; text-transform: uppercase; }
      .fs-company { color: var(--sr-signal, #00C2FF); font-weight: 600; }
      .fs-type, .fs-date { color: var(--ink-faint); }
      .fs-anchor { margin-left: auto; color: var(--ink-faint); text-decoration: none; font-weight: 700; }
      .fs-anchor:hover { color: var(--sr-signal, #00C2FF); }
      .fs-item h3 { font-family: "Sora", sans-serif; font-size: 19px; line-height: 1.3;
        margin: 9px 0 12px; color: var(--ink); }
      .fs-line { color: var(--ink-soft); line-height: 1.55; margin: 0 0 9px; font-size: 15px; }
      .fs-line strong { font-family: "IBM Plex Mono", monospace; font-size: 11px;
        letter-spacing: .13em; text-transform: uppercase; color: var(--sr-signal, #00C2FF);
        margin-right: 7px; }
      .fs-line.fs-not { background: var(--sr-hover-tint, rgba(0,194,255,.06));
        border-left: 3px solid var(--sr-volt, #FFC800); border-radius: 0 8px 8px 0;
        padding: 8px 11px; }
      .fs-line.fs-not strong { color: var(--sr-volt-text, #FFC800); }
      .fs-more { margin: 4px 0 10px; }
      .fs-more summary { cursor: pointer; color: var(--sr-signal, #00C2FF);
        font-weight: 600; font-size: 14.5px; padding: 4px 0; }
      .fs-more p { color: var(--ink-soft); line-height: 1.65; margin: 8px 0; font-size: 15px; }
      .fs-links { display: flex; flex-wrap: wrap; gap: 6px 18px; font-size: 14px; margin-top: 10px; }
      .fs-links a { color: var(--sr-signal, #00C2FF); font-weight: 600; text-decoration: none; }
      .fs-links a:hover { text-decoration: underline; }
      .fs-empty { color: var(--ink-soft); padding: 22px 0; }
      .fs-sources { color: var(--ink-faint); font-size: 13.5px; line-height: 1.7; margin-top: 30px; }
      .fs-sources a { color: var(--sr-signal, #00C2FF); text-decoration: none; font-weight: 600; }
      [hidden] { display: none !important; }
"""

FILTER_JS = """
<script>
(function () {
  var company = "all", type = "all";
  var cards = Array.prototype.slice.call(document.querySelectorAll(".fs-feed .fs-item"));
  var groups = Array.prototype.slice.call(document.querySelectorAll(".fs-group"));
  var featured = document.getElementById("fs-featured");
  var count = document.getElementById("fs-count");
  var empty = document.getElementById("fs-empty");
  var archive = document.querySelector(".fs-archive");
  function apply() {
    var shown = 0;
    cards.forEach(function (c) {
      var okC = company === "all" || (" " + c.dataset.companies + " ").indexOf(" " + company + " ") > -1;
      var okT = type === "all" || c.dataset.type === type;
      c.hidden = !(okC && okT);
      if (!c.hidden) shown++;
    });
    groups.forEach(function (g) {
      g.hidden = !g.querySelector(".fs-item:not([hidden])");
    });
    if (archive && (company !== "all" || type !== "all")) archive.open = true;
    if (featured) featured.hidden = (company !== "all" || type !== "all");
    if (empty) empty.hidden = shown > 0;
    if (count) count.textContent = shown + (shown === 1 ? " announcement" : " announcements") +
      (company === "all" && type === "all" ? "" : " match the filter");
  }
  document.querySelectorAll("[data-filter-company]").forEach(function (b) {
    b.addEventListener("click", function () {
      company = b.dataset.filterCompany;
      document.querySelectorAll("[data-filter-company]").forEach(function (x) {
        x.setAttribute("aria-pressed", x === b ? "true" : "false");
      });
      apply();
    });
  });
  document.querySelectorAll("[data-filter-type]").forEach(function (b) {
    b.addEventListener("click", function () {
      type = b.dataset.filterType;
      document.querySelectorAll("[data-filter-type]").forEach(function (x) {
        x.setAttribute("aria-pressed", x === b ? "true" : "false");
      });
      apply();
    });
  });
  function openAnchor() {
    if (!location.hash) return;
    var el = document.getElementById(location.hash.slice(1));
    if (!el) return;
    var d = el.querySelector("details.fs-more");
    if (d) d.open = true;
    var a = el.closest("details.fs-archive");
    if (a) a.open = true;
    el.scrollIntoView();
  }
  window.addEventListener("hashchange", openAnchor);
  openAnchor();
})();
</script>
"""

BAND = """
        <div class="nl-band">
          <div class="nl-h nl-h-sm">The Daily Tech Briefing, in your inbox by 7 AM</div>
          <p class="nl-p">Weekday mornings: the 8&ndash;10 tech stories that matter, explained in plain English in about 4 minutes. Friday at noon: Melody and Ted discuss the week. Free, no spam, unsubscribe anytime.</p>
          <form class="nl-form" data-nl-form><input type="email" name="email" required placeholder="you@example.com" aria-label="Email address"><button type="submit" class="nl-btn">Subscribe</button><p class="nl-msg" role="status" aria-live="polite"></p></form>
          <div class="nl-more"><a href="/subscribe/">See what you get &rarr;</a></div>
        </div>
"""


def _load_topnav():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "set_topnav", os.path.join(ROOT, "tools", "set-topnav.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TOPNAV = _load_topnav()


def esc(s):
    return html.escape(s or "")


def slugify(s):
    s = re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")
    return s[:72].strip("-") or "entry"


def classify(e):
    """Type for entries the daily refresh adds without one."""
    if e.get("type") in TYPES:
        return e["type"]
    t = (e.get("headline", "") + " " + e.get("summary", "")).lower()
    rules = [
        ("chips", r"\bfab\b|nanometer|semiconductor|\bchip|gpu|data center|satellite|quantum computer|memory"),
        ("money", r"\$|billion|revenue|approval to operate|futures|token|acquisition|buy |investment|grant"),
        ("policy", r"congress|regulat|safety|risk|privacy|ban|limit|accounts removed|scam|security|embargo|deadline"),
        ("models", r"\bmodel\b|gpt|claude|gemini|llm|embedding"),
    ]
    for name, pat in rules:
        if re.search(pat, t):
            return name
    return "products"


def companies_of(e):
    cs = e.get("companies") or [e["company"]]
    return [c for c in cs if c]


def first_sentence(s):
    s = (s or "").strip()
    m = re.search(r"(?<=[.!?])\s+(?=[A-Z0-9\"'])", s)
    return s[:m.start() + 1] if m else s


def shell(title, description, url):
    shell_html = open(SHELL_SRC, encoding="utf-8").read()
    marker = '    <div class="wrap">'
    assert marker in shell_html, "wrap marker not found in archive.html shell"
    top = shell_html.split(marker, 1)[0] + marker + "\n"
    swaps = [
        ("Archive — Daily Tech Briefing", title),
        ('content="Every story from every Daily Tech Briefing, newest first — each linked to the original reporting."',
         'content="%s"' % description),
        ('content="https://dtbrief.com/archive.html"', 'content="%s"' % url),
        ('<link rel="canonical" href="https://dtbrief.com/archive.html" />',
         '<link rel="canonical" href="%s" />' % url),
        ("<strong>Archive</strong>", "<strong>From the Source</strong>"),
        ("Every story, newest first", "Company announcements, filtered"),
    ]
    for old, new in swaps:
        assert old in top, "shell anchor missing: %r" % old
        top = top.replace(old, new)
    top = top.replace('href="favicon.svg"', 'href="../favicon.svg"')
    top = re.sub(r"/assets/v3\.(css|js)\?v=[0-9-]+",
                 r"/assets/v3.\1?v=" + ASSET_TOKEN, top)
    top = TOPNAV.apply_to_html(top, "../", "source")
    assert "</style>" in top
    top = top.replace("</style>", EXTRA_CSS + "    </style>", 1)
    fmark = "    <!-- site-footer -->"
    assert fmark in shell_html, "site footer not found in archive.html shell"
    tail = fmark + shell_html.split(fmark, 1)[1]
    tail = re.sub(r'href="(?!https?:|//|#|mailto:)([^"]+)"',
                  r'href="../\1"', tail)
    tail = tail.replace('  <script src="search.js" defer></script>\n', "")
    tail = re.sub(r"/assets/v3\.(css|js)\?v=[0-9-]+",
                  r"/assets/v3.\1?v=" + ASSET_TOKEN, tail)
    return top, tail


def date_label(iso, short=False):
    try:
        d = datetime.strptime(iso, "%Y-%m-%d")
    except ValueError:
        return iso
    return d.strftime("%b %-d") if short else d.strftime("%B %-d, %Y")


def entry_html(e, anchor):
    cs = companies_of(e)
    typ = classify(e)
    src_label = ("SpaceX updates page" if e["source_url"].rstrip("/").endswith("spacex.com/updates")
                 else "Original release")
    links = ['<a href="%s" target="_blank" rel="noopener">%s</a>'
             % (html.escape(e["source_url"], quote=True), src_label)]
    if e.get("briefing_url"):
        m = re.search(r"(\d{4}-\d{2}-\d{2})", e["briefing_url"])
        label = ("Mentioned in the %s briefing" % date_label(m.group(1), short=True)
                 if m else "Mentioned in the briefing")
        links.append('<a href="../%s">%s</a>'
                     % (html.escape(e["briefing_url"], quote=True), label))
    number, not_said = first_sentence(e["key_number"]), first_sentence(e["not_saying"])
    more = ['<p>%s</p>' % esc(e["summary"])]
    if e["key_number"].strip() != number:
        more.append('<p><strong>The number that matters:</strong> %s</p>' % esc(e["key_number"]))
    if e["not_saying"].strip() != not_said:
        more.append('<p><strong>What they\'re not saying:</strong> %s</p>' % esc(e["not_saying"]))
    return (
        '          <article class="fs-item" id="%s" data-companies="%s" data-type="%s">\n'
        '            <div class="fs-meta"><span class="fs-company">%s</span>'
        '<span class="fs-type">%s</span><span class="fs-date">%s</span>'
        '<a class="fs-anchor" href="#%s" aria-label="Link to this announcement">#</a></div>\n'
        '            <h3>%s</h3>\n'
        '            <p class="fs-line"><strong>Number</strong>%s</p>\n'
        '            <p class="fs-line fs-not"><strong>Not said</strong>%s</p>\n'
        '            <details class="fs-more"><summary>Read more</summary>%s</details>\n'
        '            <div class="fs-links">%s</div>\n'
        '          </article>\n'
        % (anchor, esc(" ".join(slugify(c) for c in cs)), typ,
           esc(" + ".join(cs)), esc(TYPES[typ]), esc(date_label(e["date"], short=True)),
           anchor, esc(e["headline"]), esc(number), esc(not_said),
           "".join(more), "".join(links)))


def week_start(iso):
    d = datetime.strptime(iso, "%Y-%m-%d").date()
    return d - timedelta(days=d.weekday())


def index_page(reg):
    title = "From the Source — Daily Tech Briefing"
    desc = ("What the biggest tech companies announced, in their own "
            "newsrooms — filtered for what actually matters, with the "
            "key number and the honest context.")
    top, tail = shell(title, desc, "https://dtbrief.com/from-the-source/")
    entries = sorted(reg.get("entries", []), key=lambda e: e["date"], reverse=True)
    anchors, seen = {}, Counter()
    for e in entries:
        base = "%s-%s-%s" % (e["date"], slugify(e["company"]), slugify(e["headline"])[:44])
        seen[base] += 1
        anchors[id(e)] = base if seen[base] == 1 else "%s-%d" % (base, seen[base])
    company_counts = Counter(c for e in entries for c in companies_of(e))
    type_counts = Counter(classify(e) for e in entries)
    sources = reg.get("sources", [])
    company_order = [s["company"] for s in sources] or sorted(company_counts)

    parts = [top, '      <article class="fs-page">\n']
    parts.append('        <div class="dateline-row"><span class="kicker">From the Source</span></div>\n')
    parts.append('        <h1>Company announcements, <span class="money">filtered.</span></h1>\n')
    parts.append('        <p class="fs-intro">We scan the official newsrooms of %d companies '
                 'that drive tech and keep only what is real — a number, a product, a price '
                 'or policy change. Scan the Number and the Not said; open Read more for the rest.</p>\n'
                 % len(company_order))
    parts.append('        <details class="fs-how"><summary>How we pick</summary>'
                 '<p>Partnership photo-ops and AI-washing do not make the cut. Every entry is '
                 'company-sourced, links to the original release, and carries one honest line '
                 'on what the announcement leaves out. Joint announcements are tagged under '
                 'every company involved.</p></details>\n')
    parts.append('        <div class="byline"><span class="who">Daily Tech Briefing</span>'
                 '<span class="dot" aria-hidden="true"></span>'
                 '<span>%d announcements · updated daily</span></div>\n' % len(entries))

    featured = [e for e in entries if e.get("featured")][:3]
    if len(featured) < 3:
        picked = {id(e) for e in featured}
        seen_cos = {e["company"] for e in featured}
        for e in entries:
            if len(featured) >= 3:
                break
            if id(e) not in picked and e["company"] not in seen_cos:
                featured.append(e); seen_cos.add(e["company"])
    if featured:
        parts.append('        <section id="fs-featured">\n'
                     '          <h2 class="fs-section-h">This week\'s three</h2>\n'
                     '          <p class="fs-section-sub">The announcements that matter most, in 30 seconds.</p>\n'
                     '          <div class="fs-grid fs-featured">\n')
        for e in featured:
            parts.append(entry_html(e, "featured-" + anchors[id(e)]))
        parts.append('          </div>\n        </section>\n')

    parts.append('        <div class="fs-filters" role="group" aria-label="Filter announcements">\n')
    parts.append('          <div class="fs-filter-row"><span class="fs-filter-label">Company</span>'
                 '<button class="fs-chip-btn" data-filter-company="all" aria-pressed="true">All '
                 '<span class="n">%d</span></button>' % len(entries))
    for c in company_order:
        parts.append('<button class="fs-chip-btn" data-filter-company="%s" aria-pressed="false">%s '
                     '<span class="n">%d</span></button>'
                     % (slugify(c), esc(c), company_counts.get(c, 0)))
    parts.append('</div>\n          <div class="fs-filter-row"><span class="fs-filter-label">Type</span>'
                 '<button class="fs-chip-btn" data-filter-type="all" aria-pressed="true">All types</button>')
    for key, label in TYPES.items():
        parts.append('<button class="fs-chip-btn" data-filter-type="%s" aria-pressed="false">%s '
                     '<span class="n">%d</span></button>' % (key, esc(label), type_counts.get(key, 0)))
    parts.append('</div>\n          <p class="fs-count" id="fs-count" role="status" aria-live="polite">'
                 '%d announcements</p>\n        </div>\n' % len(entries))

    weeks = OrderedDict()
    for e in entries:
        weeks.setdefault(week_start(e["date"]), []).append(e)
    parts.append('        <div class="fs-feed">\n')
    for i, (ws, items) in enumerate(weeks.items()):
        label = "Week of %s" % ws.strftime("%b %-d")
        if i < 3:
            parts.append('        <section class="fs-group">\n'
                         '          <h2 class="fs-week-h">%s</h2>\n'
                         '          <div class="fs-grid">\n' % label)
            for e in items:
                parts.append(entry_html(e, anchors[id(e)]))
            parts.append('          </div>\n        </section>\n')
        else:
            if i == 3:
                parts.append('        <details class="fs-archive">\n'
                             '          <summary>Archive — older weeks</summary>\n')
            parts.append('          <section class="fs-group">\n'
                         '            <h2 class="fs-week-h">%s</h2>\n'
                         '            <div class="fs-grid">\n' % label)
            for e in items:
                parts.append(entry_html(e, anchors[id(e)]))
            parts.append('            </div>\n          </section>\n')
    if len(weeks) > 3:
        parts.append('        </details>\n')
    parts.append('        <p class="fs-empty" id="fs-empty" hidden>Nothing matches that filter yet.</p>\n')
    parts.append('        </div>\n')

    if sources:
        links = " · ".join(
            '<a href="%s" target="_blank" rel="noopener">%s</a>'
            % (html.escape(s["newsroom_url"], quote=True), esc(s["company"]))
            for s in sources)
        parts.append('        <p class="fs-sources">Newsrooms we scan: ' + links + '</p>\n')
    parts.append(BAND)
    parts.append('      </article>\n    </div>\n')
    parts.append(FILTER_JS)
    parts.append(tail)
    page = "".join(parts)
    assert "cloudflareinsights" in page, "analytics beacon missing"
    assert "from-the-source/" in page, "nav link missing"
    assert ASSET_TOKEN in page, "asset token missing"
    return page


def main():
    with open(REGISTRY, encoding="utf-8") as f:
        reg = json.load(f)
    os.makedirs(OUT_DIR, exist_ok=True)
    page = index_page(reg)
    out = os.path.join(OUT_DIR, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print("from-the-source/index.html:", len(reg.get("entries", [])),
          "entries,", len(page), "bytes, token", ASSET_TOKEN)


if __name__ == "__main__":
    main()
