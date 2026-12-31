#!/usr/bin/env python3
"""Regenerate feed.xml (RSS 2.0): briefing posts, lessons, Breaking
News and Editor's Take (Breaking/Take added Dec 31, 2026 — they never
reached RSS subscribers before).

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
from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo
from xml.sax.saxutils import escape
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://dtbrief.com"
idx = json.load(open(os.path.join(ROOT, "search-index.json"), encoding="utf-8"))


# Nominal ET publish slots (Dec 31, 2026 fix): pubDate used to be
# 12:00 UTC = 7:00 AM ET, claiming items ~2h after they existed.
# Briefing publishes ~5:00 AM ET; lessons with the morning run;
# Editor's Take Mondays 9:00 AM ET; Breaking during the day.
SLOTS = {"Briefing": time(5, 0), "Lesson": time(5, 10),
         "Editor's Take": time(9, 0), "Breaking": time(12, 0)}
ET = ZoneInfo("America/New_York")


def pub_dt(iso, kind="Briefing"):
    d = datetime.fromisoformat(iso).date()
    return datetime.combine(d, SLOTS.get(kind, time(5, 0)), tzinfo=ET)


def rfc822(iso, kind="Briefing"):
    return format_datetime(pub_dt(iso, kind).astimezone(timezone.utc))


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
        items.append({"date_iso": e["date"], "kind": "Lesson",
                      "title": e["title"], "url": url, "description": desc})
    return items


def page_info(url):
    """og:image + body text from the local page, for Flipboard-ready feed."""
    rel = url.replace(BASE + "/", "")
    path = os.path.join(ROOT, rel)
    if not os.path.exists(path):
        return None, ""
    txt = open(path, encoding="utf-8").read()
    m = re.search(r'property="og:image" content="([^"]*)"', txt)
    img = m.group(1) if m else None
    # Scope body text to the article: masthead/nav paragraphs otherwise
    # leak into every feed description (found Dec 21, 2026 — all 74 items
    # carried "DT Brief ... Dark Light Briefing Shows ..." nav text).
    art = re.search(r"<article\b[^>]*>(.*?)</article>", txt, re.S)
    scope = art.group(1) if art else txt
    # Drop scripts/styles inside the article before harvesting paragraphs.
    scope = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", " ", scope, flags=re.S)
    # <p(?:\s...)?> not <p[^>]*>: the latter also matches SVG <path ...>
    # tags and swallows everything up to the next </p> (listen-bar labels).
    paras = []
    for attrs, inner in re.findall(r"<p((?:\s[^>]*)?)>(.*?)</p>", scope, re.S):
        if re.search(r'class="[^"]*(?:nl-p|nl-msg|author-box-bio|'
                     r'lesson-video-noscript)', attrs):
            continue
        paras.append(inner)
    body = " ".join(re.sub(r"<[^>]+>", " ", p) for p in paras)
    body = html.unescape(re.sub(r"\s+", " ", body)).strip()
    return img, body


def long_desc(desc, body):
    desc = desc.strip()
    if len(desc) >= 300:
        return desc
    extra = body
    if desc and extra.startswith(desc[:60]):
        extra = extra[len(desc):].strip()
    out = (desc + " " + extra).strip()
    if len(out) > 420:
        out = out[:420].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return out


entries = [{"date_iso": e["date_iso"], "kind": e.get("type", "Briefing"),
            "title": e["title"],
            "url": BASE + "/" + e["url"].lstrip("/"),
            "description": e["excerpt"]}
           for e in idx
           if e.get("type", "Briefing") in ("Briefing", "Breaking",
                                            "Editor's Take")]
entries += lesson_items()
entries.sort(key=lambda e: pub_dt(e["date_iso"], e["kind"]), reverse=True)

items = []
for e in entries:
    img, body = page_info(e["url"])
    desc = long_desc(e["description"], body)
    enc = ""
    if img:
        local = os.path.join(ROOT, img.replace(BASE + "/", ""))
        size = os.path.getsize(local) if os.path.exists(local) else 0
        enc = '<enclosure url="%s" length="%d" type="image/jpeg"/>' % (img, size)
    cat = {"Lesson": "Artificial Intelligence", "Breaking": "Breaking News",
           "Editor's Take": "Editor's Take"}.get(e["kind"], "Technology")
    items.append(
        "    <item><title>%s</title><link>%s</link><guid isPermaLink=\"true\">%s</guid>"
        "<pubDate>%s</pubDate><dc:creator>Francisco Medina</dc:creator>"
        "<category>%s</category><description>%s</description>%s</item>"
        % (escape(e["title"]), e["url"], e["url"],
           rfc822(e["date_iso"], e["kind"]), cat, escape(desc), enc))
newest = entries[0] if entries else {"date_iso": "2026-11-12",
                                     "kind": "Briefing"}
feed = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:dc="http://purl.org/dc/elements/1.1/">
  <channel>
    <title>Daily Tech Briefing</title>
    <link>%s/</link>
    <atom:link href="%s/feed.xml" rel="self" type="application/rss+xml"/>
    <description>Weekday tech briefing in plain English: the top 8-10 stories, what happened and why it matters, plus a daily Learning Center lesson, Breaking News and the Editor's Take. Audio anchored by Melody, our AI host, edited by a human. From dtbrief.com.</description>
    <language>en-us</language>
    <lastBuildDate>%s</lastBuildDate>
%s
  </channel>
</rss>
""" % (BASE, BASE, rfc822(newest["date_iso"], newest["kind"]),
       "\n".join(items))
open(os.path.join(ROOT, "feed.xml"), "w", encoding="utf-8").write(feed)
from collections import Counter
print("feed.xml:", len(items), "items", dict(Counter(
    e["kind"] for e in entries)))
