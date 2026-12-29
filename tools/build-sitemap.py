#!/usr/bin/env python3
"""Regenerate sitemap.xml from the site's pages (Pepe, Nov 12, 2026).
Run after adding a post or lesson; include sitemap.xml in the push."""
import glob, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://dtbrief.com"

def date_of(path):
    m = re.search(r"(\d{4}-\d{2}-\d{2})", os.path.basename(path))
    return m.group(1) if m else None

posts = sorted(glob.glob(os.path.join(ROOT, "posts", "*.html")), reverse=True)
lessons = sorted([p for p in glob.glob(os.path.join(ROOT, "learn", "*.html"))
                  if os.path.basename(p) != "index.html"], reverse=True)
newest = max([date_of(p) for p in posts + lessons if date_of(p)] or ["2026-11-12"])

entries = [("/", newest, "daily", "1.0")]
for p in posts:
    entries.append(("/posts/" + os.path.basename(p), date_of(p), "monthly", "0.8"))
entries.append(("/learn/", newest, "weekly", "0.7"))
for p in lessons:
    entries.append(("/learn/" + os.path.basename(p), date_of(p), "monthly", "0.7"))
entries.append(("/archive.html", newest, "daily", "0.5"))
# Shows section (Dec 18, 2026): weekday briefing + Friday discussion.
entries.append(("/shows/", newest, "weekly", "0.7"))
# Glossary (Dec 14, 2026): one defined term per lesson.
entries.append(("/glossary/", newest, "weekly", "0.7"))
# Learning Paths (Dec 14, 2026): agentic-AI journey section.
entries.append(("/paths/", newest, "weekly", "0.7"))
# Dec 29, 2026: /paths/ is the two-card hub; the 16-week agentic path
# lives at /paths/agentic-ai/ (week URLs unchanged); Python for AI hub.
entries.append(("/paths/agentic-ai/", newest, "weekly", "0.7"))
entries.append(("/learn/python-ai/", newest, "weekly", "0.7"))
for _n in range(1, 17):
    entries.append(("/paths/week-%d/" % _n, newest, "monthly", "0.6"))
# Subscribe page (Dec 12, 2026): the newsletter offer page.
entries.append(("/subscribe/", newest, "weekly", "0.7"))
entries.append(("/breaking/", newest, "weekly", "0.6"))
for p in sorted(glob.glob(os.path.join(ROOT, "breaking", "*.html")), reverse=True):
    if os.path.basename(p) != "index.html":
        entries.append(("/breaking/" + os.path.basename(p), date_of(p), "monthly", "0.7"))
# Events section (Nov 29, 2026): index + one page per event.
entries.append(("/events/", newest, "weekly", "0.6"))
for p in sorted(glob.glob(os.path.join(ROOT, "events", "*.html"))):
    if os.path.basename(p) != "index.html":
        entries.append(("/events/" + os.path.basename(p), newest, "weekly", "0.6"))
# Editor's Take section (Dec 5, 2026): index + one page per take.
entries.append(("/takes/", newest, "weekly", "0.6"))
for p in sorted(glob.glob(os.path.join(ROOT, "takes", "*.html"))):
    if os.path.basename(p) != "index.html":
        entries.append(("/takes/" + os.path.basename(p), date_of(p) or newest, "monthly", "0.6"))
# From the Source pilot (Dec 10, 2026): company announcements, filtered.
entries.append(("/from-the-source/", newest, "daily", "0.6"))
# Newsroom (Dec 12, 2026 fix): public page, was missing from the sitemap.
entries.append(("/newsroom/", newest, "weekly", "0.6"))
# Spanish portfolio (Dec 9, 2026): standalone page, was missing too.
entries.append(("/es/", "2026-12-09", "monthly", "0.4"))
# Spanish pilot (Dec 12, 2026): lessons archive + Saturday recap.
entries.append(("/es/aprende/", newest, "weekly", "0.7"))
for p in sorted(glob.glob(os.path.join(ROOT, "es", "aprende", "*.html")),
                reverse=True):
    if os.path.basename(p) != "index.html":
        entries.append(("/es/aprende/" + os.path.basename(p),
                        date_of(p), "monthly", "0.7"))
for p in sorted(glob.glob(os.path.join(ROOT, "es", "posts", "*.html")),
                reverse=True):
    entries.append(("/es/posts/" + os.path.basename(p),
                    date_of(p), "monthly", "0.8"))
# Learning Paths plans (Dec 12, 2026 fix): real public pages.
for p in sorted(glob.glob(os.path.join(ROOT, "plans", "*.html"))):
    entries.append(("/plans/" + os.path.basename(p), "2026-12-10",
                    "monthly", "0.5"))
# Press & media kit page (Dec 5, 2026): an accreditation asset, not in the nav.
entries.append(("/press/", "2026-12-05", "monthly", "0.4"))
# Professional pack (Nov 14, 2026): sections + trust pages.
entries.append(("/sections/", newest, "weekly", "0.6"))
for slug in ["ai", "chips", "big-tech", "business", "security"]:
    entries.append(("/sections/%s.html" % slug, newest, "weekly", "0.6"))
for page in ["privacy", "terms", "contact", "advertise", "standards"]:
    entries.append(("/%s.html" % page, "2026-11-14", "monthly", "0.4"))
# Editor's Code of Ethics (Dec 21, 2026): published at Pepe's word.
entries.append(("/ethics.html", "2026-12-21", "monthly", "0.5"))

out = ['<?xml version="1.0" encoding="UTF-8"?>',
       '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for path, lastmod, freq, prio in entries:
    out.append("  <url><loc>%s%s</loc><lastmod>%s</lastmod><changefreq>%s</changefreq><priority>%s</priority></url>"
               % (BASE, path, lastmod, freq, prio))
out.append("</urlset>")
open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("sitemap.xml:", len(entries), "URLs, newest", newest)
