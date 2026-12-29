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


BLUE_SCRIPT = """<script>(function(){var s=document.currentScript.previousElementSibling;if(!s)return;try{var d=new Intl.DateTimeFormat('en-CA',{timeZone:'America/New_York',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());if(d<'2026-12-17'||d>'2027-01-09'){s.remove();return;}if(d>='2027-01-04'){var l=s.querySelector('[data-ces-label]');if(l)l.textContent='Live coverage';}}catch(e){}var items=s.querySelectorAll('[data-ces-headline]');if(items.length<2)return;var i=0,timer=null;function show(n){i=(n+items.length)%items.length;items.forEach(function(el,j){el.hidden=j!==i;});}function stop(){if(timer){clearInterval(timer);timer=null;}}function start(){stop();if(window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches)return;timer=setInterval(function(){show(i+1);},6000);}var p=s.querySelector('[data-ces-prev]'),x=s.querySelector('[data-ces-next]');if(p)p.addEventListener('click',function(){show(i-1);start();});if(x)x.addEventListener('click',function(){show(i+1);start();});s.addEventListener('mouseenter',stop);s.addEventListener('mouseleave',start);s.addEventListener('focusin',stop);s.addEventListener('focusout',start);start();})();</script>"""

BLUE_HEADLINES = (
    "CES 2027 Media Days Jan 4&ndash;5, show floor Jan 6&ndash;9",
    "DTBrief special coverage Jan 4&ndash;9, online from New Jersey",
    "Follow it at dtbrief.com/ces-2027",
)


def strip_html(prefix="", inner_class="sr-wrap", date=None, indent="    ",
               variant=None):
    """The strip markup + date-guard script, or "" outside the window.

    prefix: relative path back to site root ('' homepage/root pages,
    '../' one level down, '../../' paths/week-N). inner_class: the
    container class — 'sr-wrap' on the homepage/standalone pages,
    'ces-strip-inner' on inner pages (aligned to the 1080px header
    container; styled in tools/set-topnav.py). date: YYYY-MM-DD the
    gating is evaluated against (homepage JSON date); default today ET.
    variant="blue" (Pepe, Dec 29, 2026): SITEWIDE breaking-style
    blue band, inside the layout width (the caller places it inside
    .sr-wrap / .srm-inner; no nested wrap, no full-viewport
    breakout), darker label segment ("CES 2027", switching to
    "Live coverage" Jan 4–9), three verified rotating headlines
    with prev/next. The thin variant is legacy only. Both variants
    remove themselves after Jan 9, 2027.
    """
    d = date or today_et()
    if not (START <= d <= END):
        return ""
    if variant == "blue":
        label = "Live coverage" if d >= LIVE_FROM else "CES 2027"
        i = indent
        headlines = "\n".join(
            f'{i}      <a data-ces-headline href="{prefix}ces-2027/"'
            f'{" hidden" if n else ""}>{h}</a>'
            for n, h in enumerate(BLUE_HEADLINES))
        return f"""{i}<!-- ces-2027-strip -->
{i}<div class="ces-blue-strip" role="region" aria-label="CES 2027 coverage">
{i}  <span class="ces-blue-label"><span class="ces-blue-dot" aria-hidden="true"></span><span data-ces-label>{label}</span></span>
{i}  <span class="ces-blue-headlines">
{headlines}
{i}  </span>
{i}  <span class="ces-blue-nav">
{i}    <button type="button" data-ces-prev aria-label="Previous CES headline">&lsaquo;</button>
{i}    <button type="button" data-ces-next aria-label="Next CES headline">&rsaquo;</button>
{i}  </span>
{i}</div>
{i}{BLUE_SCRIPT}
{i}<!-- /ces-2027-strip -->"""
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
