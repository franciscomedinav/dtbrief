#!/usr/bin/env python3
"""Build a Learning Center lesson page and regenerate the learn index.

Usage:
  python3 tools/build-lesson.py tools/lessons/YYYY-MM-DD-<slug>.json
  python3 tools/build-lesson.py --reindex

The lesson JSON holds all content (title, deck, key ideas, sections, terms,
images, briefing link, sources). The lesson HTML is rendered from the newest
daily-post v2 template (newest file in posts/), with the Learning Center CSS
extras injected. The registry tools/lessons.json lists lessons newest-first;
learn/index.html is regenerated from it on every build.

Section rendering rules (kept simple so the daily cron worker can write the
JSON by hand):
  - "paras": list of raw HTML <p>...</p> strings, in order.
  - "loop": {"steps": [{"t": ..., "d": ...}]} renders the 4-step diagram
    after the section's FIRST paragraph (or after paragraph N with
    "loop_after": N, 0-based).
  - "figure": {"src", "alt", "caption"} renders after the FIRST paragraph
    (or after paragraph N with "figure_after": N).
  - "vs": [{"label", "text", "agent": bool}] renders comparison cards after
    the LAST paragraph.
  - "pull": a pull-quote string, rendered last in the section.
  - "hero": page-level figure rendered right after the byline.
"""
import glob
import html as html_mod
import json
import os
import re
import subprocess
import sys

BASE = os.path.expanduser("~/workspace/dtbrief-blog")
LEARN_DIR = os.path.join(BASE, "learn")
LESSONS_DIR = os.path.join(BASE, "tools", "lessons")
REGISTRY = os.path.join(BASE, "tools", "lessons.json")

EXTRA_CSS = """
      /* Learning Center extras: figures, loop diagram, comparison cards */
      .figure { margin: 28px 0; }
      .figure img { display: block; width: 100%; height: auto; border-radius: 14px; border: 1px solid var(--rule); }
      .figure figcaption { font-size: 13.5px; color: var(--ink-faint); margin-top: 10px; line-height: 1.5; }
      .figure a { display: block; text-decoration: none; }
      .latest-lesson { border: 1px solid var(--accent); border-radius: 14px; background: var(--accent-soft); padding: 18px 20px; margin: 24px 0 4px; }
      .latest-lesson .w-label { display: block; margin-bottom: 6px; font-family: "IBM Plex Mono", monospace; font-size: 12px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: var(--accent); }
      .latest-lesson h2 { font-family: "Sora", sans-serif; font-size: 23px; line-height: 1.3; margin: 0 0 8px; }
      .latest-lesson h2 a { color: var(--ink); text-decoration: none; }
      .latest-lesson h2 a:hover { text-decoration: underline; }
      .latest-lesson p { font-size: 15.5px; line-height: 1.55; color: var(--ink-soft); margin: 0 0 10px; }
      .latest-lesson .read-latest { font-family: "IBM Plex Mono", monospace; font-size: 13px; font-weight: 600; }
      .loop-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 22px 0; }
      .loop-step { background: var(--accent-soft); border: 1px solid var(--rule); border-radius: 12px; padding: 16px 18px; }
      .loop-step .loop-num { display: inline-flex; align-items: center; justify-content: center; width: 28px; height: 28px; border-radius: 50%; background: var(--chip-bg); color: var(--chip-ink); font-family: "IBM Plex Mono", monospace; font-size: 14px; font-weight: 600; margin-bottom: 8px; }
      .loop-step strong { display: block; font-family: "Sora", sans-serif; font-size: 17px; margin-bottom: 4px; }
      .loop-step span { display: block; font-size: 15px; line-height: 1.5; color: var(--ink-soft); }
      .vs-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 22px 0; }
      .vs-card { border: 1px solid var(--rule); border-radius: 12px; padding: 18px; background: var(--card); }
      .vs-card.agent { border-color: var(--accent); background: var(--accent-soft); }
      .vs-card strong { display: block; font-family: "Sora", sans-serif; font-size: 18px; margin-bottom: 6px; }
      .vs-card span { display: block; font-size: 15px; line-height: 1.55; color: var(--ink-soft); }
      @media (max-width: 560px) {
        .loop-grid, .vs-grid { grid-template-columns: 1fr; }
      }
"""


def sub_once(html, pattern, repl, name):
    new, n = re.subn(pattern, repl, html, count=1, flags=re.S)
    assert n == 1, "anchor not found exactly once: %s" % name
    return new


def set_canonical(html, url):
    """Point the canonical tag at url (Dec 12, 2026 fix). The inherited
    post shell carries the previous post's canonical; swap it, or insert
    after og:url when the shell predates canonical tags."""
    tag = '    <link rel="canonical" href="%s" />' % url
    if re.search(r'[ ]*<link rel="canonical" href="[^"]*" />', html):
        return re.sub(r'[ ]*<link rel="canonical" href="[^"]*" />',
                      lambda _: tag, html, count=1)
    return sub_once(html, r'(<meta property="og:url" content="[^"]*" />)',
                    r'\1\n' + tag.replace("\\", "\\\\"), "canonical insert")


AUTHOR = {"@type": "Person", "name": "Francisco Medina",
          "jobTitle": "Editor, Daily Tech Briefing",
          "url": "https://dtbrief.com/newsroom/"}
PUBLISHER = {"@type": "Organization", "name": "Daily Tech Briefing",
             "url": "https://dtbrief.com/"}
GENERIC_OG = "https://dtbrief.com/assets/og-card-1200x630.png"


def set_share_image(html, url):
    """Point og:image + twitter:image at url (Dec 12, 2026). The
    inherited post shell carries the previous post's per-article
    image (assets/og/<slug>.jpg, tools/make-og-image.py); a lesson
    swaps in its own, the learn index resets to the generic card."""
    html = sub_once(html, r'<meta property="og:image" content="[^"]*" />',
                    '<meta property="og:image" content="%s" />' % url,
                    "og image")
    html = sub_once(html, r'<meta name="twitter:image" content="[^"]*" />',
                    '<meta name="twitter:image" content="%s" />' % url,
                    "twitter image")
    return html


def newest_post_template():
    posts = sorted(glob.glob(os.path.join(BASE, "posts", "????-??-??-*.html")))
    assert posts, "no post template found"
    return posts[-1]


def figure_html(fig, lazy=False):
    lazy_attr = ' loading="lazy"' if lazy else ""
    return ('        <figure class="figure">\n'
            '          <img src="%s" alt="%s" width="2048" height="1152"%s />\n'
            '          <figcaption>%s</figcaption>\n'
            '        </figure>' % (fig["src"], fig["alt"], lazy_attr,
                                   fig["caption"]))


def render_section(sec):
    out = ['        <section aria-labelledby="s%d">' % sec["num"],
           '          <h2 id="s%d"><span class="num">%d</span> %s</h2>'
           % (sec["num"], sec["num"], sec["title"])]
    paras = sec.get("paras", [])
    loop_after = sec.get("loop_after", 0)
    figure_after = sec.get("figure_after", 0)
    for i, p in enumerate(paras):
        out.append("          " + p)
        if i == loop_after:
            if sec.get("loop"):
                steps = sec["loop"]["steps"]
                out.append('          <div class="loop-grid" role="img" '
                           'aria-label="The agent loop: ' +
                           ", ".join(s["t"].lower() for s in steps) +
                           ', then repeat">')
                for j, s in enumerate(steps, 1):
                    out.append('            <div class="loop-step"><span '
                               'class="loop-num">%d</span><strong>%s</strong>'
                               '<span>%s</span></div>'
                               % (j, s["t"], s["d"]))
                out.append('          </div>')
        if i == figure_after:
            if sec.get("figure"):
                out.append(figure_html(sec["figure"], lazy=True))
    if sec.get("vs"):
        out.append('          <div class="vs-grid">')
        for card in sec["vs"]:
            cls = "vs-card agent" if card.get("agent") else "vs-card"
            out.append('            <div class="%s"><strong>%s</strong>'
                       '<span>%s</span></div>'
                       % (cls, card["label"], card["text"]))
        out.append('          </div>')
    if sec.get("pull"):
        out.append('          <div class="pull">%s</div>' % sec["pull"])
    out.append('        </section>')
    return "\n".join(out)


def render_terms(terms):
    out = ['        <section aria-labelledby="terms">',
           '          <h2 id="terms">Key terms</h2>',
           '          <ul class="watch">']
    for t in terms:
        out.append('            <li>\n'
                   '              <span class="w-label">%s</span>\n'
                   '              <span>%s</span>\n'
                   '            </li>' % (t["term"], t["def"]))
    out.append('          </ul>')
    out.append('        </section>')
    return "\n".join(out)


def lesson_body(lesson):
    parts = []
    if lesson.get("hero"):
        parts.append(figure_html(lesson["hero"]))
    parts.append('        <div class="keynums" role="group" '
                 'aria-label="Key ideas">')
    for k in lesson["key_ideas"]:
        parts.append('          <div class="keynum">\n'
                     '            <div class="fig">%s</div>\n'
                     '            <div class="lbl">%s</div>\n'
                     '          </div>' % (k["fig"], k["lbl"]))
    parts.append('        </div>')
    parts.append("")
    for sec in lesson["sections"]:
        parts.append(render_section(sec))
        parts.append("")
    if lesson.get("terms"):
        parts.append(render_terms(lesson["terms"]))
        parts.append("")
    b = lesson["briefing"]
    parts.append('        <div class="source-card">\n'
                 '          <div class="sc-label">From today&rsquo;s briefing'
                 '</div>\n'
                 '          <p>This lesson comes from today&rsquo;s Daily Tech '
                 'Briefing (Episode %d, %s): %s. Read the full briefing: '
                 '<a href="%s">%s</a>.</p>\n'
                 '        </div>'
                 % (b["episode"], lesson["date_long"], b["summary"],
                    b["url"], b["label"]))
    parts.append("")
    parts.append(render_sources(lesson["sources"]))
    return "\n".join(parts)

def render_sources(sources):
    """Sources card. Preferred form (Dec 28, 2026 audit #9): a list of
    {"label", "url", "note"} dicts, rendered as linked sources — the
    Standards rule is that a fact we cannot link does not run. A plain
    string still renders as-is for older lessons."""
    if isinstance(sources, list):
        items = []
        for src in sources:
            note = (" &mdash; %s" % src["note"]) if src.get("note") else ""
            items.append('            <li><a href="%s" target="_blank" '
                         'rel="noopener">%s</a>%s</li>'
                         % (src["url"], src["label"], note))
        return ('        <div class="source-card">\n'
                '          <div class="sc-label">Sources</div>\n'
                '          <ul>\n' + "\n".join(items) + '\n'
                '          </ul>\n'
                '        </div>')
    return ('        <div class="source-card">\n'
            '          <div class="sc-label">Sources</div>\n'
            '          <p>%s</p>\n'
            '        </div>' % sources)


def _load_topnav():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "set_topnav", os.path.join(BASE, "tools", "set-topnav.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TOPNAV = _load_topnav()


def fix_learn_nav(h):
    """Learn pages live in learn/ (prefix ../) and Learn is the active nav
    item. Since Nov 14, 2026 the header is the set-topnav.py block (the old
    .topnav string swaps are gone): regenerate the block in place with the
    Learn active state so rebuilt lessons keep the current header."""
    h = TOPNAV.apply_to_html(h, "../", "learn")
    # Dec 21, 2026 nav: active state is sr-active + aria-current
    # (the old data-nav="learn" class="active" markup is gone).
    assert 'class="dtb-tab sr-active" aria-current="page">Learn</a>' in h, \
        "learn nav fix failed"
    return h


def share_row(url, title, label):
    """Self-contained share row (inline styles; no CSS dependency).
    Added Nov 12, 2026 (Pepe) to posts and lessons."""
    from urllib.parse import quote
    u = quote(url, safe="")
    t = quote(title, safe="")
    pill = ("display:inline-block;background:#0A0F1E;color:#F4F6F8;"
            "border-radius:999px;padding:8px 16px;font-family:'IBM Plex Mono',"
            "monospace;font-size:13px;font-weight:600;text-decoration:none;")
    return (
        '        <div class="share-row" style="margin:28px 0 8px;'
        'padding-top:18px;border-top:1px solid #D8DEE7;">\n'
        '          <span style="font-family:\'IBM Plex Mono\',monospace;'
        'font-size:12px;letter-spacing:.12em;text-transform:uppercase;'
        'color:#5A6478;">%s</span>\n'
        '          <div style="margin-top:10px;display:flex;flex-wrap:wrap;'
        'gap:8px;">\n'
        '            <a href="https://twitter.com/intent/tweet?url=%s&text=%s" '
        'target="_blank" rel="noopener" style="%s">Post to X</a>\n'
        '            <a href="https://wa.me/?text=%s%%20%s" target="_blank" '
        'rel="noopener" style="%s">WhatsApp</a>\n'
        '            <a href="https://www.facebook.com/sharer/sharer.php?u=%s" '
        'target="_blank" rel="noopener" style="%s">Facebook</a>\n'
        '            <a href="#" onclick="navigator.clipboard.writeText'
        '(\'%s\');this.textContent=\'Link copied\';return false;" '
        'style="%s">Copy link</a>\n'
        '          </div>\n'
        '        </div>'
        % (label, u, t, pill, t, u, pill, u, pill, url, pill))


def newsletter_block():
    """Site-built newsletter band (Nov 13, 2026 — replaced the beehiiv JS
    embed, whose live rendering ignored the builder's width settings on
    phones). Same copy as the beehiiv form; the button links to the
    publication's beehiiv subscribe page (which does not support email
    prefill — verified Nov 13, 2026). v3 (Dec 4, 2026): class-based
    markup styled by /assets/v3.css (.nl-band — black in both themes)."""
    return (
        '<div class="newsletter-band nl-band">'
        '<div class="nl-h">Get the free CES 2027 guide + the daily briefing</div>'
        '<p class="nl-p"><em>CES 2027: The 10 Announcements That Will Matter</em> (free PDF, arrives with your welcome email) plus the 8&ndash;10 tech stories that matter, weekday mornings by 7 AM ET, in plain English in about 4 minutes. Free, no spam, unsubscribe anytime.</p>'
        '<form class="nl-form" data-nl-form><input type="email" name="email" required placeholder="you@example.com" aria-label="Email address"><button type="submit" class="nl-btn">Subscribe</button><p class="nl-msg" role="status" aria-live="polite"></p></form>'
        '<div class="nl-more"><a href="/subscribe/">See what you get &rarr;</a></div>'
        '</div>')


def build_lesson(lesson):
    with open(newest_post_template(), encoding="utf-8") as f:
        h = f.read()
    slug = lesson["slug"]
    # Strip the template post's PodcastEpisode + BreadcrumbList blocks
    # (Dec 12, 2026): a lesson is not a podcast episode, and its own
    # breadcrumb is added fresh by _add_breadcrumbs() after the build.
    h = re.sub(r"[ ]*<!-- podcast-schema -->.*?<!-- /podcast-schema -->\n?",
               "", h, flags=re.S)
    h = re.sub(r"[ ]*<!-- breadcrumbs -->.*?<!-- /breadcrumbs -->\n?",
               "", h, flags=re.S)
    h = re.sub(r"[ ]*<!-- seo-go-deeper -->.*?<!-- /seo-go-deeper -->\n?",
               "", h, flags=re.S)
    h = re.sub(r"[ ]*<!-- today-lesson -->.*?<!-- /today-lesson -->\n?",
               "", h, flags=re.S)
    h = fix_learn_nav(h)
    h = sub_once(h, r'    </style>', EXTRA_CSS + '    </style>', "extra css")
    h = sub_once(h, r'<meta name="description" content="[^"]*" />',
                 '<meta name="description" content="%s" />'
                 % lesson["meta_description"], "meta description")
    h = sub_once(h, r'<meta property="og:title" content="[^"]*" />',
                 '<meta property="og:title" content="%s" />'
                 % lesson["og_title"], "og title")
    h = sub_once(h, r'<meta property="og:description" content="[^"]*" />',
                 '<meta property="og:description" content="%s" />'
                 % lesson["og_description"], "og description")
    h = sub_once(h, r'<meta property="og:url" content="[^"]*" />',
                 '<meta property="og:url" content="https://dtbrief.com/learn/%s.html" />'
                 % slug, "og url")
    h = set_canonical(h, "https://dtbrief.com/learn/%s.html" % slug)
    og_image = "https://dtbrief.com/assets/og/%s.jpg" % slug
    h = set_share_image(h, og_image)
    # Person author schema (Dec 12, 2026): every field is this
    # lesson's own — headline/dates/description/image must never be
    # inherited stale from the post shell.
    schema = {"@context": "https://schema.org", "@type": "Article",
              "headline": html_mod.unescape(lesson["title"]),
              "description": html_mod.unescape(lesson["meta_description"]),
              "datePublished": lesson["date"],
              "dateModified": lesson["date"],
              "author": AUTHOR, "publisher": PUBLISHER,
              "image": og_image,
              "mainEntityOfPage":
                  "https://dtbrief.com/learn/%s.html" % slug}
    h = sub_once(h, r'\{"@context":"https://schema\.org".*?\}\n    </script>',
                 json.dumps(schema, ensure_ascii=False,
                            separators=(",", ":")).replace("\\", "\\\\")
                 + "\n    </script>",
                 "json-ld")
    h = sub_once(h, r'<title>[^<]*</title>',
                 '<title>%s &mdash; Learning Center &mdash; Daily Tech Briefing</title>'
                 % lesson["title_short"], "title")
    h = sub_once(h, r'<div class="sr-mast-date">.*?</div>',
                 '<div class="sr-mast-date">'
                 '<strong>Learning Center</strong>'
                 '<span>One technology, explained in plain English</span>'
                 '</div>', "masthead meta")
    h = sub_once(h, r'<span class="kicker">[^<]*</span>',
                 '<span class="kicker">Learning Center &middot; Lesson %d</span>'
                 % lesson["lesson_no"], "kicker")
    h = sub_once(h, r'<h1>.*?</h1>',
                 '<h1>%s</h1>' % lesson["title"], "h1")
    h = sub_once(h, r'<p class="deck">.*?</p>',
                 '<p class="deck">%s</p>' % lesson["deck"], "deck")
    h = sub_once(h, r'<span>\d+ min read</span>',
                 '<span>%s</span>' % lesson["read_time"], "read time")
    h = sub_once(h, r'<span>[A-Z][a-z]+ \d{1,2}, \d{4}</span>',
                 '<span>%s</span>' % lesson["date_long"], "byline date")
    # Replace everything from the key-numbers block to </article> with the
    # lesson body (this also drops the listen bar, digest, episode note).
    start = h.index('<div class="keynums"')
    end = h.index('      </article>')
    h = h[:start] + lesson_body(lesson) + "\n" + newsletter_block() + "\n" + share_row(
        "https://dtbrief.com/learn/%s.html" % slug,
        lesson["title"], "Share this lesson") + "\n" + h[end:]
    # Exit-intent CES guide popup (Layer 2, Dec 17, 2026): inline, no
    # shared-asset change. Lesson pages only, not the learn index.
    import ces_guide_popup
    h, _ = ces_guide_popup.apply_to_html(h)
    # Footer: the template's old "All posts" span belonged to the pre-Nov-14
    # minimal footer; pages now inherit the shared site footer as-is (it
    # already links the Learning Center), so there is nothing to swap.
    return h


def load_registry():
    if os.path.exists(REGISTRY):
        return json.load(open(REGISTRY, encoding="utf-8"))
    return []


def save_registry(lessons):
    tmp = REGISTRY + ".tmp"
    json.dump(lessons, open(tmp, "w", encoding="utf-8"), indent=2)
    os.replace(tmp, REGISTRY)


# Lesson discovery (Dec 12, 2026, Pepe item 3): /learn/ groups lessons
# by topic. Topic lives in each lesson JSON ("topic"); the registry
# entry carries it too. A lesson with no topic lands in "More lessons"
# so a missing field never breaks the index — add "topic" to the JSON.
TOPIC_ORDER = ["Agents", "AI Models", "Building with AI",
               "Chips & Hardware", "Robotics & New Interfaces",
               "Cloud & Infrastructure", "Security & Quantum",
               "AI for Science"]


def lesson_topics():
    topics = {}
    for path in glob.glob(os.path.join(LESSONS_DIR, "*.json")):
        if "DRAFT" in os.path.basename(path):
            continue
        try:
            d = json.load(open(path, encoding="utf-8"))
        except Exception:
            continue
        if d.get("topic"):
            topics[d["slug"]] = d["topic"]
    return topics


def build_index(registry):
    with open(newest_post_template(), encoding="utf-8") as f:
        h = f.read()
    h = fix_learn_nav(h)
    # Strip the template post's PodcastEpisode + BreadcrumbList blocks
    # (Dec 12, 2026): a lesson is not a podcast episode, and its own
    # breadcrumb is added fresh by _add_breadcrumbs() after the build.
    h = re.sub(r"[ ]*<!-- podcast-schema -->.*?<!-- /podcast-schema -->\n?",
               "", h, flags=re.S)
    h = re.sub(r"[ ]*<!-- breadcrumbs -->.*?<!-- /breadcrumbs -->\n?",
               "", h, flags=re.S)
    h = re.sub(r"[ ]*<!-- seo-go-deeper -->.*?<!-- /seo-go-deeper -->\n?",
               "", h, flags=re.S)
    h = re.sub(r"[ ]*<!-- today-lesson -->.*?<!-- /today-lesson -->\n?",
               "", h, flags=re.S)
    latest = registry[0]
    h = sub_once(h, r'    </style>', EXTRA_CSS + '    </style>', "idx extra css")
    h = sub_once(h, r'<meta name="description" content="[^"]*" />',
                 '<meta name="description" content="Learning Center &mdash; '
                 'one technology from the Daily Tech Briefing, explained in '
                 'plain English. A new lesson every day." />', "idx meta")
    h = sub_once(h, r'<meta property="og:title" content="[^"]*" />',
                 '<meta property="og:title" content="Learning Center '
                 '&mdash; Daily Tech Briefing" />', "idx og title")
    h = sub_once(h, r'<meta property="og:description" content="[^"]*" />',
                 '<meta property="og:description" content="One technology '
                 'from the daily briefing, explained in plain English. A '
                 'new lesson every day." />', "idx og desc")
    h = sub_once(h, r'<meta property="og:url" content="[^"]*" />',
                 '<meta property="og:url" content="https://dtbrief.com/learn/" />',
                 "idx og url")
    h = set_canonical(h, "https://dtbrief.com/learn/")
    h = set_share_image(h, GENERIC_OG)
    h = sub_once(h, r'\{"@context":"https://schema\.org".*?\}\n    </script>',
                 '{"@context":"https://schema.org","@type":"WebPage",'
                 '"name":"Learning Center","url":"https://dtbrief.com/learn/"}\n    </script>',
                 "idx json-ld")
    h = sub_once(h, r'<title>[^<]*</title>',
                 '<title>Learning Center &mdash; Daily Tech Briefing</title>',
                 "idx title")
    h = sub_once(h, r'<div class="sr-mast-date">.*?</div>',
                 '<div class="sr-mast-date">'
                 '<strong>Learning Center</strong>'
                 '<span>One technology, explained in plain English</span>'
                 '</div>', "idx masthead meta")

    def watch_item(e):
        return ('            <li>\n'
                '              <span class="w-label">%s &middot; %s</span>\n'
                '              <span><a href="%s.html"><strong>%s</strong></a>'
                ' &mdash; %s</span>\n'
                '            </li>' % (e["date_long"], e["read_time"],
                                       e["slug"], e["title"], e["deck_short"]))

    article = ['      <article>',
               '        <div class="dateline-row">',
               '          <span class="kicker">Learning Center</span>',
               '        </div>',
               '',
               '        <h1>Learning Center</h1>',
               '',
               '        <p class="deck">One technology from the Daily Tech '
               'Briefing, explained in plain English. A new lesson every day '
               '&mdash; no jargon, no hype, just what it is, how it works, '
               'and why it matters. Browse by topic below.</p>',
               '']
    # Latest lesson up top (Pepe, Dec 14, 2026): today's lesson used to
    # sit buried in its topic group with an unlinked hero — clicking
    # Learning Center showed no obvious today's post. Linked title
    # block + linked hero, before the topic sections.
    article += ['        <section class="latest-lesson" '
                'aria-label="Today&rsquo;s lesson">',
                '          <span class="w-label">Today&rsquo;s lesson '
                '&middot; %s &middot; %s</span>'
                % (latest["date_long"], latest["read_time"]),
                '          <h2><a href="%s.html"><strong>%s</strong></a></h2>'
                % (latest["slug"], latest["title"]),
                '          <p>%s</p>' % latest["deck_short"],
                '          <a class="read-latest" href="%s.html">'
                'Read today&rsquo;s lesson &rarr;</a>' % latest["slug"],
                '        </section>',
                '']
    hero = latest.get("hero")
    if hero:
        hero = dict(hero)
        hero["alt"] = hero.get("index_alt", hero["alt"])
        hero["caption"] = hero.get("index_caption", hero["caption"])
        fig = figure_html(hero)
        fig = fig.replace('<figure class="figure">',
                          '<figure class="figure">\n'
                          '          <a href="%s.html">' % latest["slug"], 1)
        fig = fig.replace('</figcaption>',
                          '</figcaption>\n          </a>', 1)
        article.append(fig)
        article.append('')
    article += ['        <div class="byline">',
                '          <span class="who">Daily Tech Briefing</span>',
                '          <span class="dot" aria-hidden="true"></span>',
                '          <span>Updated every weekday</span>',
                '        </div>',
                '',
                # Learning Paths (Pepe, Dec 14, 2026): public agentic-AI
                # journey section, linked from Learning Center.
                '        <section class="latest-lesson" '
                'aria-label="Learning Paths">',
                '          <span class="w-label">Learning Paths</span>',
                '          <h2><a href="../paths/"><strong>Learning '
                'Agentic AI, in Public</strong></a></h2>',
                '          <p>My 16-week path to cloud consultant in '
                'agentic AI &mdash; the plan, the study guide, the '
                'videos, and my progress. Free resources only.</p>',
                '          <a class="read-latest" href="../paths/">'
                'Follow the path &rarr;</a>',
                '        </section>',
                '']
    # Grouped by topic (Dec 12, 2026): newest first inside each group.
    topics = lesson_topics()
    groups = {}
    for e in registry:
        topic = e.get("topic") or topics.get(e["slug"]) or "More lessons"
        groups.setdefault(topic, []).append(e)
    ordered = [t for t in TOPIC_ORDER if t in groups]
    ordered += sorted(t for t in groups
                      if t not in TOPIC_ORDER and t != "More lessons")
    if "More lessons" in groups:
        ordered.append("More lessons")
    for num, topic in enumerate(ordered, 1):
        tid = re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")
        article += ['        <section aria-labelledby="topic-%s">' % tid,
                    '          <h2 id="topic-%s"><span class="num">%d</span> %s</h2>'
                    % (tid, num, topic),
                    '          <ul class="watch">']
        for e in groups[topic]:
            article.append(watch_item(e))
        article += ['          </ul>',
                    '        </section>',
                    '']
    how_num = len(ordered) + 1
    article += ['        <section aria-labelledby="how">',
                '          <h2 id="how"><span class="num">%d</span> How it works</h2>'
                % how_num,
                '          <p>Every weekday, the briefing picks one technology '
                'from that day&rsquo;s news &mdash; a model, a chip, a protocol, '
                'a product &mdash; and explains it from zero: what it is, how '
                'it works, and why it matters. Lessons build on each other, '
                'and every one links back to the briefing it came from.</p>',
                '          <p>A new lesson lands here every weekday. Start with '
                'the latest above, or come back tomorrow for the next one.</p>',
                '        </section>',
                '',
                '        <div class="source-card">',
                '          <div class="sc-label">New here?</div>',
                '          <p>The Learning Center is the classroom next to the '
                'newsroom. The <a href="../index.html">Daily Tech Briefing</a> '
                'tells you what happened today; this is where you learn the '
                'technology behind it.</p>',
                '        </div>',
                '',
                '        ' + newsletter_block(),
                '      </article>']
    h = sub_once(h, r'      <article>.*?</article>', "\n".join(article),
                 "idx article")
    # Footer: same note as build_lesson — the shared site footer is
    # inherited from the template unchanged.
    return h


def regen_sitemap_feed():
    """Regenerate sitemap.xml + feed.xml (Dec 12, 2026 fix).

    The daily run regenerates both in step 9, before the day's lesson is
    built in step 10 — so the newest lesson was always missing from the
    sitemap and feed until the next day. Regenerating here, right after
    the lesson lands, closes the gap at the source. The step-10 push
    should include sitemap.xml and feed.xml."""
    here = os.path.dirname(os.path.abspath(__file__))
    for script in ("build-glossary.py", "build-sitemap.py",
                   "build-feed.py", "build-news-sitemap.py"):
        subprocess.run([sys.executable, os.path.join(here, script)],
                       check=True)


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


def _add_related(path):
    """'Keep learning' related-lessons block (Dec 12, 2026).

    Delegates to tools/add-related-lessons.py so the markup and the
    same-topic-first selection live in one place.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "add_related_lessons",
        os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "add-related-lessons.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    print("related: %s" % mod.process(path))


def _add_seo_links(path):
    """SEO pilot (Dec 27, 2026): 'Where this appears in the news'
    module via tools/seo-internal-links.py lesson mode."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "seo_internal_links",
        os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "seo-internal-links.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    print("seo-links: %s" % mod.lesson_mode(path))


def _add_breadcrumbs(path):
    """BreadcrumbList JSON-LD (Pepe approved Dec 12, 2026).

    Delegates to tools/add-breadcrumbs.py so the markup lives in one
    place.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "add_breadcrumbs",
        os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "add-breadcrumbs.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    print("breadcrumbs: %s" % mod.process(path))


def main():
    if len(sys.argv) == 2 and sys.argv[1] == "--reindex":
        registry = load_registry()
        assert registry, "registry is empty"
        html = build_index(registry)
        with open(os.path.join(LEARN_DIR, "index.html"), "w",
                  encoding="utf-8") as f:
            f.write(html)
        print("rebuilt learn/index.html from %d lessons" % len(registry))
        regen_sitemap_feed()
        return 0
    if len(sys.argv) != 2:
        print("usage: build-lesson.py <lesson-json> | --reindex",
              file=sys.stderr)
        return 2
    lesson = json.load(open(sys.argv[1], encoding="utf-8"))
    os.makedirs(LEARN_DIR, exist_ok=True)
    html = build_lesson(lesson)
    out = os.path.join(LEARN_DIR, lesson["slug"] + ".html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    _add_byline(out)
    _add_related(out)
    _add_breadcrumbs(out)
    registry = load_registry()
    entry = {"date": lesson["date"], "date_long": lesson["date_long"],
             "slug": lesson["slug"], "title": lesson["title"],
             "deck_short": lesson["deck_short"],
             "read_time": lesson["read_time"], "hero": lesson.get("hero"),
             "topic": lesson.get("topic"),
             # Key terms ride in the registry so build-glossary.py can
             # merge every lesson's terms into the Glossary (Pepe,
             # Dec 21, 2026). Store = tools/lessons.json "terms" field.
             "terms": lesson.get("terms") or []}
    registry = [e for e in registry if e["slug"] != lesson["slug"]]
    registry.insert(0, entry)
    registry.sort(key=lambda e: e["date"], reverse=True)
    save_registry(registry)
    _add_seo_links(out)
    idx = build_index(registry)
    with open(os.path.join(LEARN_DIR, "index.html"), "w",
              encoding="utf-8") as f:
        f.write(idx)
    print("built learn/%s.html (%d chars); index rebuilt from %d lessons"
          % (lesson["slug"], len(html), len(registry)))
    regen_sitemap_feed()
    return 0


if __name__ == "__main__":
    sys.exit(main())
