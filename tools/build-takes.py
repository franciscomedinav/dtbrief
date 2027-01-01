#!/usr/bin/env python3
"""Regenerate "The Editor's Take" section (dtbrief.com/takes/) from
tools/takes.json (Pepe, Dec 5, 2026).

Format: a notable letter, essay or report — and the editor's answer to
it, in the editor's own first-person voice. Pages inherit the
archive.html shell — the same inherit-the-shell pattern build-events.py
uses — with local links rewritten one level up (../) because the pages
live in takes/. Homepage guard (V16, Dec 28, 2026): after writing the takes, this
builder rebuilds the homepage from the latest per-day homepage JSON
so a newly published take surfaces on the front page immediately —
the Dec 28 take initially lagged the homepage. Pass --no-homepage
to skip (e.g. when the caller rebuilds the homepage itself).

Registry format: see the "note" field in tools/takes.json. Body
paragraphs are plain text; bare URLs are linkified on render.
"""
import html
import json
import os
import re
import glob
import subprocess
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

      /* Editor's Take column v2 = preview takes-organized (Pepe, Dec 28, 2026):
         a column by a person. Signal Room --sr-* exact, DTBrief fonts:
         Sora headlines, IBM Plex Sans body, IBM Plex Mono kickers. */
      article.tk-page{max-width:960px;margin:0 auto;padding:0 0 64px;
        font-family:"IBM Plex Sans",system-ui,sans-serif;line-height:1.5;color:var(--sr-air)}
      .tk-page :focus-visible{outline:3px solid var(--sr-signal);outline-offset:2px;border-radius:8px}
      .tk-intro{padding:30px 0 6px}
      .tk-kick{font-family:"IBM Plex Mono",monospace;font-size:12px;letter-spacing:.14em;
        text-transform:uppercase;color:var(--sr-signal);display:flex;align-items:center;gap:8px}
      .tk-kick::before{content:"";width:8px;height:8px;border-radius:50%;background:var(--sr-signal);
        box-shadow:0 0 0 4px var(--sr-step-on-bg)}
      .tk-page h1{font-family:"Sora",sans-serif;font-weight:800;font-size:clamp(32px,5.4vw,46px);
        line-height:1.06;letter-spacing:-.02em;margin:10px 0;color:var(--sr-air)}
      .tk-page h1 .tk-blue{color:var(--sr-signal)}
      .tk-lede{color:var(--sr-air-dim);font-size:16.5px;max-width:64ch;margin:0}
      .tk-who{display:flex;gap:18px;align-items:center;background:var(--sr-panel);
        border:1px solid var(--sr-line);border-radius:14px;padding:20px 22px;margin-top:24px}
      .tk-who img{width:88px;height:88px;border-radius:50%;object-fit:cover;flex:none;
        border:2px solid var(--sr-signal)}
      .tk-who-name{font-family:"Sora",sans-serif;font-weight:700;font-size:19px;color:var(--sr-air)}
      .tk-who-role{font-family:"IBM Plex Mono",monospace;font-size:11px;letter-spacing:.14em;
        text-transform:uppercase;color:var(--sr-signal);margin:2px 0 8px}
      .tk-who p{color:var(--sr-air-dim);font-size:15px;margin:0;max-width:62ch}
      .tk-sec{margin-top:36px}
      .tk-sec-head{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 14px;margin:0 2px 12px}
      .tk-sec-head h2{font-family:"Sora",sans-serif;font-size:21px;text-transform:none;
        letter-spacing:-.01em;margin:0;color:var(--sr-air)}
      .tk-sec-head span{color:var(--sr-air-dim);font-size:14px}
      .tk-feature{background:var(--sr-panel);border:1px solid var(--sr-line);
        border-top:4px solid var(--sr-signal);border-radius:14px;padding:24px 26px}
      .tk-respond{font-family:"IBM Plex Mono",monospace;font-size:11.5px;letter-spacing:.1em;
        text-transform:uppercase;color:var(--sr-air-faint)}
      .tk-respond b{color:var(--sr-signal);font-weight:600}
      .tk-feature h3{font-family:"Sora",sans-serif;font-weight:800;font-size:clamp(24px,3.6vw,32px);
        line-height:1.18;letter-spacing:-.015em;margin:12px 0 10px}
      .tk-feature h3 a{color:var(--sr-air);text-decoration:none}
      .tk-feature h3 a:hover{color:var(--sr-signal)}
      .tk-position{font-size:18px;font-weight:700;color:var(--sr-air);margin:0 0 10px;max-width:58ch}
      .tk-position .tk-mine{color:var(--sr-volt-text)}
      .tk-dek{color:var(--sr-air-dim);font-size:15.5px;margin:0 0 18px;max-width:68ch}
      .tk-actions{display:flex;flex-wrap:wrap;gap:10px;align-items:center}
      .tk-btn{display:inline-flex;align-items:center;min-height:46px;padding:0 20px;border-radius:99px;
        background:var(--sr-signal);color:var(--sr-on-signal);font-weight:700;font-size:14.5px;
        text-decoration:none;border:1px solid transparent}
      .tk-btn:hover{filter:brightness(1.08)}
      .tk-link{color:var(--sr-signal);font-weight:600;font-size:14.5px;text-decoration:none;padding:8px 4px}
      .tk-link:hover{text-decoration:underline}
      .tk-rows{background:var(--sr-panel);border:1px solid var(--sr-line);border-radius:14px;overflow:hidden}
      .tk-row{padding:18px 22px}
      .tk-row+.tk-row{border-top:1px solid var(--sr-line-soft)}
      .tk-row h3{font-family:"Sora",sans-serif;font-size:19px;line-height:1.3;letter-spacing:-.01em;margin:8px 0 6px}
      .tk-row h3 a{color:var(--sr-air);text-decoration:none}
      .tk-row h3 a:hover{color:var(--sr-signal)}
      .tk-row .tk-position{font-size:15.5px;font-weight:600;margin:0 0 10px}
      .tk-row-links{display:flex;flex-wrap:wrap;gap:4px 16px}
      .tk-follow{background:var(--sr-panel);border:1px solid var(--sr-line);border-radius:14px;
        padding:22px 26px;display:flex;flex-wrap:wrap;gap:14px 24px;align-items:center;justify-content:space-between}
      .tk-follow h3{font-family:"Sora",sans-serif;font-size:19px;margin:0 0 6px;color:var(--sr-air)}
      .tk-follow p{color:var(--sr-air-dim);font-size:15px;margin:0;max-width:58ch}
      .tk-foot{margin-top:36px;border-top:1px solid var(--sr-line-soft);padding-top:16px;
        color:var(--sr-air-faint);font-size:13px}
      @media (max-width:640px){
        article.tk-page{padding:0 0 56px}
        .tk-who{flex-direction:column;align-items:flex-start;padding:18px}
        .tk-feature{padding:20px 18px}.tk-row{padding:16px 18px}.tk-follow{padding:18px}
      }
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
    top = re.sub(r"/assets/v3\.(css|js)\?v=[^\"']+",
                 r"/assets/v3.\1?v=20261231-10", top)
    assert "</style>" in top
    top = top.replace("</style>", EXTRA_CSS + "    </style>", 1)
    fmark = "    <!-- site-footer -->"
    assert fmark in shell_html, "site footer not found in archive.html shell"
    tail = fmark + shell_html.split(fmark, 1)[1]
    tail = re.sub(r'href="(?!https?:|//|#|mailto:)([^"]+)"',
                  r'href="../\1"', tail)
    tail = tail.replace('  <script src="search.js" defer></script>\n', "")
    return top, tail


def _read_min(tk):
    words = sum(len(p.split()) for p in tk.get("body") or [])
    import math
    return max(1, math.ceil(words / 220)) if words else 2


def _respond_line(tk):
    doc = tk["document"]
    who = tk.get("responding_to") or doc["author"]
    return ('<div class="tk-respond">Responding to: <b>%s</b> &middot; %s</div>'
            % (esc(who), esc(tk["date_label"])))


def _take_links(tk, primary=False):
    doc = tk["document"]
    read = "Read the take (%d min)" % _read_min(tk)
    parts = []
    if primary:
        parts.append('<a class="tk-btn" href="%s.html">%s</a>' % (tk["slug"], read))
    else:
        parts.append('<a class="tk-link" href="%s.html">%s</a>' % (tk["slug"], read))
    parts.append('<a class="tk-link" href="%s" target="_blank" rel="noopener">'
                 'Original document</a>'
                 % html.escape(doc["url"], quote=True))
    parts.append('<a class="tk-link" href="mailto:editor@dtbrief.com'
                 '?subject=Disagreeing%%20with%%20your%%20take">'
                 'Disagree? Tell me</a>')
    return "".join(parts)


def index_page(takes):
    title = "Editor's Take — Daily Tech Briefing"
    desc = ("A notable letter, essay or report — and the editor's answer "
            "to it. Opinion from Francisco Medina, editor of the Daily "
            "Tech Briefing. New take most Mondays.")
    top, tail = shell(title, desc, "https://dtbrief.com/takes/")
    latest, earlier = takes[0], takes[1:]
    parts = [top, '      <article class="tk-page">\n']
    parts.append(
        '        <div class="tk-intro">\n'
        '          <div class="tk-kick">Editor&rsquo;s Take &middot; Opinion</div>\n'
        '          <h1>One document. <span class="tk-blue">My answer.</span></h1>\n'
        '          <p class="tk-lede">Once a week I take one letter, essay or '
        'report that matters and argue with it in the open — not a summary, '
        'an argument, with the original document linked so you can read it '
        'yourself.</p>\n'
        '        </div>\n')
    parts.append(
        '        <section class="tk-who" aria-label="Who is writing">\n'
        '          <img src="../assets/francisco-medina.jpg" '
        'alt="Francisco Medina" width="88" height="88" />\n'
        '          <div>\n'
        '            <div class="tk-who-name">Francisco Medina</div>\n'
        '            <div class="tk-who-role">Editor, Daily Tech Briefing</div>\n'
        '            <p>I build with these tools myself — my agents help '
        'produce this publication every morning, and I read and answer for '
        'everything we publish. That is the ground this column argues '
        'from.</p>\n'
        '          </div>\n'
        '        </section>\n')
    # Latest, featured
    parts.append(
        '        <section class="tk-sec" aria-label="Latest take">\n'
        '          <div class="tk-sec-head"><h2>Latest take</h2>'
        '<span>New take most Mondays</span></div>\n'
        '          <div class="tk-feature">\n'
        '            %s\n'
        '            <h3><a href="%s.html">%s</a></h3>\n'
        '            <p class="tk-position"><span class="tk-mine">My take:</span> %s</p>\n'
        '            <p class="tk-dek">%s</p>\n'
        '            <div class="tk-actions">%s</div>\n'
        '          </div>\n'
        '        </section>\n'
        % (_respond_line(latest), latest["slug"], esc(latest["headline"]),
           esc(latest.get("position") or latest["dek"]), esc(latest["dek"]),
           _take_links(latest, primary=True)))
    # Earlier takes, compact with the argument shown
    rows = []
    for tk in earlier:
        rows.append(
            '            <div class="tk-row">\n'
            '              %s\n'
            '              <h3><a href="%s.html">%s</a></h3>\n'
            '              <p class="tk-position"><span class="tk-mine">My take:</span> %s</p>\n'
            '              <div class="tk-row-links">%s</div>\n'
            '            </div>\n'
            % (_respond_line(tk), tk["slug"], esc(tk["headline"]),
               esc(tk.get("position") or tk["dek"]), _take_links(tk)))
    parts.append(
        '        <section class="tk-sec" aria-label="Earlier takes">\n'
        '          <div class="tk-sec-head"><h2>Earlier takes</h2>'
        '<span>%d takes so far</span></div>\n'
        '          <div class="tk-rows">\n%s          </div>\n'
        '        </section>\n' % (len(takes), "".join(rows)))
    parts.append(
        '        <section class="tk-sec" aria-label="Follow the column">\n'
        '          <div class="tk-follow">\n'
        '            <div>\n'
        '              <h3>Follow the column</h3>\n'
        '              <p>A new Editor&rsquo;s Take most Mondays, in the '
        'same free weekday briefing. Disagree with one? '
        '<a class="tk-link" href="mailto:editor@dtbrief.com'
        '?subject=Disagreeing%20with%20your%20take">Tell me</a> — good '
        'reader responses may be published.</p>\n'
        '            </div>\n'
        '            <a class="tk-btn" href="/subscribe/">Subscribe free</a>\n'
        '          </div>\n'
        '        </section>\n')
    parts.append(
        '        <p class="tk-foot">Opinion — Editor&rsquo;s Take is the '
        'editor&rsquo;s own view. The briefing&rsquo;s news coverage '
        'follows our <a class="tk-link" href="../standards.html">editorial '
        'standards</a>.</p>\n')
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
    if "--no-homepage" not in sys.argv:
        _rebuild_homepage(takes[0] if takes else None)
    return 0


def _rebuild_homepage(newest):
    """Rebuild index.html so the newest take reaches the homepage in
    the same publish step. Uses the latest homepage JSON; warns
    (never silently skips) when none exists or the rebuild fails,
    and verifies the newest take slug actually landed."""
    pattern = os.path.expanduser(
        "~/workspace/techbriefing/????-??-??-homepage.json")
    candidates = sorted(glob.glob(pattern))
    if not candidates:
        print("WARNING: no homepage JSON found; homepage NOT rebuilt — "
              "newest take will not surface until the daily run",
              file=sys.stderr)
        return
    latest = candidates[-1]
    result = subprocess.run(
        [sys.executable, os.path.join(ROOT, "tools",
                                      "build-homepage-v3.py"), latest],
        capture_output=True, text=True)
    if result.returncode != 0:
        print("WARNING: homepage rebuild failed (%s): %s"
              % (latest, result.stderr.strip()[-500:]), file=sys.stderr)
        return
    print(result.stdout.strip())
    if newest:
        home = open(os.path.join(ROOT, "index.html"),
                    encoding="utf-8").read()
        if ("takes/%s.html" % newest["slug"]) in home:
            print("homepage rebuilt: newest take %s is on the front page"
                  % newest["slug"])
        else:
            print("WARNING: homepage rebuilt but newest take %s not "
                  "found on it" % newest["slug"], file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
