#!/usr/bin/env python3
"""Insert/refresh the visible byline row + author box on article pages.

Approved by Pepe Dec 12, 2026 (mockup: FM initials tile, "By Francisco
Medina", editor/date/read-time line; author box before the newsletter
band). Applies to article pages only: posts/, learn/, takes/ (never
index pages).

Usage:
  python3 tools/add-byline.py posts/<page>.html [more pages...]
  python3 tools/add-byline.py --all        # backfill every article page

Idempotent: both blocks live between HTML comment markers
(<!-- byline --> ... <!-- /byline -->, <!-- author-box --> ...
<!-- /author-box -->); re-running refreshes date/read-time in place.
On a page that still has the old plain <div class="byline">, that div
is replaced by the marked byline row.

Date comes from the YYYY-MM-DD filename prefix; read time from the
article word count at ~200 wpm (minimum 1). The date and read-time
stay in standalone <span> form so build-lesson.py's shell-inheritance
replacements (<span>Month D, YYYY</span>, <span>N min read</span>)
keep working when a lesson inherits the newest post's shell.

The tile is Pepe's headshot (assets/francisco-medina.jpg, 256x256 crop
of ~/workspace/profile-images/francisco-medina-headshot.jpg, supplied
Dec 12, 2026), shown as a circle via CSS border-radius.
"""
import glob
import html as html_mod
import math
import os
import re
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIO = ("Editor of the Daily Tech Briefing. I build this publication "
       "with AI every morning and put my name on every story — "
       "signal, not noise, in plain English.")
LINKEDIN = "https://www.linkedin.com/in/francisco-medina-42778320"
BEEHIIV_FALLBACK = "https://franciscos-newsletter-df7908.beehiiv.com/subscribe"

BYLINE_RE = re.compile(r"<!-- byline -->.*?<!-- /byline -->", re.S)
AUTHOR_BOX_RE = re.compile(r"<!-- author-box -->.*?<!-- /author-box -->", re.S)
OLD_BYLINE_RE = re.compile(r'<div class="byline">.*?</div>', re.S)
NL_BAND_RE = re.compile(r'<div class="(?:newsletter-band nl-band|nl-band)">')


def byline_html(date_long, read_mins):
    return (
        "<!-- byline -->\n"
        '        <div class="author-byline">\n'
        '          <img class="author-tile" src="/assets/francisco-medina.jpg"'
        ' alt="Francisco Medina" width="44" height="44" />\n'
        '          <div class="author-byline-text">\n'
        '            <div class="author-byline-name">By '
        '<a href="/newsroom/">Francisco Medina</a></div>\n'
        '            <div class="author-byline-meta">Editor, Daily Tech '
        "Briefing &middot; <span>%s</span> &middot; "
        "<span>%d min read</span></div>\n"
        "          </div>\n"
        "        </div>\n"
        "        <!-- /byline -->" % (date_long, read_mins))


def author_box_html(beehiiv_href):
    return (
        "<!-- author-box -->\n"
        '        <div class="author-box">\n'
        '          <img class="author-tile" src="/assets/francisco-medina.jpg"'
        ' alt="Francisco Medina" width="64" height="64" />\n'
        '          <div class="author-box-text">\n'
        '            <div class="author-box-eyebrow">About the author</div>\n'
        '            <div class="author-box-name">Francisco Medina</div>\n'
        '            <p class="author-box-bio">%s</p>\n'
        '            <div class="author-box-links">'
        '<a href="/newsroom/">More from Francisco</a>'
        '<span class="sep"> &middot; </span>'
        '<a href="%s" target="_blank" rel="noopener">LinkedIn</a>'
        '<span class="sep"> &middot; </span>'
        '<a href="%s" target="_blank" rel="noopener">Get the daily '
        "email</a></div>\n"
        "          </div>\n"
        "        </div>\n"
        "        <!-- /author-box -->" % (BIO, LINKEDIN, beehiiv_href))


def page_date(path, h):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})-", os.path.basename(path))
    if m:
        d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        return d.strftime("%B %-d, %Y")
    m = re.search(r'"datePublished"\s*:\s*"(\d{4})-(\d{2})-(\d{2})', h)
    if m:
        d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        return d.strftime("%B %-d, %Y")
    raise ValueError("no date derivable for %s" % path)


def read_mins(h):
    m = re.search(r"<article>(.*?)</article>", h, re.S)
    body = m.group(1) if m else h
    body = BYLINE_RE.sub(" ", body)
    body = AUTHOR_BOX_RE.sub(" ", body)
    body = OLD_BYLINE_RE.sub(" ", body)
    body = re.sub(r"<script.*?</script>", " ", body, flags=re.S)
    body = re.sub(r"<style.*?</style>", " ", body, flags=re.S)
    text = html_mod.unescape(re.sub(r"<[^>]+>", " ", body))
    words = len(text.split())
    return max(1, math.ceil(words / 200))


def process(path):
    """Insert/refresh both blocks on one article page. Returns action str."""
    with open(path, encoding="utf-8") as f:
        h = f.read()
    orig = h
    date_long = page_date(path, h)
    mins = read_mins(h)
    m = re.search(r'href="([^"]*beehiiv\.com/subscribe[^"]*)"', h)
    beehiiv = m.group(1) if m else BEEHIIV_FALLBACK

    byline = byline_html(date_long, mins)
    if BYLINE_RE.search(h):
        h = BYLINE_RE.sub(lambda _: byline, h, count=1)
        byline_action = "byline refreshed"
    elif OLD_BYLINE_RE.search(h):
        h = OLD_BYLINE_RE.sub(lambda _: byline, h, count=1)
        byline_action = "byline replaced"
    else:
        raise ValueError("no byline anchor in %s" % path)

    box = author_box_html(beehiiv)
    if AUTHOR_BOX_RE.search(h):
        h = AUTHOR_BOX_RE.sub(lambda _: box, h, count=1)
        box_action = "author-box refreshed"
    else:
        m = NL_BAND_RE.search(h)
        if not m:
            raise ValueError("no newsletter-band anchor in %s" % path)
        h = h[:m.start()] + box + "\n        " + h[m.start():]
        box_action = "author-box inserted"

    if h != orig:
        with open(path, "w", encoding="utf-8") as f:
            f.write(h)
        return "%s, %s (%s, %d min)" % (byline_action, box_action,
                                        date_long, mins)
    return "unchanged (%s, %d min)" % (date_long, mins)


def article_pages():
    pages = []
    for d in ("posts", "learn", "takes"):
        pages += sorted(glob.glob(os.path.join(ROOT, d, "*.html")))
    return [p for p in pages if not p.endswith("index.html")]


def main(argv):
    if argv == ["--all"]:
        paths = article_pages()
    elif argv:
        paths = argv
    else:
        print(__doc__)
        return 2
    errors = 0
    for p in paths:
        try:
            print("%s: %s" % (os.path.relpath(p, ROOT), process(p)))
        except Exception as e:  # keep going; report at the end
            errors += 1
            print("%s: ERROR %s" % (os.path.relpath(p, ROOT), e))
    print("%d pages, %d errors" % (len(paths), errors))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
