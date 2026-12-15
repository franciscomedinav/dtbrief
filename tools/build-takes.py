#!/usr/bin/env python3
"""Regenerate "The Editor's Take" section (dtbrief.com/takes/) from
tools/takes.json (Pepe, Dec 5, 2026).

Format: a notable letter, essay or report — and the editor's answer to
it, in the editor's own first-person voice. Pages inherit the
archive.html shell — the same inherit-the-shell pattern build-events.py
uses — with local links rewritten one level up (../) because the pages
live in takes/. The homepage module is NOT built here:
build-homepage-v3.py reads tools/takes.json directly and surfaces the
newest take, so the daily homepage rebuild keeps it automatically.

Registry format: see the "note" field in tools/takes.json. Body
paragraphs are plain text; bare URLs are linkified on render.
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ROOT, "tools", "takes.json")
SHELL_SRC = os.path.join(ROOT, "archive.html")
OUT_DIR = os.path.join(ROOT, "takes")


def _load_topnav():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "set_topnav", os.path.join(ROOT, "tools", "set-topnav.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TOPNAV = _load_topnav()

EXTRA_CSS = """
      .tk-item {
        border: 1px solid var(--rule);
        border-left: 4px solid #0090C8;
        background: var(--card);
        border-radius: 14px;
        padding: 18px 20px;
        margin: 0 0 16px;
      }
      .tk-meta {
        display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: center;
        font-family: "IBM Plex Mono", monospace;
        font-size: 11px; letter-spacing: .14em; text-transform: uppercase;
      }
      .tk-kicker { color: #0090C8; font-weight: 600; }
      .tk-date { color: var(--ink-faint); }
      .tk-item h2 {
        font-family: "Sora", sans-serif; font-size: 24px;
        line-height: 1.25; margin: 10px 0 8px;
      }
      .tk-item h2 a { color: var(--ink); text-decoration: none; }
      .tk-item h2 a:hover { text-decoration: underline; }
      .tk-item p { color: var(--ink-soft); line-height: 1.6; margin: 0 0 12px; }
      .tk-links { display: flex; flex-wrap: wrap; gap: 6px 18px; font-size: 14px; }
      .tk-links a { color: var(--accent); font-weight: 600; text-decoration: none; }
      .tk-doc {
        border: 1px solid var(--rule);
        border-left: 4px solid #0090C8;
        background: var(--card);
        border-radius: 14px;
        padding: 18px 20px;
        margin: 0 0 22px;
      }
      .tk-doc-label {
        font-family: "IBM Plex Mono", monospace;
        font-size: 11px; letter-spacing: .14em; text-transform: uppercase;
        color: #0090C8; font-weight: 600;
      }
      .tk-doc h2 {
        font-family: "Sora", sans-serif; font-size: 20px;
        line-height: 1.3; margin: 8px 0 4px;
      }
      .tk-doc-kind { color: var(--ink-faint); font-size: 13.5px; margin: 0 0 10px; }
      .tk-doc p { color: var(--ink-soft); line-height: 1.6; margin: 0 0 10px; }
      .tk-doc p:last-child { margin-bottom: 0; }
      .tk-doc a { color: var(--accent); font-weight: 600; text-decoration: none; }
      .tk-body p { color: var(--ink-soft); line-height: 1.7; margin: 0 0 14px; font-size: 16.5px; }
      .tk-body a { color: var(--accent); }
      .tk-discuss {
        border-top: 1px solid var(--rule); padding-top: 16px; margin-top: 24px;
        color: var(--ink-soft); line-height: 1.6;
      }
      .tk-discuss a { color: var(--accent); font-weight: 600; text-decoration: none; }
      .tk-opinion { font-size: 13px; color: var(--ink-faint); margin-top: 14px; line-height: 1.55; }
      .tk-opinion a { color: var(--accent); text-decoration: none; }
"""

BAND = """
        <div class="nl-band">
          <div class="nl-h nl-h-sm">The Daily Tech Briefing, in your inbox by 7 AM</div>
          <p class="nl-p">Weekday mornings: the 8&ndash;10 tech stories that matter, explained in plain English in about 4 minutes. Friday at noon: Melody and Ted discuss the week. Free, no spam, unsubscribe anytime.</p>
          <form class="nl-form" data-nl-form><input type="email" name="email" required placeholder="you@example.com" aria-label="Email address"><button type="submit" class="nl-btn">Subscribe</button><p class="nl-msg" role="status" aria-live="polite"></p></form>
          <div class="nl-more"><a href="/subscribe/">See what you get &rarr;</a></div>
        </div>
"""

URL_RE = re.compile(r"(https?://[^\s<]+)")


def esc(s):
    return html.escape(s or "")


def rich(s):
    """Escape a plain-text paragraph, linkifying bare URLs."""
    out = URL_RE.sub(
        lambda m: '<a href="%s" target="_blank" rel="noopener">%s</a>'
                  % (html.escape(m.group(1), quote=True), esc(m.group(1))),
        esc(s))
    return out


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
        ("<strong>Archive</strong>", "<strong>The Editor's Take</strong>"),
        ("Every story, newest first", "Opinion — one document, and my answer to it"),
    ]
    for old, new in swaps:
        assert old in top, "shell anchor missing: %r" % old
        top = top.replace(old, new)
    for old, new in (('href="favicon.svg"', 'href="../favicon.svg"'),):
        assert old in top, "shell anchor missing: %s" % old
        top = top.replace(old, new)
    top = TOPNAV.apply_to_html(top, "../", "takes")
    assert "</style>" in top
    top = top.replace("</style>", EXTRA_CSS + "    </style>", 1)
    fmark = "    <!-- site-footer -->"
    assert fmark in shell_html, "site footer not found in archive.html shell"
    tail = fmark + shell_html.split(fmark, 1)[1]
    tail = re.sub(r'href="(?!https?:|//|#|mailto:)([^"]+)"',
                  r'href="../\1"', tail)
    tail = tail.replace('  <script src="search.js" defer></script>\n', "")
    return top, tail


def index_page(takes):
    title = "The Editor's Take — Daily Tech Briefing"
    desc = ("A notable letter, essay or report — and the editor's answer "
            "to it. Opinion from the editor of the Daily Tech Briefing.")
    top, tail = shell(title, desc, "https://dtbrief.com/takes/")
    parts = [top]
    parts.append('      <article>\n')
    parts.append('        <div class="dateline-row">\n'
                 '          <span class="kicker" style="color:#0090C8;">The Editor&rsquo;s Take</span>\n'
                 '        </div>\n')
    parts.append('        <h1>The Editor&rsquo;s <span class="money">Take.</span></h1>\n')
    parts.append('        <p class="deck">A notable letter, essay or report '
                 '&mdash; and the editor&rsquo;s answer to it. Not a summary: '
                 'an argument, in the first person, with the document linked '
                 'so you can read it yourself.</p>\n')
    n = len(takes)
    parts.append('        <div class="byline">\n'
                 '          <span class="who">Francisco Medina, Editor</span>\n'
                 '          <span class="dot" aria-hidden="true"></span>\n'
                 '          <span>%d %s so far</span>\n'
                 '        </div>\n' % (n, "take" if n == 1 else "takes"))
    for tk in takes:
        doc = tk["document"]
        parts.append(
            '        <section class="tk-item">\n'
            '          <div class="tk-meta"><span class="tk-kicker">The document &middot; %s</span>'
            '<span class="tk-date">%s</span></div>\n'
            '          <h2><a href="%s.html">%s</a></h2>\n'
            '          <p>%s</p>\n'
            '          <div class="tk-links"><a href="%s.html">Read the take</a></div>\n'
            '        </section>\n'
            % (esc(doc["author"]), esc(tk["date_label"]), tk["slug"],
               esc(tk["headline"]), esc(tk["dek"]), tk["slug"]))
    parts.append(BAND)
    parts.append('      </article>\n    </div>\n\n')
    parts.append(tail)
    page = "".join(parts)
    assert "cloudflareinsights" in page, "analytics beacon missing"
    return page


AUTHOR = {"@type": "Person", "name": "Francisco Medina",
          "jobTitle": "Editor, Daily Tech Briefing",
          "url": "https://dtbrief.com/newsroom/"}
PUBLISHER = {"@type": "Organization", "name": "Daily Tech Briefing",
             "url": "https://dtbrief.com/",
             "logo": {"@type": "ImageObject",
                      "url": "https://dtbrief.com/assets/logo-512.png",
                      "width": 512, "height": 512}}


def take_page(tk):
    title = "%s — The Editor's Take" % tk["headline"]
    desc = esc(tk["dek"])
    url = "https://dtbrief.com/takes/%s.html" % tk["slug"]
    top, tail = shell(title, desc, url)
    # Per-article share image + Person author schema (Dec 12, 2026).
    # The image itself is made by tools/make-og-image.py and uploaded
    # as a binary (GitHub web UI); the index keeps the generic card.
    og_image = "https://dtbrief.com/assets/og/%s.jpg" % tk["slug"]
    for tag in ('<meta property="og:image" content="[^"]*" />',
                '<meta name="twitter:image" content="[^"]*" />'):
        top, n = re.subn(tag, lambda m: m.group(0).split('content="')[0]
                         + 'content="%s" />' % og_image, top, count=1)
        assert n == 1, "share-image tag missing in takes shell"
    schema = {"@context": "https://schema.org", "@type": "NewsArticle",
              "headline": tk["headline"], "description": tk["dek"],
              "datePublished": tk["date"], "dateModified": tk["date"],
              "author": AUTHOR, "publisher": PUBLISHER,
              "image": og_image, "mainEntityOfPage": url}
    block = ('\n    <script type="application/ld+json">\n    '
             + json.dumps(schema, ensure_ascii=False,
                          separators=(",", ":"))
             + '\n    </script>')
    anchor = re.search(r'[ ]*<link rel="canonical"[^>]*/>', top)
    assert anchor, "canonical anchor missing in takes shell"
    top = top[: anchor.end()] + block + top[anchor.end():]
    doc = tk["document"]
    parts = [top]
    parts.append('      <article class="tk-body">\n')
    parts.append('        <div class="dateline-row">\n'
                 '          <span class="kicker" style="color:#0090C8;">The Editor&rsquo;s Take</span>\n'
                 '        </div>\n')
    parts.append('        <h1>%s</h1>\n' % esc(tk["headline"]))
    parts.append('        <p class="deck">%s</p>\n' % esc(tk["dek"]))
    parts.append('        <div class="byline">\n'
                 '          <span class="who">By Francisco Medina, Editor</span>\n'
                 '          <span class="dot" aria-hidden="true"></span>\n'
                 '          <span>%s</span>\n'
                 '          <span class="dot" aria-hidden="true"></span>\n'
                 '          <span>Opinion</span>\n'
                 '        </div>\n' % esc(tk["date_label"]))
    parts.append('        <aside class="tk-doc">\n')
    parts.append('          <div class="tk-doc-label">The document</div>\n')
    parts.append('          <h2>%s &mdash; &ldquo;%s&rdquo;</h2>\n'
                 % (esc(doc["author"]), esc(doc["title"])))
    parts.append('          <p class="tk-doc-kind">%s</p>\n' % esc(doc["kind"]))
    parts.append('          <p>%s</p>\n' % esc(doc["summary"]))
    parts.append('          <p><a href="%s" target="_blank" rel="noopener">'
                 'Read the document &rarr;</a></p>\n'
                 % html.escape(doc["url"], quote=True))
    parts.append('        </aside>\n')
    for para in tk["body"]:
        parts.append('        <p>%s</p>\n' % rich(para))
    if tk.get("linkedin_url"):
        parts.append('        <p class="tk-discuss">This one started a long '
                     'thread. <a href="%s" target="_blank" rel="noopener">'
                     'Join the discussion on LinkedIn &rarr;</a></p>\n'
                     % html.escape(tk["linkedin_url"], quote=True))
    parts.append('        <p class="tk-opinion">Opinion &mdash; The '
                 'Editor&rsquo;s Take is the editor&rsquo;s own view. The '
                 'briefing&rsquo;s news coverage follows our '
                 '<a href="../standards.html">editorial standards</a>. '
                 '<a href="index.html">All Editor&rsquo;s Takes</a></p>\n')
    parts.append(BAND)
    parts.append('      </article>\n    </div>\n\n')
    parts.append(tail)
    page = "".join(parts)
    assert "cloudflareinsights" in page, "analytics beacon missing"
    return page


def _add_byline(path):
    """Visible byline + author box (Pepe approved Dec 12, 2026).

    Delegates to tools/add-byline.py so the markup lives in one place.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "add_byline", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   "add-byline.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    print("byline: %s" % mod.process(path))


def _add_breadcrumbs(path):
    """BreadcrumbList JSON-LD (Pepe approved Dec 12, 2026).

    Delegates to tools/add-breadcrumbs.py so the markup lives in one
    place.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "add_breadcrumbs", os.path.join(ROOT, "tools",
                                        "add-breadcrumbs.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    print("breadcrumbs: %s" % mod.process(path))


def main():
    data = json.load(open(REGISTRY, encoding="utf-8"))
    takes = sorted(data["takes"], key=lambda t: t["date"], reverse=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    page = index_page(takes)
    open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8").write(page)
    print("takes/index.html written: %d takes, %d bytes" % (len(takes), len(page)))
    for tk in takes:
        p = take_page(tk)
        out = os.path.join(OUT_DIR, tk["slug"] + ".html")
        open(out, "w", encoding="utf-8").write(p)
        _add_byline(out)
        _add_breadcrumbs(out)
        print("takes/%s.html written: %d bytes" % (tk["slug"], len(p)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
