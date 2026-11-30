#!/usr/bin/env python3
"""Rewrite the homepage "In today's episode" rundown from a post.

Usage: python3 tools/update_rundown.py posts/YYYY-MM-DD-<slug>.html <episode-number>

Replaces the homepage redesign (Nov 30, 2026), which retired the scrolling
headlines ticker: the rundown beside the hero now lists today's stories in
running order. Item 1 is the post's lead story (its <h1>, linked to the
post); the rest come from the post's "The rest of today's briefing" digest
(s4), each with its outlet credit — the same source update_ticker.py used.

The rundown items live between <!-- episode-rundown --> markers inside the
rundown <ol> in index.html; the episode label lives between
<!-- rundown-ep --> markers in the rundown <h2>. Idempotent.
"""
import re
import sys

BASE = "/home/hatch/workspace/dtbrief-blog"
INDEX = BASE + "/index.html"

ITEM_RE = re.compile(
    r'<p><a href="([^"]+)"[^>]*><strong>(.*?)</strong></a> &mdash; '
    r'([^<]*) &mdash; ([^<]+)</p>',
    re.S,
)

RUNDOWN_START = "<!-- episode-rundown -->"
RUNDOWN_END = "<!-- /episode-rundown -->"
EP_START = "<!-- rundown-ep -->"
EP_END = "<!-- /rundown-ep -->"


def extract_digest_items(post_path):
    html = open(post_path, encoding="utf-8").read()
    start = html.find('<h2 id="s4">')
    assert start != -1, "%s: no s4 digest section" % post_path
    end = html.find("<h2", start + 1)
    section = html[start:end if end != -1 else len(html)]
    items = [(m.group(2), m.group(4).strip())
             for m in ITEM_RE.finditer(section)]
    assert items, "%s: no digest items found" % post_path
    return items  # [(headline, outlet), ...]


def extract_lead(post_path):
    html = open(post_path, encoding="utf-8").read()
    m = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
    assert m, "%s: no <h1> found" % post_path
    return re.sub(r"<[^>]+>", "", m.group(1)).strip()


def rundown_html(lead_headline, post_href, items):
    out = [
        '<li><div><span class="lead-flag">Lead story</span>'
        '<span class="story"><a href="%s">%s</a></span></div></li>'
        % (post_href, lead_headline)
    ]
    for headline, outlet in items:
        out.append(
            '<li><div><span class="story">%s</span> '
            '<span class="src">&mdash; %s</span></div></li>'
            % (headline, outlet))
    return "\n            ".join(out)


def replace_region(html, start_marker, end_marker, new_inner):
    assert html.count(start_marker) == 1, "marker %s not found exactly once" % start_marker
    assert html.count(end_marker) == 1, "marker %s not found exactly once" % end_marker
    start = html.find(start_marker) + len(start_marker)
    end = html.find(end_marker)
    return html[:start] + new_inner + html[end:]


def main():
    if len(sys.argv) != 3:
        print("usage: update_rundown.py posts/YYYY-MM-DD-<slug>.html <episode-number>")
        return 2
    post_path = sys.argv[1]
    episode = sys.argv[2]
    if not post_path.startswith("/"):
        post_path = BASE + "/" + post_path
    post_href = post_path[len(BASE) + 1:]

    lead = extract_lead(post_path)
    items = extract_digest_items(post_path)
    total = 1 + len(items)

    html = open(INDEX, encoding="utf-8").read()
    html = replace_region(
        html, RUNDOWN_START, RUNDOWN_END,
        "\n            " + rundown_html(lead, post_href, items) + "\n            ")
    html = replace_region(
        html, EP_START, EP_END,
        "EP. %s &middot; %d STORIES" % (episode, total))
    open(INDEX, "w", encoding="utf-8").write(html)
    print("rundown updated: %d stories, episode %s" % (total, episode))
    return 0


if __name__ == "__main__":
    sys.exit(main())
