#!/usr/bin/env python3
"""Regenerate The Leaders' Desk (dtbrief.com/leaders/) from tools/leaders.json
(Pepe's idea, launched Dec 18, 2026; new edition every Friday, never skipped).

Layout (Pepe approved the leaders-organized preview Dec 29, 2026, live at the
same width as the preview / Shows page: wrap 1120px, content 1080px):
freshness timeline, latest edition with a featured "statement of the week",
filter by leader, past editions grouped by week. Each entry: name, role,
date, verbatim quote verified from the original, The read, original source;
longer context behind "More". Never a tweet feed, never padded.
Inherits the archive.html shell like build-from-the-source.py.

Data contract for the Friday job (tools/leaders.json):
- entries: newest first; each needs date, name, role, venue, quote, why,
  read, source_url, source_label, week ("Week of <Monday date>").
  Optional: featured (bool, one per edition = statement of the week),
  note / note_url / note_link_label (explainer shown under The read).
- schedule_notes: [{label, detail, until}] freshness-timeline items;
  the builder drops each note once its `until` date (ET) has passed,
  so the timeline never goes stale. Refresh them each edition.
"""
import html
import json
import os
import re
from datetime import date, datetime
from itertools import groupby
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ROOT, "tools", "leaders.json")
SHELL_SRC = os.path.join(ROOT, "archive.html")
OUT_DIR = os.path.join(ROOT, "leaders")


def _load_topnav():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "set_topnav", os.path.join(ROOT, "tools", "set-topnav.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TOPNAV = _load_topnav()

EXTRA_CSS = """
      /* Leaders' Desk layout width = preview / Shows width (Dec 29, 2026):
         wrap 1120px with 20px padding, content 1080px. */
      .wrap:has(> article.ld-page) { max-width: 1120px; padding: 0 20px; }
      article.ld-page { max-width: 1080px; }
      .ld-fresh {
        display: flex; flex-wrap: wrap; gap: 10px; margin: 22px 0 6px;
      }
      .ld-fresh-item {
        border: 1px solid var(--rule); border-radius: 12px;
        background: var(--card); padding: 10px 14px; min-width: 0;
      }
      .ld-fresh-item strong {
        display: block; font-family: "Sora", sans-serif;
        font-size: 14px; color: var(--ink);
      }
      .ld-fresh-item span {
        font-family: "IBM Plex Mono", monospace; font-size: 11px;
        letter-spacing: .12em; text-transform: uppercase;
        color: var(--ink-faint);
      }
      .ld-fresh-item.ld-fresh-now { border-color: #0090C8; }
      .ld-filters {
        display: flex; flex-wrap: wrap; gap: 8px; margin: 26px 0 4px;
        align-items: center;
      }
      .ld-filters-label {
        font-family: "IBM Plex Mono", monospace; font-size: 11px;
        letter-spacing: .14em; text-transform: uppercase;
        color: var(--ink-faint); margin-right: 2px;
      }
      .ld-chip {
        font-family: "IBM Plex Sans", sans-serif; font-size: 13px;
        font-weight: 600; border: 1px solid var(--rule);
        background: var(--card); color: var(--ink-soft);
        border-radius: 999px; padding: 6px 14px; cursor: pointer;
      }
      .ld-chip:hover { border-color: #0090C8; color: var(--ink); }
      .ld-chip[aria-pressed="true"] {
        background: #0090C8; border-color: #0090C8; color: #fff;
      }
      .ld-week {
        font-family: "IBM Plex Mono", monospace; font-size: 12px;
        letter-spacing: .16em; text-transform: uppercase; color: #0090C8;
        margin: 34px 0 14px; font-weight: 600;
      }
      .ld-grid {
        display: grid; grid-template-columns: 1fr 1fr; gap: 16px;
      }
      @media (max-width: 760px) { .ld-grid { grid-template-columns: 1fr; } }
      .ld-item {
        border: 1px solid var(--rule);
        border-left: 4px solid #0090C8;
        background: var(--card);
        border-radius: 14px;
        padding: 18px 20px;
        margin: 0;
      }
      .ld-item.ld-featured {
        grid-column: 1 / -1; border-left-color: #FFC800;
        padding: 24px 26px;
      }
      .ld-featured-tag {
        font-family: "IBM Plex Mono", monospace; font-size: 11px;
        letter-spacing: .16em; text-transform: uppercase;
        color: #B8860B; font-weight: 600; margin-bottom: 10px;
      }
      :root[data-theme="dark"] .ld-featured-tag { color: #FFC800; }
      .ld-meta {
        display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: center;
        font-family: "IBM Plex Mono", monospace;
        font-size: 11px; letter-spacing: .14em; text-transform: uppercase;
      }
      .ld-name { color: #0090C8; font-weight: 600; }
      .ld-date { color: var(--ink-faint); }
      .ld-venue { color: var(--ink-faint); text-transform: none; letter-spacing: .02em; }
      .ld-quote {
        font-family: "Sora", sans-serif; font-size: 20px; line-height: 1.4;
        margin: 12px 0; color: var(--ink);
      }
      .ld-featured .ld-quote { font-size: 26px; }
      .ld-item p { color: var(--ink-soft); line-height: 1.6; margin: 0 0 12px; }
      .ld-read {
        border: 1px solid var(--rule); border-radius: 10px;
        padding: 10px 14px; margin: 0 0 12px; color: var(--ink-soft);
        line-height: 1.55;
      }
      .ld-read strong {
        font-family: "IBM Plex Mono", monospace; font-size: 11px;
        letter-spacing: .14em; text-transform: uppercase; color: #0090C8;
        display: block; margin-bottom: 3px;
      }
      .ld-note { font-size: 14px; }
      .ld-note a { color: var(--accent); font-weight: 600; text-decoration: none; }
      .ld-more { margin: 0 0 12px; }
      .ld-more summary {
        cursor: pointer; font-family: "IBM Plex Mono", monospace;
        font-size: 11px; letter-spacing: .14em; text-transform: uppercase;
        color: var(--ink-faint); font-weight: 600;
      }
      .ld-more p { margin-top: 10px; }
      .ld-links { display: flex; flex-wrap: wrap; gap: 6px 18px; font-size: 14px; }
      .ld-links a { color: var(--accent); font-weight: 600; text-decoration: none; }
      .ld-empty { color: var(--ink-faint); margin: 18px 0; }
"""

BAND = """
        <div class="nl-band">
          <div class="nl-h nl-h-sm">The Daily Tech Briefing, in your inbox by 7 AM</div>
          <p class="nl-p">Weekday mornings: the 8&ndash;10 tech stories that matter, explained in plain English in about 4 minutes. Friday at noon: Melody and Ted discuss the week. Free, no spam, unsubscribe anytime.</p>
          <form class="nl-form" data-nl-form><input type="email" name="email" required placeholder="you@example.com" aria-label="Email address"><button type="submit" class="nl-btn">Subscribe</button><p class="nl-msg" role="status" aria-live="polite"></p></form>
          <div class="nl-more"><a href="/subscribe/">See what you get &rarr;</a></div>
        </div>
"""

FILTER_JS = """
        <script>
        (function () {
          var chips = document.querySelectorAll(".ld-chip");
          var items = document.querySelectorAll(".ld-item[data-leader]");
          var empty = document.querySelector(".ld-empty");
          chips.forEach(function (chip) {
            chip.addEventListener("click", function () {
              chips.forEach(function (c) {
                c.setAttribute("aria-pressed", c === chip ? "true" : "false");
              });
              var who = chip.getAttribute("data-filter");
              var shown = 0;
              items.forEach(function (item) {
                var match = who === "all" ||
                  item.getAttribute("data-leader") === who;
                item.style.display = match ? "" : "none";
                if (match) shown++;
              });
              document.querySelectorAll(".ld-week-block").forEach(
                function (block) {
                  var any = block.querySelector(
                    '.ld-item[data-leader]:not([style*="none"])');
                  block.style.display = any ? "" : "none";
                });
              if (empty) empty.hidden = shown > 0;
            });
          });
        })();
        </script>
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
        ("<strong>Archive</strong>", "<strong>The Leaders' Desk</strong>"),
        ("Every story, newest first", "What they said, what it means"),
    ]
    for old, new in swaps:
        assert old in top, "shell anchor missing: %r" % old
        top = top.replace(old, new)
    top = top.replace('href="favicon.svg"', 'href="../favicon.svg"')
    top = TOPNAV.apply_to_html(top, "../", "leaders")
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


def entry_html(e, featured=False):
    note = ""
    if e.get("note"):
        link = ""
        if e.get("note_url"):
            link = (' <a href="%s">%s &rarr;</a>'
                    % (html.escape(e["note_url"], quote=True),
                       esc(e.get("note_link_label", "More"))))
        note = '          <p class="ld-note">%s%s</p>\n' % (esc(e["note"]), link)
    return (
        '          <section class="ld-item%s" data-leader="%s">\n'
        '%s'
        '            <div class="ld-meta"><span class="ld-name">%s</span>'
        '<span class="ld-date">%s \u00b7 %s</span>'
        '<span class="ld-venue">%s</span></div>\n'
        '            <blockquote class="ld-quote">&ldquo;%s&rdquo;</blockquote>\n'
        '            <div class="ld-read"><strong>The read</strong>%s</div>\n'
        '%s'
        '            <details class="ld-more"><summary>More context</summary>'
        '<p>%s</p></details>\n'
        '            <div class="ld-links"><a href="%s" target="_blank" '
        'rel="noopener">%s</a></div>\n'
        '          </section>\n'
        % (" ld-featured" if featured else "",
           html.escape(e["name"], quote=True),
           ('            <div class="ld-featured-tag">'
            'Statement of the week</div>\n') if featured else "",
           esc(e["name"]), esc(e["role"]), esc(date_label(e["date"])),
           esc(e["venue"]), esc(e["quote"]), esc(e["read"]), note,
           esc(e["why"]),
           html.escape(e["source_url"], quote=True),
           esc(e.get("source_label", "Original source"))))


def freshness_html(reg, entries):
    today = datetime.now(ZoneInfo("America/New_York")).date()
    items = []
    if entries:
        items.append(
            '          <div class="ld-fresh-item ld-fresh-now">'
            '<strong>Latest edition</strong><span>%s</span></div>\n'
            % esc(entries[0].get("week", "")))
    for note in reg.get("schedule_notes", []):
        until = note.get("until", "")
        try:
            if until and date.fromisoformat(until) < today:
                continue
        except ValueError:
            pass
        items.append(
            '          <div class="ld-fresh-item"><strong>%s</strong>'
            '<span>%s</span></div>\n'
            % (esc(note.get("label", "")), esc(note.get("detail", ""))))
    if not items:
        return ""
    return ('        <div class="ld-fresh" aria-label="Edition schedule">\n'
            + "".join(items) + '        </div>\n')


def index_page(reg):
    title = "The Leaders' Desk \u2014 Daily Tech Briefing"
    desc = ("What tech leaders say, think, and post \u2014 curated weekly, "
            "each statement with context and the editor's honest read.")
    top, tail = shell(title, desc, "https://dtbrief.com/leaders/")
    entries = sorted(reg.get("entries", []),
                     key=lambda e: e["date"], reverse=True)
    weeks = [(week, list(group)) for week, group in
             groupby(entries, key=lambda e: e.get("week", ""))]
    parts = [top]
    parts.append('      <article class="ld-page">\n')
    parts.append('        <div class="dateline-row">\n'
                 '          <span class="kicker" style="color:#0090C8;">The Leaders\' Desk</span>\n'
                 '        </div>\n')
    parts.append('        <h1>What they said. <span class="money">What it means.</span></h1>\n')
    parts.append('        <p class="deck">Every Friday, the statements from '
                 'tech\'s leaders that actually move something \u2014 strategy, '
                 'money, policy, or a real disagreement \u2014 verified from '
                 'the original post, letter, or transcript, with why it '
                 'matters and my honest one-line read. Not a tweet feed. '
                 'Never padded: some weeks, fewer entries is the point.</p>\n')
    parts.append('        <div class="byline">\n'
                 '          <span class="who">Francisco Medina, editor</span>\n'
                 '          <span class="dot" aria-hidden="true"></span>\n'
                 '          <span>%d %s \u00b7 new edition every Friday</span>\n'
                 '        </div>\n'
                 % (len(entries), "statement" if len(entries) == 1
                    else "statements"))
    parts.append(freshness_html(reg, entries))
    if entries:
        names = []
        for e in entries:
            if e["name"] not in names:
                names.append(e["name"])
        chips = ['          <span class="ld-filters-label">Filter by leader</span>\n',
                 '          <button type="button" class="ld-chip" '
                 'data-filter="all" aria-pressed="true">All leaders</button>\n']
        for name in names:
            chips.append(
                '          <button type="button" class="ld-chip" '
                'data-filter="%s" aria-pressed="false">%s</button>\n'
                % (html.escape(name, quote=True), esc(name)))
        parts.append('        <div class="ld-filters" role="group" '
                     'aria-label="Filter by leader">\n'
                     + "".join(chips) + '        </div>\n')
        parts.append('        <p class="ld-empty" hidden>No statements '
                     'from that leader yet.</p>\n')
        for i, (week, group) in enumerate(weeks):
            heading = ("Latest edition \u2014 %s" % week) if i == 0 else week
            if i == 1:
                heading = "Past editions \u00b7 %s" % week
            parts.append('        <div class="ld-week-block">\n')
            parts.append('          <h2 class="ld-week">%s</h2>\n'
                         % esc(heading))
            featured = None
            if i == 0:
                featured = next((e for e in group if e.get("featured")),
                                group[0])
            ordered = ([featured] + [e for e in group if e is not featured]
                       if featured else group)
            parts.append('          <div class="ld-grid">\n')
            for e in ordered:
                parts.append(entry_html(e, featured=(e is featured)))
            parts.append('          </div>\n        </div>\n')
        parts.append(FILTER_JS)
    else:
        parts.append('        <p class="deck">Nothing passed the filter '
                     'yet. That is the point \u2014 check back Friday.</p>\n')
    parts.append(BAND)
    parts.append('      </article>\n    </div>\n\n')
    parts.append(tail)
    page = "".join(parts)
    assert "cloudflareinsights" in page, "analytics beacon missing"
    assert "leaders/" in page, "nav link missing"
    assert "pilot" not in page.lower(), "pilot note must not render"
    assert 'class="ld-page"' in page, "layout width class missing"
    return page


def main():
    with open(REGISTRY, encoding="utf-8") as f:
        reg = json.load(f)
    os.makedirs(OUT_DIR, exist_ok=True)
    page = index_page(reg)
    out = os.path.join(OUT_DIR, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print("leaders/index.html:", len(reg.get("entries", [])),
          "entries,", len(page), "bytes")


if __name__ == "__main__":
    main()
