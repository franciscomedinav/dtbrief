#!/usr/bin/env python3
"""Shared Breaking News strip for every dtbrief.com page.

Pepe, Dec 29, 2026: the breaking strip goes sitewide, same band
design as the blue CES strip but red. One source of truth so the
homepage (tools/build-homepage-v3.py) and every inner page (via the
shared header in tools/set-topnav.py) render the identical band.

Renders only when tools/breaking-news.json has a newest live:true
item within 12 hours of published_at (ISO, ET offset; falls back
to date + exact time in time_label). Pepe, Dec 31, 2026: strip
headline (strip_headline, else headline) is capped at 70 chars —
jobs must write strip_headline <=70; builder word-truncates as a
last-resort guard so a long headline never renders in the band.
The inline script + assets/v3.js remove the band in the visitor's
browser at the 12-hour expiry (timer + visibility re-check), so
pages never rebuilt cannot keep showing stale breaking news.
Fail closed: a live item with no parseable publish time does not
render — an undated "Breaking" band costs trust.
Timestamp (Pepe, Dec 31, 2026): a real clock time, never vague
("updated evening") — "Updated h:mm AM/PM ET" from updated_at when
the item was materially updated in place, else the published_at
time; rendered smaller, under the headline. Jobs must set
updated_at (ISO ET) on every material in-place update.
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

HEADLINE_MAX = 70
SCRIPT = """<script>(function(){var s=document.currentScript.previousElementSibling;if(!s)return;var x=Date.parse(s.getAttribute('data-breaking-expires')||'');if(!x){s.remove();return;}function c(){if(Date.now()>=x)s.remove();else setTimeout(c,Math.min(x-Date.now(),2147483647));}c();document.addEventListener('visibilitychange',function(){if(!document.hidden)c();});})();</script>"""


def esc(s):
    return html.escape(str(s), quote=True)


def strip_headline(item):
    """Band headline, hard-capped at HEADLINE_MAX chars."""
    text = " ".join(str(item.get("strip_headline")
                        or item.get("headline") or "").split())
    if len(text) <= HEADLINE_MAX:
        return text
    print("breaking strip headline >%d chars, truncating: %s"
          % (HEADLINE_MAX, text), file=sys.stderr)
    cut = text[:HEADLINE_MAX - 1].rsplit(" ", 1)[0].rstrip(" ,;:")
    return cut + "…"


def _parse_iso(value):
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=ET)


def expiry_for(item):
    """12h expiry datetime, or None when no publish time is known."""
    exp = _parse_iso(item.get("expires_at"))
    if exp:
        return exp
    pub = _parse_iso(item.get("published_at"))
    if pub:
        return pub + timedelta(hours=12)
    when = item.get("time_label") or ""
    m = re.search(r"(\d{1,2}):(\d{2})\s*([AP]M)", when, re.I)
    if not m:
        return None
    try:
        day = datetime.strptime(item.get("date") or "", "%Y-%m-%d").date()
    except ValueError:
        return None
    hour = int(m.group(1)) % 12 + (12 if m.group(3).upper() == "PM" else 0)
    stamp = datetime(day.year, day.month, day.day, hour,
                     int(m.group(2)), tzinfo=ET)
    return stamp + timedelta(hours=12)


def time_text(item):
    """Real ET clock time for the band, or "" — never vague words."""
    updated = _parse_iso(item.get("updated_at"))
    if updated:
        return updated.astimezone(ET).strftime("Updated %-I:%M %p ET")
    published = _parse_iso(item.get("published_at"))
    if published:
        return published.astimezone(ET).strftime("%-I:%M %p ET")
    when = item.get("time_label") or ""
    m = re.search(r"(\d{1,2}:\d{2}\s*[AP]M(?:\s*ET)?)", when, re.I)
    return m.group(1).upper().replace("  ", " ") if m else ""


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
    when = time_text(item)
    expiry = expiry_for(item)
    if expiry is None:
        print("breaking strip has no publish time, not rendering: %s"
              % item["headline"], file=sys.stderr)
        return ""
    if (now or datetime.now(ET)) >= expiry:
        print("breaking strip expired (>12h): %s" % item["headline"],
              file=sys.stderr)
        return ""
    expires = expiry.isoformat()
    i = indent
    when_html = (f' <span class="breaking-band-time">{esc(when)}</span>'
                 if when else "")
    exp_attr = f' data-breaking-expires="{expires}"' if expires else ""
    return f"""{i}<!-- breaking-news-strip -->
{i}<div class="breaking-band-strip" role="alert"{exp_attr}>
{i}  <span class="breaking-band-label"><span class="breaking-band-dot" aria-hidden="true"></span>Breaking</span>
{i}  <span class="breaking-band-headlines"><a href="{esc(href)}"{attrs}>{esc(strip_headline(item))}</a>{when_html}</span>
{i}</div>
{i}{SCRIPT}
{i}<!-- /breaking-news-strip -->"""
