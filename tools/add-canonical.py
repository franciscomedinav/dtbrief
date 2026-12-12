#!/usr/bin/env python3
"""Ensure every page carries <link rel="canonical"> equal to its og:url.

Canonical fix (Pepe, Dec 12, 2026): the site had zero canonical tags and
the homepage drew traffic under both / and /index.html. Every page's
og:url already holds its clean URL, so the canonical mirrors it; the
homepage canonical is https://dtbrief.com/ and /index.html folds into it.

Idempotent: inserts the tag right after the og:url line when absent,
rewrites it when present with a different value, no-ops when correct.
Pages without og:url (404.html) get the URL derived from their path.

Usage:
  python3 tools/add-canonical.py --all          # every site HTML page
  python3 tools/add-canonical.py posts/x.html   # specific files

The daily run should run this on the new post after writing it (the post
shell is inherited from the newest post, canonical included, with the
previous post's URL until this runs).
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://dtbrief.com"
OG_RE = re.compile(r'(?P<indent>[ ]*)<meta property="og:url" content="(?P<url>[^"]+)" />')
CANON_RE = re.compile(r'[ ]*<link rel="canonical" href="[^"]*" />\n?')


def clean_url(relpath):
    if relpath == "index.html":
        return BASE + "/"
    if relpath.endswith("/index.html"):
        return BASE + "/" + relpath[: -len("index.html")]
    return BASE + "/" + relpath


def fix(path):
    rel = os.path.relpath(path, ROOT)
    html = open(path, encoding="utf-8").read()
    m = OG_RE.search(html)
    url = m.group("url") if m else clean_url(rel)
    tag = '    <link rel="canonical" href="%s" />' % url
    existing = CANON_RE.search(html)
    if existing and existing.group(0).strip() == tag.strip():
        return "ok"
    if existing:
        html = CANON_RE.sub(tag + "\n", html, count=1)
        action = "rewrote"
    elif m:
        html = html[: m.end()] + "\n" + tag + html[m.end():]
        action = "added"
    else:
        # No og:url (404.html): anchor after the RSS alternate link,
        # else after the meta description.
        anchor = (re.search(r'[ ]*<link rel="alternate"[^>]*/>', html)
                  or re.search(r'[ ]*<meta name="description"[^>]*/>', html))
        assert anchor, "no anchor for canonical in %s" % rel
        html = html[: anchor.end()] + "\n" + tag + html[anchor.end():]
        action = "added"
    open(path, "w", encoding="utf-8").write(html)
    return action


def main(argv):
    if argv == ["--all"]:
        paths = sorted(
            p for p in glob.glob(os.path.join(ROOT, "**", "*.html"),
                                 recursive=True)
            if os.sep + "tools" + os.sep not in p)
    elif argv:
        paths = [os.path.join(ROOT, a) if not os.path.isabs(a) else a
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
    print("canonical: %s (%d pages)" % (counts, len(paths)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
