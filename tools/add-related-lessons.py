#!/usr/bin/env python3
"""'Keep learning' related-lessons block (Dec 12, 2026, Pepe item 3).

Inserts/refreshes a block of 3 related lessons on a lesson page, after
the author box and before the newsletter band, between
<!-- related-lessons --> markers. Same-topic lessons first (newest
first), then the most recent others. Topic/title/date come from
tools/lessons/*.json. Idempotent.

Usage: python3 tools/add-related-lessons.py [--all | learn/<page>.html ...]
"""
import glob
import json
import os
import re
import sys

BASE = os.path.expanduser("~/workspace/dtbrief-blog")
LESSONS_DIR = os.path.join(BASE, "tools", "lessons")
BLOCK_RE = re.compile(r"<!-- related-lessons -->.*?<!-- /related-lessons -->",
                      re.S)
AUTHOR_BOX_END = "<!-- /author-box -->"
NL_BAND_RE = re.compile(r'<div class="(?:newsletter-band nl-band|nl-band)">')


def load_lessons():
    lessons = []
    for f in sorted(glob.glob(os.path.join(LESSONS_DIR, "*.json"))):
        if "DRAFT" in os.path.basename(f):
            continue
        d = json.load(open(f, encoding="utf-8"))
        lessons.append({"slug": d["slug"], "title": d["title"],
                        "date": d["date"], "date_long": d["date_long"],
                        "topic": d.get("topic")})
    lessons.sort(key=lambda e: e["date"], reverse=True)
    return lessons


def related_for(slug, lessons, n=3):
    me = next((e for e in lessons if e["slug"] == slug), None)
    others = [e for e in lessons if e["slug"] != slug]
    if me and me.get("topic"):
        same = [e for e in others if e.get("topic") == me["topic"]]
        rest = [e for e in others if e.get("topic") != me["topic"]]
        return (same + rest)[:n]
    return others[:n]


def block_html(related):
    items = "\n".join(
        '            <li><a href="%s.html"><strong>%s</strong></a>'
        '<span class="rel-date">%s</span></li>'
        % (e["slug"], e["title"], e["date_long"]) for e in related)
    return ("<!-- related-lessons -->\n"
            '        <div class="related-lessons">\n'
            '          <div class="rel-eyebrow">Keep learning</div>\n'
            '          <ul class="rel-list">\n'
            + items + "\n"
            "          </ul>\n"
            '          <div class="rel-all">'
            '<a href="index.html">All lessons &rarr;</a> &middot; '
            '<a href="../paths/">Follow the 16-week Learning Path &rarr;</a></div>\n'
            "        </div>\n"
            "        <!-- /related-lessons -->")


def process(path, lessons=None):
    if lessons is None:
        lessons = load_lessons()
    slug = os.path.splitext(os.path.basename(path))[0]
    related = related_for(slug, lessons)
    if not related:
        return "no related lessons"
    block = block_html(related)
    with open(path, encoding="utf-8") as f:
        h = f.read()
    if BLOCK_RE.search(h):
        new = BLOCK_RE.sub(lambda _: block, h, count=1)
        action = "refreshed"
    elif AUTHOR_BOX_END in h:
        new = h.replace(AUTHOR_BOX_END,
                        AUTHOR_BOX_END + "\n        " + block, 1)
        action = "inserted after author box"
    else:
        m = NL_BAND_RE.search(h)
        if not m:
            raise ValueError("no author-box/newsletter anchor in %s" % path)
        new = h[:m.start()] + block + "\n        " + h[m.start():]
        action = "inserted before newsletter band"
    if new != h:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)
    return action


def main(argv):
    lessons = load_lessons()
    if len(argv) == 2 and argv[1] == "--all":
        paths = [os.path.join(BASE, "learn", e["slug"] + ".html")
                 for e in lessons]
    elif len(argv) > 1:
        paths = argv[1:]
    else:
        print(__doc__)
        return 2
    for p in paths:
        print("%s: %s" % (os.path.relpath(p, BASE),
                          process(p, lessons)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
