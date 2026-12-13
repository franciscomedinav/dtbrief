#!/usr/bin/env python3
"""Regenerate the DTBrief press & media kit page (dtbrief.com/press/)
(Pepe, Dec 5, 2026).

An application asset for event media accreditation — not in the main
nav. The page inherits the archive.html shell, the same
inherit-the-shell pattern build-takes.py / build-events.py use, with
local links rewritten one level up (../) because the page lives in
press/. Facts only — no audience numbers beyond the one documented
LinkedIn reach line.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHELL_SRC = os.path.join(ROOT, "archive.html")
OUT_DIR = os.path.join(ROOT, "press")


def _load_topnav():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "set_topnav", os.path.join(ROOT, "tools", "set-topnav.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TOPNAV = _load_topnav()

EXTRA_CSS = """
      .pk-card {
        border: 1px solid var(--rule);
        border-left: 4px solid #0090C8;
        background: var(--card);
        border-radius: 14px;
        padding: 18px 20px;
        margin: 0 0 16px;
      }
      .pk-card h2 {
        font-family: "Sora", sans-serif; font-size: 20px;
        line-height: 1.3; margin: 0 0 8px;
      }
      .pk-card p { color: var(--ink-soft); line-height: 1.6; margin: 0 0 10px; }
      .pk-card p:last-child { margin-bottom: 0; }
      .pk-card a { color: var(--accent); font-weight: 600; text-decoration: none; }
      .pk-list { margin: 0; padding: 0; list-style: none; }
      .pk-list li {
        color: var(--ink-soft); line-height: 1.55; padding: 7px 0;
        border-bottom: 1px solid var(--rule);
      }
      .pk-list li:last-child { border-bottom: none; }
      .pk-list a { color: var(--accent); font-weight: 600; text-decoration: none; }
      .pk-list .pk-what { color: var(--ink-faint); }
      .pk-body p { color: var(--ink-soft); line-height: 1.7; margin: 0 0 14px; font-size: 16.5px; }
      .pk-body a { color: var(--accent); }
"""

BAND = """
        <div class="nl-band">
          <div class="nl-h nl-h-sm">The Daily Tech Briefing, in your inbox by 7 AM</div>
          <p class="nl-p">Weekday mornings: the 8&ndash;10 tech stories that matter, explained in plain English in about 4 minutes. Friday at noon: Melody and Ted discuss the week. Free, no spam, unsubscribe anytime.</p>
          <form class="nl-form" data-nl-form><input type="email" name="email" required placeholder="you@example.com" aria-label="Email address"><button type="submit" class="nl-btn">Subscribe</button><p class="nl-msg" role="status" aria-live="polite"></p></form>
          <div class="nl-more"><a href="/subscribe/">See what you get &rarr;</a></div>
        </div>
"""

SPOTIFY = "https://open.spotify.com/show/2ssu27PcFaDaeQkVqPz9ls"
APPLE = "https://podcasts.apple.com/us/podcast/daily-tech-briefing/id6822945922"
LINKEDIN = "https://www.linkedin.com/in/francisco-medina-42778320"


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
        ("<strong>Archive</strong>", "<strong>Press &amp; Media</strong>"),
        ("Every story, newest first", "Media kit &amp; accreditation"),
    ]
    for old, new in swaps:
        assert old in top, "shell anchor missing: %r" % old
        top = top.replace(old, new)
    for old, new in (('href="favicon.svg"', 'href="../favicon.svg"'),):
        assert old in top, "shell anchor missing: %s" % old
        top = top.replace(old, new)
    top = TOPNAV.apply_to_html(top, "../", "press")
    assert "</style>" in top
    top = top.replace("</style>", EXTRA_CSS + "    </style>", 1)
    fmark = "    <!-- site-footer -->"
    assert fmark in shell_html, "site footer not found in archive.html shell"
    tail = fmark + shell_html.split(fmark, 1)[1]
    tail = re.sub(r'href="(?!https?:|//|#|mailto:)([^"]+)"',
                  r'href="../\1"', tail)
    tail = tail.replace('  <script src="search.js" defer></script>\n', "")
    return top, tail


def page():
    title = "Press & Media — Daily Tech Briefing"
    desc = ("The DTBrief media kit: what the Daily Tech Briefing "
            "publishes, who edits it, and how event organizers and "
            "press offices can reach the editor.")
    top, tail = shell(title, desc, "https://dtbrief.com/press/")
    parts = [top]
    parts.append('      <article class="pk-body">\n')
    parts.append('        <div class="dateline-row">\n'
                 '          <span class="kicker" style="color:#0090C8;">Press &amp; Media</span>\n'
                 '        </div>\n')
    parts.append('        <h1>Press &amp; <span class="money">Media.</span></h1>\n')
    parts.append('        <p class="deck">DTBrief is the Daily Tech '
                 'Briefing &mdash; a daily tech news briefing published '
                 'every weekday from Haddonfield, New Jersey, as a '
                 'website and a podcast. This page is our media kit: '
                 'what we publish, who edits it, and how to reach '
                 'us.</p>\n')
    parts.append('        <div class="byline">\n'
                 '          <span class="who">Francisco Medina, Editor</span>\n'
                 '          <span class="dot" aria-hidden="true"></span>\n'
                 '          <span><a href="mailto:fmedina@dtbrief.com">fmedina@dtbrief.com</a></span>\n'
                 '        </div>\n')

    parts.append('        <section class="pk-card">\n'
                 '          <h2>What DTBrief is</h2>\n'
                 '          <p>Every weekday morning, DTBrief scans the '
                 'overnight tech news from the major outlets, publishes '
                 'the top stories in plain English on this site, and '
                 'releases them as the <strong>Daily Tech Briefing</strong> '
                 'podcast &mdash; 53+ episodes since October 2026, on '
                 'Spotify and Apple Podcasts. Every story links back to '
                 'the original reporting, and the whole production is '
                 'logged in public in our <a href="../newsroom/">Newsroom</a>.</p>\n'
                 '        </section>\n')

    parts.append('        <section class="pk-card">\n'
                 '          <h2>What we publish</h2>\n'
                 '          <ul class="pk-list">\n'
                 '            <li><a href="../">The Briefing</a> <span class="pk-what">&mdash; the day&rsquo;s top tech stories, every weekday</span></li>\n'
                 '            <li><a href="../learn/">Learning Center</a> <span class="pk-what">&mdash; one technology from the briefing, explained in plain English, every day</span></li>\n'
                 '            <li><a href="../takes/">The Editor&rsquo;s Take</a> <span class="pk-what">&mdash; opinion: a notable letter, essay or report, and the editor&rsquo;s answer to it</span></li>\n'
                 '            <li><a href="../events/">Tech Events</a> <span class="pk-what">&mdash; the major shows and conferences, tracked and covered</span></li>\n'
                 '          </ul>\n'
                 '        </section>\n')

    parts.append('        <section class="pk-card">\n'
                 '          <h2>The editor</h2>\n'
                 '          <p><strong>Francisco Medina</strong> &mdash; '
                 'Editor. Founder and editor of DTBrief; an IT leader '
                 'with 25+ years in the field, formerly a director of '
                 'IT. He decides what the briefing covers and signs '
                 'off on every edition. Our masthead is on the '
                 '<a href="../newsroom/">Newsroom</a> page, and our '
                 '<a href="../standards.html">editorial standards</a> '
                 'are public.</p>\n'
                 '          <p>Press and media inquiries: '
                 '<a href="mailto:fmedina@dtbrief.com">fmedina@dtbrief.com</a> '
                 '&middot; <a href="%s" target="_blank" rel="noopener">LinkedIn</a></p>\n'
                 '        </section>\n' % LINKEDIN)

    parts.append('        <section class="pk-card">\n'
                 '          <h2>Listen &amp; follow</h2>\n'
                 '          <ul class="pk-list">\n'
                 '            <li><a href="../">dtbrief.com</a> <span class="pk-what">&mdash; the site</span></li>\n'
                 '            <li><a href="%s" target="_blank" rel="noopener">Spotify</a> <span class="pk-what">&mdash; Daily Tech Briefing podcast</span></li>\n'
                 '            <li><a href="%s" target="_blank" rel="noopener">Apple Podcasts</a> <span class="pk-what">&mdash; Daily Tech Briefing podcast</span></li>\n'
                 '            <li><a href="https://x.com/dtbrief" target="_blank" rel="noopener">X (@dtbrief)</a> <span class="pk-what">&mdash; daily posts and lessons</span></li>\n'
                 '          </ul>\n'
                 '        </section>\n' % (SPOTIFY, APPLE))

    parts.append('        <section class="pk-card">\n'
                 '          <h2>Coverage &amp; events</h2>\n'
                 '          <p>Our coverage interests: <strong>AI, '
                 'cloud, consumer tech and cybersecurity</strong>.</p>\n'
                 '          <p>DTBrief covers the major tech events '
                 'and applies for media accreditation to attend and '
                 'report in person. A recent Editor&rsquo;s Take on '
                 'LinkedIn reached 12,638 impressions in its first '
                 'day. Event organizers and press offices can reach '
                 'the editor any time at '
                 '<a href="mailto:fmedina@dtbrief.com">fmedina@dtbrief.com</a>.</p>\n'
                 '        </section>\n')

    parts.append(BAND)
    parts.append('      </article>\n    </div>\n\n')
    parts.append(tail)
    page_html = "".join(parts)
    assert "cloudflareinsights" in page_html, "analytics beacon missing"
    return page_html


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    p = page()
    out = os.path.join(OUT_DIR, "index.html")
    open(out, "w", encoding="utf-8").write(p)
    print("press/index.html written: %d bytes" % len(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
