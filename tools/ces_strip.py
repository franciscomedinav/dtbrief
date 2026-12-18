#!/usr/bin/env python3
"""Shared CES 2027 strip for every dtbrief.com page.

Pepe approved the homepage strip Dec 17, 2026 and ordered it on ALL
pages beside the front page Dec 18, 2026. One source of truth so the
homepage (tools/build-homepage-v3.py) and every inner page (via the
shared header in tools/set-topnav.py, which most section builders
import) render the identical band: same copy, same .sr-statusbar
design, same date gating.

Window: Dec 17, 2026 through Jan 9, 2027 (show wrap). Label is
"Special coverage" before the show and switches to "Live coverage"
on Jan 4, 2027. Gating is double: builders render nothing outside
the window (build date in America/New_York, or the homepage JSON
date), and a tiny inline script re-checks the visitor's ET date at
parse time — switching the label on Jan 4 and removing the strip
entirely after Jan 9 even on pages that are never rebuilt (old
posts/lessons). Removal after the Jan 9 wrap is therefore automatic;
the next rebuild of any page also drops the markup for good.
"""
import datetime

START = "2026-12-17"
LIVE_FROM = "2027-01-04"
END = "2027-01-09"

SCRIPT = """<script>(function(){var s=document.currentScript.previousElementSibling;if(!s)return;try{var d=new Intl.DateTimeFormat('en-CA',{timeZone:'America/New_York',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());if(d<'2026-12-17'||d>'2027-01-09'){s.remove();return;}if(d>='2027-01-04'){var l=s.querySelector('[data-ces-label]');if(l)l.textContent='Live coverage';}}catch(e){}})();</script>"""


def today_et():
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    except Exception:
        return datetime.date.today().isoformat()


def strip_html(prefix="", inner_class="sr-wrap", date=None, indent="    "):
    """The strip markup + date-guard script, or "" outside the window.

    prefix: relative path back to site root ('' homepage/root pages,
    '../' one level down, '../../' paths/week-N). inner_class: the
    container class — 'sr-wrap' on the homepage/standalone pages,
    'ces-strip-inner' on inner pages (aligned to the 1080px header
    container; styled in tools/set-topnav.py). date: YYYY-MM-DD the
    gating is evaluated against (homepage JSON date); default today ET.
    """
    d = date or today_et()
    if not (START <= d <= END):
        return ""
    label = "Live coverage" if d >= LIVE_FROM else "Special coverage"
    i = indent
    return f"""{i}<!-- ces-2027-strip -->
{i}<div class="sr-statusbar ces-2027-strip">
{i}  <div class="{inner_class}">
{i}    <span class="sr-live-dot" aria-hidden="true"></span>
{i}    <span>CES 2027 &middot; Jan 4&ndash;9</span>
{i}    <span class="sr-sep" aria-hidden="true">&middot;</span>
{i}    <a href="{prefix}ces-2027/"><span data-ces-label>{label}</span>: Media Days, the announcements that matter, plain English &mdash; credentialed media, covering online</a>
{i}  </div>
{i}</div>
{i}{SCRIPT}
{i}<!-- /ces-2027-strip -->"""
