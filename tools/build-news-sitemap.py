#!/usr/bin/env python3
"""Generate news-sitemap.xml (Google News sitemap, Dec 14, 2026).

Google News freshness signal: only articles published in the last
48 hours, publication name matching the site name, language en.
Scans posts/ and takes/ (dated filenames), takes the headline from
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
from datetime import datetime, timedelta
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


def main():
    cutoff = datetime.now() - timedelta(hours=48)
    entries = []
    for folder in ("posts", "takes"):
        for path in sorted(glob.glob(os.path.join(ROOT, folder, "*.html")),
                           reverse=True):
            name = os.path.basename(path)
            m = re.match(r"(\d{4}-\d{2}-\d{2})-", name)
            if not m:
                continue
            published = datetime.strptime(m.group(1), "%Y-%m-%d")
            # Filename date is the publish date (ET morning); keep the
            # article while any part of that date is inside 48h.
            if published + timedelta(days=1) < cutoff:
                continue
            entries.append((BASE + "/" + folder + "/" + name,
                            m.group(1), headline(path)))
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
