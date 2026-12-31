#!/usr/bin/env python3
"""Regenerate sitemap.xml from the site's pages (Pepe, Nov 12, 2026).
Run after adding a post or lesson; include sitemap.xml in the push.

Lastmod honesty (Dec 31, 2026 fix): dated articles use their filename
date. Hub/static pages use a content-hash ledger
(tools/sitemap-lastmod.json): lastmod only moves when the page's bytes
actually change, so static pages no longer get bumped to the daily run
date and rebuilt pages keep their real rebuild date. Include the ledger
in the push whenever it changes.
"""
import glob, hashlib, json, os, re
from datetime import datetime
from zoneinfo import ZoneInfo
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://dtbrief.com"
LEDGER_PATH = os.path.join(ROOT, "tools", "sitemap-lastmod.json")
TODAY = datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d")

# Seed lastmod for ledger-tracked pages the first time they are seen:
# real rebuild/launch dates, not the run date.
SEED = {
    "/press/": "2026-12-30", "/privacy.html": "2026-12-30",
    "/terms.html": "2026-12-30", "/contact.html": "2026-12-30",
    "/advertise.html": "2026-12-30", "/standards.html": "2026-12-30",
    "/ethics.html": "2026-12-30", "/subscribe/": "2026-12-30",
    "/atlas/": "2026-12-29", "/ces-2027/": "2026-12-29",
    "/leaders/": "2026-12-29", "/kit/": "2026-12-24",
    "/system/": "2026-12-23", "/es/": "2026-12-09",
    "/paths/": "2026-12-29", "/paths/agentic-ai/": "2026-12-29",
    "/learn/python-ai/": "2026-12-27", "/shows/": "2026-12-18",
    "/newsroom/": "2026-12-29",
}
SEED_PREFIX = [("/paths/week-", "2026-12-14"), ("/plans/", "2026-12-10"),
               ("/events/", "2026-11-29")]

ledger = {}
if os.path.exists(LEDGER_PATH):
    ledger = json.load(open(LEDGER_PATH, encoding="utf-8"))


def date_of(path):
    m = re.search(r"(\d{4}-\d{2}-\d{2})", os.path.basename(path))
    return m.group(1) if m else None


def file_for(url_path):
    rel = url_path.lstrip("/")
    if url_path == "/":
        return os.path.join(ROOT, "index.html")
    if url_path.endswith("/"):
        return os.path.join(ROOT, rel, "index.html")
    return os.path.join(ROOT, rel)


def tracked_lastmod(url_path, seed=None):
    """Lastmod from the hash ledger; bumps only on real content change."""
    path = file_for(url_path)
    digest = ""
    if os.path.exists(path):
        # Hash page content, not chrome: header/footer/scripts and asset
        # version tokens change sitewide (strips, footer regroups) and
        # must not bump every page's lastmod.
        txt = open(path, encoding="utf-8", errors="ignore").read()
        txt = re.sub(r"<(header|footer|script|style)\b[^>]*>.*?</\1>",
                     " ", txt, flags=re.S)
        txt = re.sub(r"\?v=[0-9A-Za-z-]+", "", txt)
        digest = hashlib.sha256(txt.encode("utf-8")).hexdigest()
    rec = ledger.get(url_path)
    if rec and rec.get("sha256") == digest:
        return rec["lastmod"]
    if rec and digest:
        lastmod = TODAY  # content changed since last build
    else:
        lastmod = seed or SEED.get(url_path) or next(
            (d for p, d in SEED_PREFIX if url_path.startswith(p)), TODAY)
    ledger[url_path] = {"sha256": digest, "lastmod": lastmod}
    return lastmod


posts = sorted(glob.glob(os.path.join(ROOT, "posts", "*.html")), reverse=True)
lessons = sorted([p for p in glob.glob(os.path.join(ROOT, "learn", "*.html"))
                  if os.path.basename(p) != "index.html"], reverse=True)
newest = max([date_of(p) for p in posts + lessons if date_of(p)] or ["2026-11-12"])

entries = []


def add(path, lastmod, freq, prio, seed=None):
    if lastmod is None:
        lastmod = tracked_lastmod(path, seed=seed)
    entries.append((path, lastmod, freq, prio))


add("/", None, "daily", "1.0", seed=newest)
for p in posts:
    add("/posts/" + os.path.basename(p), date_of(p), "monthly", "0.8")
add("/learn/", None, "weekly", "0.7", seed=newest)
for p in lessons:
    add("/learn/" + os.path.basename(p), date_of(p), "monthly", "0.7")
add("/archive.html", None, "daily", "0.5", seed=newest)
# Shows section (Dec 18, 2026): weekday briefing + Friday discussion.
add("/shows/", None, "weekly", "0.7")
# Glossary (Dec 14, 2026): one defined term per lesson.
add("/glossary/", None, "weekly", "0.7", seed=newest)
# Learning Paths (Dec 14, 2026): agentic-AI journey section.
add("/paths/", None, "weekly", "0.7")
# Dec 29, 2026: /paths/ is the two-card hub; the 16-week agentic path
# lives at /paths/agentic-ai/ (week URLs unchanged); Python for AI hub.
add("/paths/agentic-ai/", None, "weekly", "0.7")
add("/learn/python-ai/", None, "weekly", "0.7")
for _n in range(1, 17):
    add("/paths/week-%d/" % _n, None, "monthly", "0.6")
# Subscribe page (Dec 12, 2026; tightened Dec 30): newsletter offer.
add("/subscribe/", None, "weekly", "0.7")
# Atlas lead magnet + CES hub (Dec 29, 2026; added to sitemap Dec 31).
add("/atlas/", None, "weekly", "0.7")
add("/ces-2027/", None, "weekly", "0.7")
add("/breaking/", None, "weekly", "0.6", seed=newest)
for p in sorted(glob.glob(os.path.join(ROOT, "breaking", "*.html")), reverse=True):
    if os.path.basename(p) != "index.html":
        add("/breaking/" + os.path.basename(p), date_of(p), "monthly", "0.7")
# Events section (Nov 29, 2026): index + one page per event.
add("/events/", None, "weekly", "0.6")
for p in sorted(glob.glob(os.path.join(ROOT, "events", "*.html"))):
    # CES guide canonicalizes to the hub (Dec 31, 2026): keep it out of
    # the sitemap so search consolidates on /ces-2027/.
    if os.path.basename(p) not in ("index.html", "ces-2027.html"):
        add("/events/" + os.path.basename(p), None, "weekly", "0.6")
# Editor's Take section (Dec 5, 2026): index + one page per take.
add("/takes/", None, "weekly", "0.6", seed=newest)
for p in sorted(glob.glob(os.path.join(ROOT, "takes", "*.html"))):
    if os.path.basename(p) != "index.html":
        add("/takes/" + os.path.basename(p), date_of(p) or newest, "monthly", "0.6")
# Leaders' Desk (added to sitemap Dec 31, 2026): Friday edition.
add("/leaders/", None, "weekly", "0.6")
# From the Source pilot (Dec 10, 2026): company announcements, filtered.
add("/from-the-source/", None, "daily", "0.6", seed=newest)
# Newsroom (Dec 12, 2026 fix): public page, was missing from the sitemap.
add("/newsroom/", None, "weekly", "0.6")
# Spanish portfolio (Dec 9, 2026). /es/aprende/ removed Dec 31, 2026:
# the page does not exist (404) and Spanish is parked.
add("/es/", None, "monthly", "0.4")
# Learning Paths plans (Dec 12, 2026 fix): real public pages.
for p in sorted(glob.glob(os.path.join(ROOT, "plans", "*.html"))):
    add("/plans/" + os.path.basename(p), None, "monthly", "0.5")
# Press page (rebuilt Dec 30, 2026) + public system/kit pages.
add("/press/", None, "monthly", "0.4")
add("/kit/", None, "monthly", "0.5")
add("/system/", None, "monthly", "0.5")
# Professional pack (Nov 14, 2026; trust pages rebuilt Dec 30, 2026).
add("/sections/", None, "weekly", "0.6", seed=newest)
for slug in ["ai", "chips", "big-tech", "business", "security"]:
    add("/sections/%s.html" % slug, None, "weekly", "0.6", seed=newest)
for page in ["privacy", "terms", "contact", "advertise", "standards"]:
    add("/%s.html" % page, None, "monthly", "0.4")
# Editor's Code of Ethics (Dec 21, 2026; rebuilt Dec 30, 2026).
add("/ethics.html", None, "monthly", "0.5")

# Drop ledger rows for pages no longer in the sitemap.
live_paths = {e[0] for e in entries}
ledger = {k: v for k, v in ledger.items() if k in live_paths}
with open(LEDGER_PATH, "w", encoding="utf-8") as fh:
    json.dump(ledger, fh, indent=1, sort_keys=True)
    fh.write("\n")

out = ['<?xml version="1.0" encoding="UTF-8"?>',
       '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for path, lastmod, freq, prio in entries:
    out.append("  <url><loc>%s%s</loc><lastmod>%s</lastmod><changefreq>%s</changefreq><priority>%s</priority></url>"
               % (BASE, path, lastmod, freq, prio))
out.append("</urlset>")
open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("sitemap.xml:", len(entries), "URLs, newest", newest,
      "| ledger-tracked:", len(ledger))
