#!/usr/bin/env python3
"""Link each briefing post to its same-day Learning Center lesson.

Internal-linking fix (Pepe, Dec 12, 2026): lessons linked to their post
24/24, posts linked to their specific lesson 0/36 — the daily reader was
never handed the evergreen piece. This inserts a "Today's lesson" card
(the existing .source-card module, no new CSS) right before the post's
episode-note block, wrapped in <!-- today-lesson --> markers so a later
run can swap it when the post shell is inherited by the next day's post.

Idempotent: re-running replaces the marked block; posts whose date has
no lesson in tools/lessons.json are left untouched.

Usage:
  python3 tools/link-today-lesson.py --all        # every post
  python3 tools/link-today-lesson.py posts/x.html # specific posts

The daily run should run this on the new post once the day's lesson
exists (step 10, after build-lesson.py).
"""
import glob
import html as html_mod
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ROOT, "tools", "lessons.json")
BLOCK_RE = re.compile(
    r"[ ]*<!-- today-lesson -->.*?<!-- /today-lesson -->\n", re.S)
ANCHOR = '        <div class="episode-note">'


def esc(text):
    return (html_mod.escape(text, quote=False)
            .replace("'", "&rsquo;"))


def card(lesson):
    return (
        "        <!-- today-lesson -->\n"
        '        <div class="source-card">\n'
        '          <div class="sc-label">Today&rsquo;s lesson</div>\n'
        '          <p><a href="../learn/%s.html"><strong>%s</strong></a>'
        " &mdash; %s</p>\n"
        "        </div>\n"
        "        <!-- /today-lesson -->\n"
        % (lesson["slug"], esc(lesson["title"]), lesson["deck_short"]))


def fix(path, by_date):
    name = os.path.basename(path)
    lesson = by_date.get(name[:10])
    if not lesson:
        return "no-lesson"
    html = open(path, encoding="utf-8").read()
    block = card(lesson)
    if BLOCK_RE.search(html):
        new = BLOCK_RE.sub(lambda _: block, html, count=1)
        action = "ok" if new == html else "rewrote"
    else:
        assert ANCHOR in html, "episode-note anchor missing in %s" % name
        new = html.replace(ANCHOR, block + "\n" + ANCHOR, 1)
        action = "added"
    if new != html:
        open(path, "w", encoding="utf-8").write(new)
    return action


def main(argv):
    registry = json.load(open(REGISTRY, encoding="utf-8"))
    by_date = {e["date"]: e for e in registry}
    if argv == ["--all"]:
        paths = sorted(glob.glob(os.path.join(ROOT, "posts", "*.html")))
    elif argv:
        paths = [os.path.join(ROOT, a) if not os.path.isabs(a) else a
                 for a in argv]
    else:
        print(__doc__)
        return 2
    counts = {}
    for p in paths:
        result = fix(p, by_date)
        counts[result] = counts.get(result, 0) + 1
        if result in ("added", "rewrote"):
            print("%s: %s" % (result, os.path.relpath(p, ROOT)))
    print("lesson links: %s (%d posts)" % (counts, len(paths)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
