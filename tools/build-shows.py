#!/usr/bin/env python3
"""Regenerate the Shows section (dtbrief.com/shows/) from tools/shows.json
(Pepe approved Dec 13, 2026; launched Dec 18, 2026 after the first
Friday Melody & Ted discussion, Ep. 65, aired).

Two shows, one feed: the weekday Daily Tech Briefing with Melody and
the Friday discussion "The Week in Tech, Discussed" with Melody & Ted
(cover B, two speech bubbles — Pepe's pick Dec 17, 2026; the PNG is a
binary and goes to assets/shows/ via the GitHub web UI only, never
push-files). Latest-episode blocks come from tools/shows.json — update
the registry when a new daily/Friday episode lands and re-run this.
Inherits the archive.html shell like build-leaders.py; the shared
masthead/nav comes from tools/set-topnav.py (Shows nav item, active
state "shows"). Styles live in /assets/v3.css (.shows-* / .sr-shows-*).
"""
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ROOT, "tools", "shows.json")
SHELL_SRC = os.path.join(ROOT, "archive.html")
OUT_DIR = os.path.join(ROOT, "shows")
ASSET_TOKEN = "20261222-2"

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


def shell(title, description, url):
    shell_html = open(SHELL_SRC, encoding="utf-8").read()
    marker = '    <div class="wrap">'
    assert marker in shell_html, "wrap marker not found in archive.html shell"
    top = shell_html.split(marker, 1)[0] + marker + "\n"
    swaps = [
        ("Archive \u2014 Daily Tech Briefing", title),
        ('content="Every story from every Daily Tech Briefing, newest first \u2014 each linked to the original reporting."',
         'content="%s"' % description),
        ('content="https://dtbrief.com/archive.html"',
         'content="%s"' % url),
        ('<link rel="canonical" href="https://dtbrief.com/archive.html" />',
         '<link rel="canonical" href="%s" />' % url),
        ("<strong>Archive</strong>", "<strong>Shows</strong>"),
        ("Every story, newest first", "One feed. Two voices."),
    ]
    for old, new in swaps:
        assert old in top, "shell anchor missing: %r" % old
        top = top.replace(old, new)
    top = top.replace('href="favicon.svg"', 'href="../favicon.svg"')
    # Fresh asset token: the .shows-* rules ship in v3.css with this
    # launch; a never-fetched token keeps clients off a stale cache.
    top = re.sub(r"/assets/v3\.(css|js)\?v=[^\"']+",
                 r"/assets/v3.\1?v=" + ASSET_TOKEN, top)
    top = TOPNAV.apply_to_html(top, "../", "shows")
    fmark = "    <!-- site-footer -->"
    assert fmark in shell_html, "site footer not found in archive.html shell"
    tail = fmark + shell_html.split(fmark, 1)[1]
    tail = re.sub(r'href="(?!https?:|//|#|mailto:)([^"]+)"',
                  r'href="../\1"', tail)
    tail = tail.replace('  <script src="search.js" defer></script>\n', "")
    tail = re.sub(r"/assets/v3\.(css|js)\?v=[^\"']+",
                  r"/assets/v3.\1?v=" + ASSET_TOKEN, tail)
    return top, tail


def card_html(show, reg, friday=False):
    latest = show["latest"]
    volt = " shows-badge-volt" if friday else ""
    kicker_cls = "shows-latest-kicker shows-latest-kicker-volt" if friday \
        else "shows-latest-kicker"
    return f"""        <article class="shows-card">
          <div class="shows-card-top">
            <img class="shows-cover" src="{esc(show['cover'])}" alt="{esc(show['cover_alt'])}" width="112" height="112" loading="lazy">
            <div>
              <span class="shows-badge{volt}">{esc(show['badge'])}</span>
              <h2>{esc(show['name'])}</h2>
              <p class="shows-hosts">with <b>{esc(show['hosts'])}</b></p>
            </div>
          </div>
          <div class="shows-card-body">
            <p>{esc(show['description'])}</p>
            <div class="shows-latest">
              <div class="{kicker_cls}">Latest &middot; Episode {latest['episode']} &middot; {esc(latest['date_label'])}</div>
              <h3><a href="{esc(latest['post_url'])}">{esc(latest['title'])}</a></h3>
              <p>{esc(latest['note'])}</p>
            </div>
            <div class="shows-btns">
              <a class="shows-btn" href="{esc(reg['spotify_show_url'])}" target="_blank" rel="noopener">&#9654; Spotify</a>
              <a class="shows-btn shows-btn-ghost" href="{esc(reg['apple_url'])}" target="_blank" rel="noopener">Apple Podcasts</a>
            </div>
          </div>
        </article>
"""


def index_page(reg):
    title = "Shows \u2014 Daily Tech Briefing"
    desc = ("Two shows, one feed: the weekday Daily Tech Briefing with "
            "Melody, and The Week in Tech, Discussed with Melody & Ted "
            "every Friday at noon ET.")
    top, tail = shell(title, desc, "https://dtbrief.com/shows/")
    def _ep(show):
        latest = show["latest"]
        return {"@type": "PodcastEpisode", "name": latest["title"],
                "episodeNumber": latest["episode"],
                "description": latest["note"],
                "url": "https://dtbrief.com/" +
                       latest["post_url"].lstrip("/").replace("../", ""),
                "partOfSeries": {"@type": "PodcastSeries",
                                 "name": show["name"],
                                 "url": "https://dtbrief.com/shows/"}}
    schema = {"@context": "https://schema.org",
              "@type": "PodcastSeries", "name": "Daily Tech Briefing",
              "url": "https://dtbrief.com/shows/",
              "author": {"@type": "Person", "name": "Francisco Medina"},
              "hasPart": [_ep(reg["daily"]), _ep(reg["friday"])]}
    top = top.replace("</head>",
                      '    <script type="application/ld+json">'
                      + json.dumps(schema, ensure_ascii=False)
                      + "</script>\n  </head>", 1)
    parts = [top]
    parts.append("""      <article>
        <div class="dateline-row">
          <span class="kicker" style="color:#0090C8;">Shows</span>
        </div>
        <h1>Briefed on weekdays. <span class="money">Argued on Fridays.</span></h1>
        <p class="deck">Two shows, one feed, edited by Francisco Medina.
        Subscribe once and both land in your podcast app.</p>
        <div class="shows-cards">
""")
    parts.append(card_html(reg["daily"], reg))
    parts.append(card_html(reg["friday"], reg, friday=True))
    parts.append("""        </div>
        <p class="shows-foot-note"><b>Same feed, both shows</b> &mdash; no
        second subscription to manage. Prefer email? The weekday briefing
        also arrives by inbox: <a href="/subscribe/">dtbrief.com/subscribe</a></p>
""")
    parts.append(BAND)
    parts.append("      </article>\n    </div>\n\n")
    parts.append(tail)
    page = "".join(parts)
    assert "cloudflareinsights" in page, "analytics beacon missing"
    assert "shows/" in page, "nav link missing"
    assert "melody-ted-cover-b.png" in page, "cover B missing"
    return page


def main():
    with open(REGISTRY, encoding="utf-8") as f:
        reg = json.load(f)
    os.makedirs(OUT_DIR, exist_ok=True)
    page = index_page(reg)
    out = os.path.join(OUT_DIR, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print("shows/index.html:", len(page), "bytes")


if __name__ == "__main__":
    main()
