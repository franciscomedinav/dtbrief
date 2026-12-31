#!/usr/bin/env python3
"""Generate news-sitemap.xml (Google News sitemap, Dec 14, 2026).

Google News freshness signal: only articles published in the last
48 hours, publication name matching the site name, language en.
Scans posts/, takes/ and breaking/ (Breaking added Dec 31, 2026 —
it was missing from Google News), takes the headline from
each page's NewsArticle schema. Wired into build-lesson.py
regen_sitemap_feed() so the daily run refreshes it; robots.txt
points at it. Pepe submits https://dtbrief.com/news-sitemap.xml
once in Search Console > Sitemaps.
"""
import glob
import html as html_mod
import json
import os
import re
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://dtbrief.com"


def headline(path):
    text = open(path, encoding="utf-8").read()
    for block in re.findall(
            r'<script type="application/ld\+json">\s*(\{.*?\})\s*</script>',
            text, re.S):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        if data.get("@type") == "NewsArticle" and data.get("headline"):
            return data["headline"]
    m = re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S)
    if m:
        return html_mod.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()
    return os.path.basename(path)


# Nominal ET publish slots, matching build-feed.py.
SLOTS = {"posts": time(5, 0), "takes": time(9, 0),
         "breaking": time(12, 0)}
ET = ZoneInfo("America/New_York")


def main():
    now = datetime.now(ET)
    cutoff = now - timedelta(hours=48)
    entries = []
    for folder in ("posts", "takes", "breaking"):
        for path in sorted(glob.glob(os.path.join(ROOT, folder, "*.html")),
                           reverse=True):
            name = os.path.basename(path)
            m = re.match(r"(\d{4}-\d{2}-\d{2})-", name)
            if not m:
                continue
            day = datetime.strptime(m.group(1), "%Y-%m-%d").date()
            published = datetime.combine(day, SLOTS[folder], tzinfo=ET)
            if published < cutoff or published > now:
                continue
            entries.append((BASE + "/" + folder + "/" + name,
                            published.isoformat(), headline(path)))
    entries.sort(key=lambda e: e[1], reverse=True)
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'
             ' xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">']
    for url, date, title in entries[:1000]:
        lines += ["  <url>",
                  "    <loc>%s</loc>" % escape(url),
                  "    <news:news>",
                  "      <news:publication>",
                  "        <news:name>Daily Tech Briefing</news:name>",
                  "        <news:language>en</news:language>",
                  "      </news:publication>",
                  "      <news:publication_date>%s</news:publication_date>"
                  % date,
                  "      <news:title>%s</news:title>" % escape(title),
                  "    </news:news>",
                  "  </url>"]
    lines.append("</urlset>")
    out = os.path.join(ROOT, "news-sitemap.xml")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("news-sitemap.xml: %d articles" % len(entries))


if __name__ == "__main__":
    main()
