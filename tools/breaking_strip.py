#!/usr/bin/env python3
"""Shared Breaking News strip for every dtbrief.com page.

Pepe, Dec 29, 2026: the breaking strip goes sitewide, same band
design as the blue CES strip but red. One source of truth so the
homepage (tools/build-homepage-v3.py) and every inner page (via the
shared header in tools/set-topnav.py) render the identical band.

Renders only when tools/breaking-news.json has a newest live:true
item within 12 hours of its dated time label (V16 guard: dated
label, never a bare time; stale live:true never renders on rebuild).
The inline script also removes the band in the visitor's browser
once the 12-hour expiry passes, so pages that are never rebuilt
(old posts/lessons) cannot keep showing stale breaking news.
Strip links to the DTBrief breaking post (Pepe, Dec 20, 2026),
falling back to the first source link only when no post exists.
"""
import html
import json
import os
import re
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
REGISTRY = os.path.join(HERE, "breaking-news.json")
ET = ZoneInfo("America/New_York")

SCRIPT = """<script>(function(){var s=document.currentScript.previousElementSibling;if(!s)return;var x=s.getAttribute('data-breaking-expires');if(x&&Date.now()>Date.parse(x))s.remove();})();</script>"""


def esc(s):
    return html.escape(str(s), quote=True)


def strip_html(prefix="", indent="    ", registry=None, now=None):
    """The red breaking band + expiry script, or "" when nothing live.

    prefix: relative path back to site root ('' homepage/root,
    '../' one level down, '../../' paths/week-N)."""
    try:
        reg = registry if registry is not None else json.load(
            open(REGISTRY, encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    item = next((i for i in reg.get("items", []) if i.get("live")), None)
    if not item or not item.get("headline"):
        return ""
    links = item.get("links") or []
    first = links[0] if links else {}
    href = item.get("post") or first.get("href", "breaking/")
    if href.startswith(("http://", "https://")):
        attrs = "" if (item.get("post") or first.get("site")) \
            else ' target="_blank" rel="noopener"'
    else:
        href = prefix + href.lstrip("/")
        attrs = ""
    when = item.get("time_label") or item.get("date_label") or ""
    expires = ""
    try:
        day = datetime.strptime(item.get("date") or "", "%Y-%m-%d").date()
        if when and not re.match(r"(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\b", when):
            when = day.strftime("%a ") + when
        m = re.search(r"(\d{1,2}):(\d{2})\s*([AP]M)", when or "", re.I)
        if m:
            hour = int(m.group(1)) % 12 + (12 if m.group(3).upper() == "PM" else 0)
            stamp = datetime(day.year, day.month, day.day, hour,
                             int(m.group(2)), tzinfo=ET)
            expiry = stamp + timedelta(hours=12)
            if (now or datetime.now(ET)) > expiry:
                print("breaking strip expired (>12h): %s" % item["headline"],
                      file=sys.stderr)
                return ""
            expires = expiry.isoformat()
    except (ValueError, TypeError):
        pass
    i = indent
    when_html = (f' <span class="breaking-band-time">{esc(when)}</span>'
                 if when else "")
    exp_attr = f' data-breaking-expires="{expires}"' if expires else ""
    return f"""{i}<!-- breaking-news-strip -->
{i}<div class="breaking-band-strip" role="alert"{exp_attr}>
{i}  <span class="breaking-band-label"><span class="breaking-band-dot" aria-hidden="true"></span>Breaking</span>
{i}  <span class="breaking-band-headlines"><a href="{esc(href)}"{attrs}>{esc(item["headline"])}</a>{when_html}</span>
{i}</div>
{i}{SCRIPT}
{i}<!-- /breaking-news-strip -->"""
