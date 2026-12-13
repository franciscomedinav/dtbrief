#!/usr/bin/env python3
"""Regenerate the From the Source section (dtbrief.com/from-the-source/)
from tools/from-the-source.json (Pepe, Dec 10, 2026 — 2-week pilot).

Primary company announcements from 13 official newsrooms, filtered for
materiality by the daily refresh job — never a press-release wire. Each
entry: company, date, headline, summary, the key number, one honest
"what they're not saying" line, a company-sourced label, and a link to
the original release.

Inherits the archive.html shell like build-events.py; links rewritten
one level up because the page lives in from-the-source/.
"""
import html
import json
import os
import re
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ROOT, "tools", "from-the-source.json")
SHELL_SRC = os.path.join(ROOT, "archive.html")
OUT_DIR = os.path.join(ROOT, "from-the-source")


def _load_topnav():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "set_topnav", os.path.join(ROOT, "tools", "set-topnav.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TOPNAV = _load_topnav()

EXTRA_CSS = """
      .fs-item {
        border: 1px solid var(--rule);
        border-left: 4px solid #0090C8;
        background: var(--card);
        border-radius: 14px;
        padding: 18px 20px;
        margin: 0 0 16px;
      }
      .fs-meta {
        display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: center;
        font-family: "IBM Plex Mono", monospace;
        font-size: 11px; letter-spacing: .14em; text-transform: uppercase;
      }
      .fs-company { color: #0090C8; font-weight: 600; }
      .fs-date { color: var(--ink-faint); }
      .fs-chip {
        background: #0A0F1E; color: #fff; padding: 2px 8px;
        border-radius: 999px; letter-spacing: .08em; font-weight: 600;
      }
      .fs-item h2 {
        font-family: "Sora", sans-serif; font-size: 23px;
        line-height: 1.25; margin: 10px 0 8px; color: var(--ink);
      }
      .fs-item p { color: var(--ink-soft); line-height: 1.6; margin: 0 0 12px; }
      .fs-key {
        border: 1px solid var(--rule); border-radius: 10px;
        padding: 10px 14px; margin: 0 0 12px; color: var(--ink-soft);
        line-height: 1.55;
      }
      .fs-key strong, .fs-not strong {
        font-family: "IBM Plex Mono", monospace; font-size: 11px;
        letter-spacing: .14em; text-transform: uppercase; color: #0090C8;
        display: block; margin-bottom: 3px;
      }
      .fs-not { color: var(--ink-soft); line-height: 1.6; margin: 0 0 12px; }
      .fs-links { display: flex; flex-wrap: wrap; gap: 6px 18px; font-size: 14px; }
      .fs-links a { color: var(--accent); font-weight: 600; text-decoration: none; }
      .fs-sources { color: var(--ink-faint); font-size: 13.5px; line-height: 1.7; margin-top: 26px; }
      .fs-sources a { color: var(--accent); text-decoration: none; font-weight: 600; }
"""

BAND = """
        <div class="nl-band">
          <div class="nl-h nl-h-sm">The Daily Tech Briefing, in your inbox by 7 AM</div>
          <p class="nl-p">Weekday mornings: the 8&ndash;10 tech stories that matter, explained in plain English in about 4 minutes. Friday at noon: Melody and Ted discuss the week. Free, no spam, unsubscribe anytime.</p>
          <form class="nl-form" data-nl-form><input type="email" name="email" required placeholder="you@example.com" aria-label="Email address"><button type="submit" class="nl-btn">Subscribe</button><p class="nl-msg" role="status" aria-live="polite"></p></form>
          <div class="nl-more"><a href="/subscribe/">See what you get &rarr;</a></div>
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
    top = TOPNAV.apply_to_html(top, "../", "source")
    assert "</style>" in top
    top = top.replace("</style>", EXTRA_CSS + "    </style>", 1)
    fmark = "    <!-- site-footer -->"
    assert fmark in shell_html, "site footer not found in archive.html shell"
    tail = fmark + shell_html.split(fmark, 1)[1]
    tail = re.sub(r'href="(?!https?:|//|#|mailto:)([^"]+)"',
                  r'href="../\1"', tail)
    tail = tail.replace('  <script src="search.js" defer></script>\n', "")
    return top, tail


def date_label(iso):
    try:
        return datetime.strptime(iso, "%Y-%m-%d").strftime("%B %-d, %Y")
    except ValueError:
        return iso


def entry_html(e):
    links = ['<a href="%s" target="_blank" rel="noopener">Original release</a>'
             % html.escape(e["source_url"], quote=True)]
    if e.get("briefing_url"):
        links.append('<a href="../%s">In the briefing</a>'
                     % html.escape(e["briefing_url"], quote=True))
    return (
        '        <section class="fs-item">\n'
        '          <div class="fs-meta"><span class="fs-company">%s</span>'
        '<span class="fs-date">%s</span>'
        '<span class="fs-chip">Company-sourced</span></div>\n'
        '          <h2>%s</h2>\n'
        '          <p>%s</p>\n'
        '          <div class="fs-key"><strong>The number that matters</strong>%s</div>\n'
        '          <p class="fs-not"><strong>What they\'re not saying</strong>%s</p>\n'
        '          <div class="fs-links">%s</div>\n'
        '        </section>\n'
        % (esc(e["company"]), esc(date_label(e["date"])),
           esc(e["headline"]), esc(e["summary"]), esc(e["key_number"]),
           esc(e["not_saying"]), "".join(links)))


def index_page(reg):
    title = "From the Source — Daily Tech Briefing"
    desc = ("What the biggest tech companies announced, in their own "
            "newsrooms — filtered for what actually matters, with the "
            "key number and the honest context.")
    top, tail = shell(title, desc, "https://dtbrief.com/from-the-source/")
    entries = sorted(reg.get("entries", []),
                     key=lambda e: e["date"], reverse=True)
    parts = [top]
    parts.append('      <article>\n')
    parts.append('        <div class="dateline-row">\n'
                 '          <span class="kicker" style="color:#0090C8;">From the Source</span>\n'
                 '        </div>\n')
    parts.append('        <h1>Company announcements, <span class="money">filtered.</span></h1>\n')
    parts.append('        <p class="deck">We read the official newsrooms of '
                 '13 companies that drive tech — Anthropic, OpenAI, Nvidia, '
                 'Google, Apple, Microsoft, Amazon, Meta, SpaceX, Tesla, '
                 'TSMC, Stripe and Coinbase — and keep only what is real: '
                 'a number, a product, a price or policy change. Partnership '
                 'photo-ops and AI-washing do not make the cut. Every entry '
                 'is company-sourced and links to the original release.</p>\n')
    parts.append('        <div class="byline">\n'
                 '          <span class="who">Daily Tech Briefing</span>\n'
                 '          <span class="dot" aria-hidden="true"></span>\n'
                 '          <span>%d %s · updated daily</span>\n'
                 '        </div>\n'
                 % (len(entries), "announcement" if len(entries) == 1
                    else "announcements"))
    if entries:
        for e in entries:
            parts.append(entry_html(e))
    else:
        parts.append('        <p class="deck">Nothing passed the filter '
                     'yet. That is the point — check back tomorrow.</p>\n')
    src = reg.get("sources", [])
    if src:
        links = " · ".join(
            '<a href="%s" target="_blank" rel="noopener">%s</a>'
            % (html.escape(s["newsroom_url"], quote=True), esc(s["company"]))
            for s in src)
        parts.append('        <p class="fs-sources">Newsrooms we scan: '
                     + links + '</p>\n')
    parts.append(BAND)
    parts.append('      </article>\n    </div>\n\n')
    parts.append(tail)
    page = "".join(parts)
    assert "cloudflareinsights" in page, "analytics beacon missing"
    assert "from-the-source/" in page, "nav link missing"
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
          "entries,", len(page), "bytes")


if __name__ == "__main__":
    main()
