#!/usr/bin/env python3
"""Regenerate feed.xml (RSS 2.0): briefing posts + Learning Center lessons.

Posts come from search-index.json; lessons from tools/lessons.json (title,
date, slug) with the description read from each lesson page's meta
description. Items interleave by date, newest first; on a shared date the
post comes before the lesson. (Lessons added Dec 12, 2026 — the feed was
posts-only, so the evergreen half of the site never reached subscribers.)

Run after adding a post or lesson; include feed.xml in the push.
build-lesson.py also runs this after building a lesson, because the daily
run regenerates the feed before the day's lesson exists.
"""
import html
import json
import os
import re
from email.utils import format_datetime
from datetime import datetime, timezone
from xml.sax.saxutils import escape
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://dtbrief.com"
idx = json.load(open(os.path.join(ROOT, "search-index.json"), encoding="utf-8"))


def rfc822(iso):
    dt = datetime.fromisoformat(iso).replace(hour=12, tzinfo=timezone.utc)
    return format_datetime(dt)


def lesson_items():
    registry_path = os.path.join(ROOT, "tools", "lessons.json")
    if not os.path.exists(registry_path):
        return []
    items = []
    for e in json.load(open(registry_path, encoding="utf-8")):
        url = "%s/learn/%s.html" % (BASE, e["slug"])
        desc = html.unescape(e.get("deck_short", ""))
        page = os.path.join(ROOT, "learn", e["slug"] + ".html")
        if os.path.exists(page):
            m = re.search(r'<meta name="description" content="([^"]*)"',
                          open(page, encoding="utf-8").read())
            if m:
                desc = html.unescape(m.group(1))
        items.append({"date_iso": e["date"], "kind": 1, "title": e["title"],
                      "url": url, "description": desc})
    return items


entries = [{"date_iso": e["date_iso"], "kind": 0, "title": e["title"],
            "url": BASE + "/" + e["url"].lstrip("/"),
            "description": e["excerpt"]} for e in idx]
entries += lesson_items()
entries.sort(key=lambda e: (e["date_iso"], -e["kind"]), reverse=True)

items = []
for e in entries:
    items.append(
        "    <item><title>%s</title><link>%s</link><guid isPermaLink=\"true\">%s</guid>"
        "<pubDate>%s</pubDate><description>%s</description></item>"
        % (escape(e["title"]), e["url"], e["url"], rfc822(e["date_iso"]),
           escape(e["description"])))
newest = entries[0]["date_iso"] if entries else "2026-11-12"
feed = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>Daily Tech Briefing</title>
    <link>%s/</link>
    <atom:link href="%s/feed.xml" rel="self" type="application/rss+xml"/>
    <description>The day's top tech story in plain English — what happened, why it matters, and what to watch next. From dtbrief.com.</description>
    <language>en-us</language>
    <lastBuildDate>%s</lastBuildDate>
%s
  </channel>
</rss>
""" % (BASE, BASE, rfc822(newest), "\n".join(items))
open(os.path.join(ROOT, "feed.xml"), "w", encoding="utf-8").write(feed)
print("feed.xml:", len(items), "items (%d posts, %d lessons)"
      % (len(idx), len(items) - len(idx)))
