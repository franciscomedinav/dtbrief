#!/usr/bin/env python3
"""Person author schema + per-article og:image for posts/lessons/takes.

Dec 12, 2026 (Pepe's improvement list, items 1+2): the JSON-LD author
on every article page is Francisco Medina (Person), not the
Organization; publisher stays the Organization. Each page also gets
dateModified, description (from its meta description) and image (its
own https://dtbrief.com/assets/og/<slug>.jpg, made by
tools/make-og-image.py). Editor's Takes get a
NewsArticle block (Dec 14, 2026 Google News fix). og:image/twitter:image are pointed at the same image.

Everything is derived from the page itself (og:title, meta
description, slug date / existing datePublished), so a page that
inherited the newest post's shell gets ITS OWN headline, dates,
description and image — never the template's stale values.

Idempotent: re-running on a correct page changes nothing.

Usage:
  python3 tools/patch-article-schema.py --all          # posts+learn+takes
  python3 tools/patch-article-schema.py posts/x.html learn/y.html

Daily run: run this on the new post (and lesson, though
build-lesson.py now emits the right schema itself) after writing it,
together with tools/make-og-image.py --patch. The JPG itself is a
binary: upload it in the step-10d GitHub-web-UI stage, never via
push-files.
"""
import html as html_mod
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUTHOR = {"@type": "Person", "name": "Francisco Medina",
          "jobTitle": "Editor, Daily Tech Briefing",
          "url": "https://dtbrief.com/newsroom/"}
PUBLISHER = {"@type": "Organization", "name": "Daily Tech Briefing",
             "url": "https://dtbrief.com/",
             "logo": {"@type": "ImageObject",
                      "url": "https://dtbrief.com/assets/logo-512.png",
                      "width": 512, "height": 512}}
TYPES = {"posts": "NewsArticle", "learn": "Article", "takes": "NewsArticle"}
LD_RE = re.compile(
    r'(?P<indent>[ ]*)<script type="application/ld\+json">\n'
    r'.*?'
    r'\n[ ]*</script>', re.S)


def meta(text, pattern):
    m = re.search(pattern, text)
    return html_mod.unescape(m.group(1)).strip() if m else ""


def clean_headline(title):
    t = title.strip()
    for suffix in (" — Daily Tech Briefing", " - Daily Tech Briefing",
                   " — The Editor's Take", " — Learning Center"):
        if t.endswith(suffix):
            t = t[: -len(suffix)].strip()
    return t


def schema_for(path, text):
    rel = os.path.relpath(path, ROOT)
    folder = rel.split(os.sep)[0]
    slug = os.path.splitext(os.path.basename(path))[0]
    url = "https://dtbrief.com/%s/%s.html" % (folder, slug)
    # Headline from the page's own <h1> (the full article headline;
    # og:title is the shorter share title). A page that inherited the
    # newest post's shell has its own h1 already, so this can never
    # carry the template's stale headline.
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S)
    if h1:
        headline = html_mod.unescape(
            re.sub(r"<[^>]+>", "", h1.group(1))).strip().rstrip(".")
    else:
        headline = clean_headline(
            meta(text, r'property="og:title" content="([^"]*)"')
            or meta(text, r"<title>([^<]*)</title>"))
    description = meta(text, r'name="description" content="([^"]*)"')
    # Keep an existing datePublished/dateModified when present (a
    # rebuilt page must not lose a real modification date); otherwise
    # fall back to the slug date.
    published = meta(text, r'"datePublished"\s*:\s*"([^"]+)"') or slug[:10]
    modified = meta(text, r'"dateModified"\s*:\s*"([^"]+)"') or published
    return {
        "@context": "https://schema.org",
        "@type": TYPES[folder],
        "headline": headline,
        "description": description,
        "datePublished": published,
        "dateModified": modified,
        "author": AUTHOR,
        "publisher": PUBLISHER,
        "image": "https://dtbrief.com/assets/og/%s.jpg" % slug,
        "mainEntityOfPage": url,
    }


def fix(path):
    rel = os.path.relpath(path, ROOT)
    folder = rel.split(os.sep)[0]
    assert folder in TYPES, "not a post/lesson/take page: %s" % rel
    slug = os.path.splitext(os.path.basename(path))[0]
    text = open(path, encoding="utf-8").read()
    original = text

    # og:image + twitter:image -> the page's own share image.
    img_url = "https://dtbrief.com/assets/og/%s.jpg" % slug
    text, n1 = re.subn(r'(<meta property="og:image" content=")[^"]*(" />)',
                       r"\g<1>" + img_url + r"\g<2>", text, count=1)
    text, n2 = re.subn(r'(<meta name="twitter:image" content=")[^"]*(" />)',
                       r"\g<1>" + img_url + r"\g<2>", text, count=1)
    assert n1 == 1 and n2 == 1, "og/twitter image tags missing in %s" % rel

    block = ('    <script type="application/ld+json">\n    '
             + json.dumps(schema_for(path, text), ensure_ascii=False,
                          separators=(",", ":"))
             + '\n    </script>')
    if LD_RE.search(text):
        text = LD_RE.sub(lambda _: block, text, count=1)
        action = "updated"
    else:
        # No JSON-LD (Editor's Takes): insert after the canonical tag,
        # else after og:url.
        anchor = (re.search(r'[ ]*<link rel="canonical"[^>]*/>', text)
                  or re.search(r'[ ]*<meta property="og:url"[^>]*/>', text))
        assert anchor, "no anchor for JSON-LD in %s" % rel
        text = text[: anchor.end()] + "\n" + block + text[anchor.end():]
        action = "added"
    if text == original:
        return "ok"
    open(path, "w", encoding="utf-8").write(text)
    return action


def main(argv):
    if argv == ["--all"]:
        paths = []
        for d in TYPES:
            folder = os.path.join(ROOT, d)
            paths += [os.path.join(folder, n)
                      for n in sorted(os.listdir(folder))
                      if n.endswith(".html") and n != "index.html"]
    elif argv:
        paths = [a if os.path.isabs(a) else os.path.join(ROOT, a)
                 for a in argv]
    else:
        print(__doc__)
        return 2
    counts = {}
    for p in paths:
        result = fix(p)
        counts[result] = counts.get(result, 0) + 1
        if result != "ok":
            print("%s: %s" % (result, os.path.relpath(p, ROOT)))
    print("article schema: %s (%d pages)" % (counts, len(paths)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
