#!/usr/bin/env python3
"""Newsletter band copy (Dec 12, 2026, Pepe approved item 2).

Replaces the vague band promise sitewide with a specific one and adds a
"See what you get" link to /subscribe/. Idempotent: pages already carrying
the new copy are left unchanged. The Learning Paths plans page keeps its
own offer (different heading) and is skipped.

Usage: python3 tools/update-newsletter-band.py [--all | page.html ...]
"""
import glob
import os
import re
import sys

BASE = os.path.expanduser("~/workspace/dtbrief-blog")
NEW_H = "The Daily Tech Briefing, in your inbox by 7 AM"
NEW_P = ("Weekday mornings: the 8&ndash;10 tech stories that matter, "
         "explained in plain English in about 4 minutes. Saturday: the "
         "week in review. Free, no spam, unsubscribe anytime.")
OLD_H = "Get the Daily Tech Briefing in your inbox"
OLD_PS = [
    "The day&rsquo;s top tech stories in plain English &mdash; every "
    "weekday morning. Free.",
    "The day's top tech stories in plain English &mdash; every "
    "weekday morning. Free.",
]
MORE = ('<div class="nl-more"><a href="/subscribe/">'
        'See what you get &rarr;</a></div>')


def process(path):
    with open(path, encoding="utf-8") as f:
        h = f.read()
    orig = h
    changed = []
    # Standard band heading (nl-h / nl-h nl-h-sm).
    h, n = re.subn(r'(<div class="nl-h[^"]*">)%s(</div>)' % re.escape(OLD_H),
                   r'\g<1>%s\g<2>' % NEW_H, h)
    if n:
        changed.append("heading")
    for old_p in OLD_PS:
        h, n = re.subn(r'(<p class="nl-p">)%s(</p>)' % re.escape(old_p),
                       r'\g<1>%s\g<2>' % NEW_P, h)
        if n:
            changed.append("subline")
    # Homepage band (sr-newsband): h2 + p, link under the subline.
    h, n = re.subn(r'<h2>Get the briefing in your inbox</h2>',
                   '<h2>%s</h2>' % NEW_H, h)
    if n:
        changed.append("homepage heading")
        h, n2 = re.subn(
            r'(<p>The day&rsquo;s top tech stories in plain English '
            r'— every weekday morning\. Free\.</p>)',
            r'<p>%s</p>\n        <p class="nl-more-home">'
            r'<a href="/subscribe/">See what you get &rarr;</a></p>'
            % NEW_P, h)
        if n2:
            changed.append("homepage subline+link")
    # "See what you get" link after the Subscribe button, only on pages
    # whose band we just updated (or that already carry the new heading).
    if (NEW_H in h and 'class="nl-more"' not in h
            and 'class="nl-btn">Subscribe</a>' in h):
        h = h.replace('class="nl-btn">Subscribe</a>',
                      'class="nl-btn">Subscribe</a>' + MORE, 1)
        changed.append("see-what-you-get link")
    if h != orig:
        with open(path, "w", encoding="utf-8") as f:
            f.write(h)
        return "updated (%s)" % ", ".join(changed)
    return "unchanged"


def main(argv):
    if len(argv) == 2 and argv[1] == "--all":
        paths = sorted(glob.glob(os.path.join(BASE, "**", "*.html"),
                                 recursive=True))
    elif len(argv) > 1:
        paths = argv[1:]
    else:
        print(__doc__)
        return 2
    updated = 0
    for p in paths:
        r = process(p)
        if r != "unchanged":
            updated += 1
            print("%s: %s" % (os.path.relpath(p, BASE), r))
    print("band: %d updated, %d unchanged"
          % (updated, len(paths) - updated))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
