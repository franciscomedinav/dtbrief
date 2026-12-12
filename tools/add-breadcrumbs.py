#!/usr/bin/env python3
"""Insert/refresh BreadcrumbList JSON-LD on article pages.

Approved by Pepe Dec 12, 2026 (SEO leftovers, point 8). Applies to
article pages only: posts/, learn/, takes/ (never index pages).

Usage:
  python3 tools/add-breadcrumbs.py posts/<page>.html [more pages...]
  python3 tools/add-breadcrumbs.py --all   # backfill every article page

Idempotent: the block lives between HTML comment markers
(<!-- breadcrumbs --> ... <!-- /breadcrumbs -->); re-running refreshes
it in place, never duplicates it.

Trail: Home (https://dtbrief.com/) -> section -> article. Section
names/URLs are the site nav's own: Briefing links to the homepage
(index.html), Learning Center to /learn/, Editor's Take to /takes/.
The article item is the page <h1> with the canonical as its URL.
"""
import glob
import html as html_mod
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOCK_RE = re.compile(r"[ ]*<!-- breadcrumbs -->.*?<!-- /breadcrumbs -->\n?", re.S)
SECTIONS = {
    "posts": ("Briefing", "https://dtbrief.com/"),
    "learn": ("Learning Center", "https://dtbrief.com/learn/"),
    "takes": ("Editor's Take", "https://dtbrief.com/takes/"),
}


def clean_text(raw):
    text = re.sub(r"<[^>]+>", " ", raw)
    text = html_mod.unescape(text).replace("\xa0", " ")
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s+([.,;:!?])", r"\1", text)
    return text


def build_schema(path, h):
    section = os.path.basename(os.path.dirname(os.path.abspath(path)))
    name, section_url = SECTIONS[section]
    m = re.search(r"<h1[^>]*>(.*?)</h1>", h, re.S | re.I)
    title = clean_text(m.group(1)) if m else os.path.basename(path)
    m = re.search(r'<link rel="canonical" href="([^"]+)"', h)
    url = m.group(1) if m else (
        "https://dtbrief.com/%s/%s" % (section, os.path.basename(path)))
    items = [("Home", "https://dtbrief.com/"),
             (name, section_url),
             (title, url)]
    return {"@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1,
                 "name": item_name, "item": item_url}
                for i, (item_name, item_url) in enumerate(items)]}


def block_html(schema):
    return ("    <!-- breadcrumbs -->\n"
            '    <script type="application/ld+json">\n    '
            + json.dumps(schema, ensure_ascii=False,
                         separators=(",", ":"))
            + "\n    </script>\n"
            "    <!-- /breadcrumbs -->\n")


def process(path):
    """Add/refresh the block on one page. Returns a status string."""
    section = os.path.basename(os.path.dirname(os.path.abspath(path)))
    if section not in SECTIONS or os.path.basename(path) == "index.html":
        return "skipped (not an article page): %s" % path
    with open(path, encoding="utf-8") as f:
        h = f.read()
    block = block_html(build_schema(path, h))
    if BLOCK_RE.search(h):
        new = BLOCK_RE.sub(lambda m: block, h, count=1)
        action = "refreshed"
    else:
        assert "</head>" in h, "no </head> in %s" % path
        new = h.replace("</head>", block + "  </head>", 1)
        action = "added"
    if new != h:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)
    else:
        action = "unchanged"
    return "%s: %s" % (action, os.path.relpath(path, ROOT))


def main(argv):
    if argv == ["--all"]:
        paths = []
        for section in ("posts", "learn", "takes"):
            paths += sorted(glob.glob(
                os.path.join(ROOT, section, "20*.html")))
    elif argv:
        paths = argv
    else:
        print("usage: add-breadcrumbs.py <page.html> [...] | --all",
              file=sys.stderr)
        return 2
    for path in paths:
        print(process(path))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
