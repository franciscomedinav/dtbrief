#!/usr/bin/env python3
"""Apply CES guide exit-intent popup + guide band copy to existing
lesson pages (Layer 1+2, Dec 17, 2026). Idempotent; learn/index.html
excluded (popup is for lesson pages). New lessons get both from
tools/build-lesson.py."""
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ces_guide_popup import apply_to_html

BASE = os.path.expanduser("~/workspace/dtbrief-blog")
OLD_BAND = ("<div class=\"nl-h\">The Daily Tech Briefing, in your inbox by 7 AM</div>"
            "<p class=\"nl-p\">Weekday mornings: the 8&ndash;10 tech stories that "
            "matter, explained in plain English in about 4 minutes. Friday at "
            "noon: Melody and Ted discuss the week. Free, no spam, unsubscribe "
            "anytime.</p>")
NEW_BAND = ("<div class=\"nl-h\">Get the free CES 2027 guide + the daily briefing</div>"
            "<p class=\"nl-p\"><em>CES 2027: The 10 Announcements That Will "
            "Matter</em> (free PDF, arrives with your welcome email) plus the "
            "8&ndash;10 tech stories that matter, weekday mornings by 7 AM ET, "
            "in plain English in about 4 minutes. Free, no spam, unsubscribe "
            "anytime.</p>")


def main():
    changed = []
    for path in sorted(glob.glob(os.path.join(BASE, "learn", "*.html"))):
        if os.path.basename(path) == "index.html":
            continue
        h = open(path, encoding="utf-8").read()
        orig = h
        h, _ = apply_to_html(h)
        h = h.replace(OLD_BAND, NEW_BAND)
        if h != orig:
            open(path, "w", encoding="utf-8").write(h)
            changed.append(os.path.relpath(path, BASE))
    print("updated %d lesson pages" % len(changed))
    for c in changed:
        print(" ", c)
    return 0


if __name__ == "__main__":
    sys.exit(main())
