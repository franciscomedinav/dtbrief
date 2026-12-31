#!/usr/bin/env python3
"""Regenerate the Tech Events section (dtbrief.com/events/) from
tools/events.json, plus the homepage "Coming up" strip (Pepe, Nov 29, 2026).

Pages inherit the archive.html shell — the same inherit-the-shell pattern
build-breaking-archive.py uses — with local links rewritten one level up
(../) because the pages live in events/. The homepage strip lives between
<!-- events-strip --> markers in index.html, inside the homepage's
Events section; since Dec 4, 2026 (Signal Room fidelity pass) it renders
countdown-style cards: live events first, then the next upcoming dated
events, 4 cards total. The strip's day counts go stale daily, so the
weekday briefing run re-runs this script and pushes index.html with the
day's post.

Registry format: see the "note" field in tools/events.json. Times are UTC;
pages render Eastern + the event's local time from its IANA tz.
"""
import html
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ROOT, "tools", "events.json")
SHELL_SRC = os.path.join(ROOT, "archive.html")
OUT_DIR = os.path.join(ROOT, "events")
HOME = os.path.join(ROOT, "index.html")
ET = ZoneInfo("America/New_York")
# Current v3 asset token (Dec 31, 2026 search fix). Events inherit the
# archive shell, whose token can lag; normalize every event page to this
# so no visitor is stranded on cached pre-fix CSS/JS. Bump with v3 assets.
ASSET_TOKEN = "20261231-search1"
NOW = datetime.now(timezone.utc)


def _load_topnav():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "set_topnav", os.path.join(ROOT, "tools", "set-topnav.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TOPNAV = _load_topnav()

EXTRA_CSS = """
      .ev-item {
        border: 1px solid var(--rule);
        border-left: 4px solid #0090C8;
        background: var(--card);
        border-radius: 14px;
        padding: 18px 20px;
        margin: 0 0 16px;
      }
      .ev-meta {
        display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: center;
        font-family: "IBM Plex Mono", monospace;
        font-size: 11px; letter-spacing: .14em; text-transform: uppercase;
      }
      .ev-kicker { color: #0090C8; font-weight: 600; }
      .ev-date { color: var(--ink-faint); }
      .ev-chip {
        background: #0A0F1E; color: #fff; padding: 2px 8px;
        border-radius: 999px; letter-spacing: .08em; font-weight: 600;
      }
      .ev-chip.live { background: #FF5A3C; }
      .ev-item h2 {
        font-family: "Sora", sans-serif; font-size: 24px;
        line-height: 1.25; margin: 10px 0 8px;
      }
      .ev-item h2 a { color: var(--ink); text-decoration: none; }
      .ev-item h2 a:hover { text-decoration: underline; }
      .ev-item p { color: var(--ink-soft); line-height: 1.6; margin: 0 0 12px; }
      .ev-links { display: flex; flex-wrap: wrap; gap: 6px 18px; font-size: 14px; }
      .ev-links a { color: var(--accent); font-weight: 600; text-decoration: none; }
      .ev-facts {
        border: 1px solid var(--rule); background: var(--card);
        border-radius: 14px; padding: 6px 20px; margin: 0 0 20px;
      }
      .ev-facts div {
        display: flex; gap: 14px; padding: 10px 0;
        border-bottom: 1px solid var(--rule);
      }
      .ev-facts div:last-child { border-bottom: none; }
      .ev-facts dt {
        font-family: "IBM Plex Mono", monospace; font-size: 11px;
        letter-spacing: .14em; text-transform: uppercase; color: #0090C8;
        font-weight: 600; flex: 0 0 86px; padding-top: 3px;
      }
      .ev-facts dd { margin: 0; color: var(--ink-soft); line-height: 1.55; }
      .ev-sec {
        font-family: "Sora", sans-serif; font-size: 19px;
        margin: 26px 0 8px; color: var(--ink);
      }
      .ev-body p { color: var(--ink-soft); line-height: 1.65; margin: 0 0 12px; }
      .ev-body ul { color: var(--ink-soft); line-height: 1.65; margin: 0 0 12px; padding-left: 20px; }
      .ev-verified { font-size: 13px; color: var(--ink-faint); margin-top: 22px; }
/* Events index = preview events-organized transplanted 1:1
         (Pepe, Dec 28, 2026: live must look same as preview). */
      article.ev-page{max-width:960px;margin:0 auto;padding:0 0 64px;
        --ev-bg:#0A0F1E;--ev-panel:#101830;--ev-panel2:#0E1528;--ev-ink:#EDF1F8;
        --ev-muted:#A9B4CC;--ev-faint:#6E7B99;--ev-line:rgba(0,194,255,.22);
        --ev-line-soft:rgba(237,241,248,.09);--ev-signal:#00C2FF;--ev-btn:#00C2FF;
        --ev-btn-ink:#0A0F1E;--ev-signal-bg:rgba(0,194,255,.10);--ev-volt:#FFC800;
        --ev-volt-bg:rgba(255,200,0,.12);
        --ev-shadow:0 1px 2px rgba(0,0,0,.4),0 12px 32px rgba(0,0,0,.35);
        font-family:"IBM Plex Sans",system-ui,sans-serif;line-height:1.5;color:var(--ev-ink)}
      :root[data-theme="light"] article.ev-page{
        --ev-bg:#F5F5F7;--ev-panel:#FFFFFF;--ev-panel2:#F5F5F7;--ev-ink:#1D1D1F;
        --ev-muted:#424245;--ev-faint:#6E6E73;--ev-line:rgba(29,29,31,.16);
        --ev-line-soft:rgba(29,29,31,.09);--ev-signal:#0066CC;--ev-btn:#0071E3;
        --ev-btn-ink:#FFFFFF;--ev-signal-bg:rgba(0,102,204,.08);--ev-volt:#7A5C00;
        --ev-volt-bg:rgba(122,92,0,.10);
        --ev-shadow:0 1px 2px rgba(0,0,0,.05),0 8px 28px rgba(0,0,0,.06)}
      .ev-page :focus-visible{outline:3px solid var(--ev-signal);outline-offset:2px;border-radius:8px}
      .ev-intro{padding:30px 0 6px}
      .ev-kick{font-family:"IBM Plex Mono",monospace;font-size:12px;letter-spacing:.14em;
        text-transform:uppercase;color:var(--ev-signal);display:flex;align-items:center;gap:8px}
      .ev-kick::before{content:"";width:8px;height:8px;border-radius:50%;background:var(--ev-signal);
        box-shadow:0 0 0 4px var(--ev-signal-bg)}
      .ev-page h1{font-family:"Sora",sans-serif;font-weight:800;font-size:clamp(32px,5.4vw,46px);
        line-height:1.06;letter-spacing:-.02em;margin:10px 0;color:var(--ev-ink)}
      .ev-page h1 .ev-blue{color:var(--ev-signal)}
      .ev-lede{color:var(--ev-muted);font-size:16.5px;max-width:64ch;margin:0}
      .ev-intro-row{display:flex;flex-wrap:wrap;gap:10px;margin-top:16px;align-items:center}
      .ev-stats{display:flex;flex:1;flex-wrap:wrap;gap:8px}
      .ev-stat{background:var(--ev-panel);border:1px solid var(--ev-line);border-radius:99px;
        padding:8px 14px;font-size:13.5px;color:var(--ev-muted)}
      .ev-stat b{font-family:"Sora",sans-serif;font-size:15px;color:var(--ev-ink)}
      .ev-sec{margin-top:36px}
      .ev-sec-head{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 14px;margin:0 2px 12px}
      .ev-sec-head h2{font-family:"Sora",sans-serif;font-size:21px;text-transform:none;letter-spacing:-.01em;margin:0;color:var(--ev-ink)}
      .ev-sec-head span{color:var(--ev-muted);font-size:14px}
      .ev-card{background:var(--ev-panel);border:1px solid var(--ev-line);border-radius:14px;box-shadow:var(--ev-shadow)}
      .ev-ces{border-top:4px solid var(--ev-signal);padding:24px}
      .ev-ces-grid{display:grid;grid-template-columns:1.35fr .9fr;gap:24px;align-items:start}
      .ev-ces-top{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:10px;align-items:center}
      .ev-badge{background:var(--ev-signal-bg);color:var(--ev-signal);font-family:"IBM Plex Mono",monospace;
        font-size:11.5px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;padding:4px 12px;border-radius:99px}
      .ev-tag{background:var(--ev-panel2);border:1px solid var(--ev-line-soft);color:var(--ev-muted);
        border-radius:99px;padding:3px 11px;font-size:12px;font-weight:600;white-space:nowrap}
      .ev-ces h2{font-family:"Sora",sans-serif;font-size:clamp(28px,4.6vw,40px);line-height:1.05;
        letter-spacing:-.02em;margin:0 0 6px;color:var(--ev-ink)}
      .ev-ces-dates{font-family:"IBM Plex Mono",monospace;font-size:14.5px;font-weight:600;color:var(--ev-signal);margin:0 0 4px}
      .ev-where{color:var(--ev-faint);font-size:14px;margin:0 0 12px}
      .ev-expect{color:var(--ev-muted);font-size:16px;max-width:66ch;margin:0}
      .ev-expect b{color:var(--ev-ink)}
      .ev-actions{display:flex;flex-wrap:wrap;gap:10px;margin-top:20px}
      .ev-btn{display:inline-flex;align-items:center;min-height:48px;background:var(--ev-btn);color:var(--ev-btn-ink);
        font-weight:700;font-size:15px;padding:12px 22px;border-radius:99px;text-decoration:none;border:1px solid transparent}
      .ev-ghost{display:inline-flex;align-items:center;min-height:48px;background:var(--ev-panel);color:var(--ev-ink);
        border:1px solid var(--ev-line);font-weight:600;font-size:14.5px;padding:11px 18px;border-radius:99px;text-decoration:none}
      .ev-ghost:hover{border-color:var(--ev-signal)}
      .ev-count{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}
      .ev-cell{background:var(--ev-panel2);border:1px solid var(--ev-line-soft);border-radius:14px;
        padding:14px 6px;text-align:center}
      .ev-num{font-family:"Sora",sans-serif;font-weight:800;font-size:30px;line-height:1;
        font-variant-numeric:tabular-nums;color:var(--ev-ink)}
      .ev-lab{font-family:"IBM Plex Mono",monospace;font-size:11px;letter-spacing:.1em;
        text-transform:uppercase;color:var(--ev-faint);margin-top:6px}
      .ev-count-note{color:var(--ev-faint);font-size:13px;margin:10px 2px 0}
      .ev-chips{display:flex;flex-wrap:wrap;gap:8px}
      .ev-chip2{background:var(--ev-panel);color:var(--ev-muted);border:1px solid var(--ev-line);
        border-radius:99px;padding:9px 16px;min-height:44px;font-weight:600;font-size:14px;cursor:pointer;font-family:inherit}
      .ev-chip2[aria-pressed="true"]{background:var(--ev-btn);color:var(--ev-btn-ink);border-color:transparent}
      .ev-filter-note{color:var(--ev-faint);font-size:13.5px;margin:10px 2px 0}
      .ev-q{margin-top:22px}.ev-q:first-of-type{margin-top:6px}
      .ev-q-head{display:flex;align-items:baseline;gap:12px;margin:0 2px 8px}
      .ev-q-head h3{font-family:"IBM Plex Mono",monospace;font-size:13px;font-weight:600;
        letter-spacing:.12em;text-transform:uppercase;color:var(--ev-signal);margin:0}
      .ev-q-head span{color:var(--ev-faint);font-size:13px}
      .ev-rows{overflow:hidden}
      .ev-row{display:grid;grid-template-columns:118px 1fr auto;gap:6px 16px;align-items:center;padding:14px 18px}
      .ev-row+.ev-row{border-top:1px solid var(--ev-line-soft)}
      .ev-when{font-family:"IBM Plex Mono",monospace;font-size:13.5px;font-weight:600;color:var(--ev-signal);white-space:nowrap}
      .ev-when small{display:block;color:var(--ev-faint);font-weight:400;font-size:12px;margin-top:2px}
      .ev-row h4,.ev-tba-row h4,.ev-cov h4{font-family:"Sora",sans-serif;font-size:16.5px;letter-spacing:-.01em;margin:0;color:var(--ev-ink)}
      .ev-row h4 a{color:var(--ev-ink);text-decoration:none}
      .ev-row h4 a:hover{text-decoration:underline}
      .ev-row p{color:var(--ev-muted);font-size:14px;margin:2px 0 0;max-width:62ch}
      .ev-meta2{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px;align-items:center}
      .ev-place{color:var(--ev-faint);font-size:13px}
      .ev-row-actions{display:flex;flex-direction:column;gap:6px;align-items:stretch}
      .ev-cal{background:var(--ev-panel2);color:var(--ev-ink);border:1px solid var(--ev-line);border-radius:99px;
        padding:8px 14px;min-height:40px;font-weight:600;font-size:13.5px;white-space:nowrap;text-decoration:none;
        display:inline-flex;align-items:center;justify-content:center}
      .ev-cal:hover{border-color:var(--ev-signal);color:var(--ev-signal)}
      .ev-off{color:var(--ev-signal);font-size:13.5px;font-weight:600;text-align:center;
        padding:6px 8px;min-height:36px;text-decoration:none;display:inline-flex;align-items:center;justify-content:center}
      .ev-off:hover{text-decoration:underline}
      .ev-empty{border:1px dashed var(--ev-line);background:var(--ev-panel);border-radius:14px;
        padding:22px;text-align:center;color:var(--ev-muted);font-size:15px}
      .ev-feed{display:flex;flex-wrap:wrap;gap:14px;align-items:center;padding:20px 22px}
      .ev-feed-text{flex:1;min-width:240px}
      .ev-feed h3{font-family:"Sora",sans-serif;font-size:17px;margin:0 0 4px;color:var(--ev-ink)}
      .ev-feed p{color:var(--ev-muted);font-size:14.5px;max-width:60ch;margin:0}
      .ev-tba-strip{overflow:hidden}
      .ev-tba-row{display:grid;grid-template-columns:1fr auto;gap:4px 16px;align-items:center;padding:12px 18px}
      .ev-tba-row+.ev-tba-row{border-top:1px solid var(--ev-line-soft)}
      .ev-tba-row h4{font-size:15.5px;display:inline}
      .ev-tba-row h4 a{color:var(--ev-ink);text-decoration:none}
      .ev-usual{font-family:"IBM Plex Mono",monospace;font-size:12.5px;font-weight:600;color:var(--ev-volt);
        background:var(--ev-volt-bg);border-radius:99px;padding:3px 10px;margin-left:8px;vertical-align:2px;white-space:nowrap}
      .ev-tba-row p{color:var(--ev-muted);font-size:13.5px;margin:2px 0 0}
      .ev-none{color:var(--ev-faint);font-size:13px}
      .ev-covered{overflow:hidden}
      .ev-cov{padding:16px 18px}.ev-cov+.ev-cov{border-top:1px solid var(--ev-line-soft)}
      .ev-cov-head{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:baseline}
      .ev-cov-when{font-family:"IBM Plex Mono",monospace;font-size:13px;font-weight:600;color:var(--ev-faint)}
      .ev-cov p{color:var(--ev-muted);font-size:14px;margin:4px 0 0;max-width:64ch}
      .ev-cov ul{margin:10px 0 0;padding:0;list-style:none;display:grid;gap:2px}
      .ev-cov ul a{color:var(--ev-signal);font-size:14.5px;font-weight:600;min-height:40px;
        padding:4px 2px;text-decoration:none;display:inline-flex;align-items:center}
      .ev-cov ul a::before{content:"\2192";margin-right:8px}
      .ev-cov .ev-nocov{color:var(--ev-faint);font-size:13.5px}
      .ev-foot{margin-top:40px;border-top:1px solid var(--ev-line-soft);padding-top:16px;
        color:var(--ev-faint);font-size:13px}
      .ev-foot p{margin:0 0 6px;max-width:72ch}
      @media (max-width:720px){
        article.ev-page{padding:0 0 56px}
        .ev-ces{padding:20px 18px}.ev-ces-grid{grid-template-columns:1fr;gap:18px}
        .ev-num{font-size:25px}
        .ev-row{grid-template-columns:1fr;gap:8px;padding:16px}
        .ev-when small{display:inline;margin:0 0 0 8px}
        .ev-row-actions{flex-direction:row;flex-wrap:wrap}
        .ev-tba-row{grid-template-columns:1fr}
        .ev-tba-row .ev-off{justify-content:flex-start;padding-left:0}
        .ev-feed{padding:18px}
      }
"""

BAND = """
        <div class="nl-band">
          <div class="nl-h nl-h-sm">The Daily Tech Briefing, in your inbox by 7 AM</div>
          <p class="nl-p">Weekday mornings: the 8&ndash;10 tech stories that matter, explained in plain English in about 4 minutes. Friday at noon: Melody and Ted discuss the week. Free, no spam, unsubscribe anytime.</p>
          <form class="nl-form" data-nl-form><input type="email" name="email" required placeholder="you@example.com" aria-label="Email address"><button type="submit" class="nl-btn">Subscribe</button><p class="nl-msg" role="status" aria-live="polite"></p></form>
          <div class="nl-more"><a href="/subscribe/">See what you get &rarr;</a></div>
        </div>
"""

STRIP_START = "<!-- events-strip -->"
STRIP_END = "<!-- /events-strip -->"


def esc(s):
    return html.escape(s or "")


def parse(ts):
    if not ts:
        return None
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def eff_start(ev):
    """Effective start: Media Days count (CES is live Jan 4-9, not Jan 6)."""
    return parse(ev.get("media_start_utc") or ev.get("start_utc"))


def state(ev):
    """(state, days_to_start) — days counted on Eastern dates."""
    start = eff_start(ev)
    if start is None:
        return "expected", None
    end = parse(ev.get("end_utc")) or start
    if NOW >= end:
        return "past", None
    if NOW >= start:
        return "live", 0
    days = (start.astimezone(ET).date() - NOW.astimezone(ET).date()).days
    return "upcoming", days


def chip(ev):
    st, days = state(ev)
    if st == "live":
        return '<span class="ev-chip live">Live now</span>'
    if st == "expected":
        return '<span class="ev-chip">Date to be announced</span>'
    if st == "past":
        return '<span class="ev-chip">Wrapped</span>'
    if days == 0:
        return '<span class="ev-chip">Today</span>'
    if days == 1:
        return '<span class="ev-chip">Tomorrow</span>'
    return '<span class="ev-chip">In %d days</span>' % days


def _fmt_day(dt):
    return dt.strftime("%a, %b %-d")


def _fmt_day_long(dt):
    return dt.strftime("%A, %B %-d, %Y")


TOPICS = ["AI & cloud", "Consumer hardware", "Security", "Gaming",
          "Startups & culture"]


def topic(ev):
    return ev.get("topic") or "AI & cloud"


# Preview multi-topic tags (events-organized): joint-topic events filter
# under each of their topics.
TOPICS_MULTI = {
    "ces-2027": ["Consumer hardware", "AI & cloud"],
    "computex-2027": ["Consumer hardware", "AI & cloud"],
    "apple-wwdc-2027": ["Consumer hardware", "AI & cloud"],
    "meta-connect-2027": ["Consumer hardware", "AI & cloud"],
}


def topics(ev):
    return TOPICS_MULTI.get(ev["slug"], [topic(ev)])


def _tags(ev):
    return "".join('<span class="ev-tag">%s</span>' % esc(t) for t in topics(ev))


def _local(ev, ts):
    return parse(ts).astimezone(ZoneInfo(ev.get("tz") or "America/New_York"))


def _short_when(ev):
    """Preview date column: 'Mar 1–4' + year small; 'Dec 9' single day.
    Event-local dates (Computex Jun 1-4 Taipei, not May 31 Eastern)."""
    start = _local(ev, ev["start_utc"])
    end = _local(ev, ev.get("end_utc") or ev["start_utc"])
    if start.date() == end.date():
        label = start.strftime("%b %-d")
    elif start.month == end.month:
        label = "%s–%d" % (start.strftime("%b %-d"), end.day)
    else:
        label = "%s – %s" % (start.strftime("%b %-d"), end.strftime("%b %-d"))
    return '%s<small>%d</small>' % (label, start.year)


USUAL_SHORT = {"usually June": "usually Jun", "usually September": "usually Sep",
               "usually December": "usually Dec"}


def watch_label(ev):
    """'How to watch' only when the link is a real watch page, not the
    organizer homepage (Dec 28, 2026 fix)."""
    w = (ev.get("watch_url") or "").rstrip("/")
    o = (ev.get("official_url") or "").rstrip("/")
    if w and w != o and "watch" in w:
        return "How to watch"
    return "Official site"


def date_label(ev):
    """Short range label in event-local dates, e.g. 'Tue, Jun 1 - Fri, Jun 4, 2027'."""
    if ev.get("date_note"):
        return ev["date_note"]
    start = parse(ev.get("start_utc"))
    if start is None:
        return "Date to be announced"
    end = parse(ev.get("end_utc")) or start
    tz = ZoneInfo(ev.get("tz") or "America/New_York")
    s, e = start.astimezone(tz), end.astimezone(tz)
    if s.date() == e.date():
        return "%s, %d" % (_fmt_day(s), s.year)
    if s.year == e.year:
        return "%s - %s, %d" % (_fmt_day(s), _fmt_day(e), e.year)
    return "%s, %d - %s, %d" % (_fmt_day(s), s.year, _fmt_day(e), e.year)


def when_label(ev):
    """Full 'when' line: event-local date range + start time local/Eastern.
    Exact times are stated as fact only when time_status is 'confirmed';
    otherwise the registry time is typical and the line says so."""
    start = parse(ev.get("start_utc"))
    if start is None:
        return "Date to be announced - the organizer has not confirmed one yet."
    if ev.get("date_note"):
        return ev["date_note"] + " (Las Vegas)."
    tz = ZoneInfo(ev.get("tz") or "America/New_York")
    local = start.astimezone(tz)
    et = start.astimezone(ET)
    end = parse(ev.get("end_utc")) or start
    e_local = end.astimezone(tz)
    if local.date() == e_local.date():
        rng = _fmt_day_long(local)
    else:
        rng = "%s - %s" % (_fmt_day_long(local), _fmt_day_long(e_local))
    t_local = local.strftime("%-I:%M %p ") + (local.tzname() or "")
    if ev["tz"] == "America/New_York":
        t_part = "%s Eastern" % t_local
    else:
        t_et = et.strftime("%-I:%M %p Eastern")
        if et.date() != local.date():
            t_et += " on " + et.strftime("%b %-d")
        t_part = "%s local (%s)" % (t_local, t_et)
    if ev.get("time_status") == "confirmed":
        return "%s - starts %s." % (rng, t_part)
    return ("%s - dates confirmed; exact start time not published yet, "
            "typically around %s." % (rng, t_part))


def shell(title, description, url, body_css=True, og_image=None):
    shell_html = open(SHELL_SRC, encoding="utf-8").read()
    marker = '    <div class="wrap">'
    assert marker in shell_html, "wrap marker not found in archive.html shell"
    top = shell_html.split(marker, 1)[0] + marker + "\n"
    swaps = [
        ("Archive — Daily Tech Briefing", title),
        ('content="Every story from every Daily Tech Briefing, newest first — each linked to the original reporting."',
         'content="%s"' % description),
        ('content="https://dtbrief.com/archive.html"', 'content="%s"' % url),
        ('<link rel="canonical" href="https://dtbrief.com/archive.html" />',
         '<link rel="canonical" href="%s" />' % url),
        ("<strong>Archive</strong>", "<strong>Events</strong>"),
        ("Every story, newest first", "The dates worth circling"),
    ]
    for old, new in swaps:
        assert old in top, "shell anchor missing: %r" % old
        top = top.replace(old, new)
    # Local links outside the header block: the head favicon. (The
    # masthead brand lives inside the set-topnav block since the Dec 4,
    # 2026 fix pass and is regenerated with this page's prefix by
    # apply_to_html below.)
    for old, new in (('href="favicon.svg"', 'href="../favicon.svg"'),):
        assert old in top, "shell anchor missing: %s" % old
        top = top.replace(old, new)
    if og_image:
        top = top.replace(
            "https://dtbrief.com/assets/og-card-1200x630.png", og_image)
    # Normalize asset token (archive shell can lag the current v3 token).
    top = re.sub(r"(/assets/v3\.(?:css|js)\?v=)[0-9A-Za-z-]+",
                 r"\g<1>" + ASSET_TOKEN, top)
    top = TOPNAV.apply_to_html(top, "../", "events")
    assert "</style>" in top
    top = top.replace("</style>", EXTRA_CSS + "    </style>", 1)
    fmark = "    <!-- site-footer -->"
    assert fmark in shell_html, "site footer not found in archive.html shell"
    tail = fmark + shell_html.split(fmark, 1)[1]
    tail = re.sub(r'href="(?!https?:|//|#|mailto:)([^"]+)"',
                  r'href="../\1"', tail)
    tail = tail.replace('  <script src="search.js" defer></script>\n', "")
    return top, tail


def coverage_html(ev, prefix_up=True):
    cov = ev.get("coverage") or []
    if not cov:
        return ""
    links = []
    for ln in cov:
        href = ln["href"]
        if ln.get("site"):
            links.append('<a href="../%s">%s</a>' % (href, esc(ln["label"])))
        else:
            links.append('<a href="%s" target="_blank" rel="noopener">%s</a>'
                         % (html.escape(href, quote=True), esc(ln["label"])))
    return "".join(links)


def _row(ev):
    off = ""
    if ev.get("official_url"):
        off = ('<a class="ev-off" href="%s" target="_blank" rel="noopener">'
               'Official site</a>' % html.escape(ev["official_url"], quote=True))
    return ('          <div class="ev-row" data-topics="%s">\n'
            '            <div class="ev-when">%s</div>\n'
            '            <div><h4><a href="%s.html">%s</a></h4><p>%s</p>'
            '<div class="ev-meta2">%s<span class="ev-place">%s</span></div></div>\n'
            '            <div class="ev-row-actions">'
            '<a class="ev-cal" href="%s.ics">＋ Add to calendar</a>%s</div>\n'
            '          </div>\n'
            % (esc("|".join(topics(ev))), _short_when(ev), ev["slug"],
               esc(ev["name"]), esc(ev["short"]), _tags(ev),
               esc(ev.get("city", "")), ev["slug"], off))


def _years_label(evs):
    years = sorted({_local(e, e["start_utc"]).year for e in evs
                    if e.get("start_utc")})
    if not years:
        return "Coming up"
    return str(years[0]) if len(years) == 1 else "%d–%d" % (years[0], years[-1])


def index_page(events):
    """Preview events-organized transplanted 1:1 (Pepe, Dec 28, 2026)."""
    title = "Tech Events — Daily Tech Briefing"
    desc = ("The major tech events worth your time — dates, start times, "
            "what to expect and how to watch, in plain English.")
    top, tail = shell(title, desc, "https://dtbrief.com/events/",
                      og_image="https://dtbrief.com/assets/og/events/index.jpg")
    dated = sorted([e for e in events if e.get("start_utc")],
                   key=lambda e: e["start_utc"])
    upcoming = [e for e in dated if state(e)[0] in ("live", "upcoming")]
    past = [e for e in dated if state(e)[0] == "past"]
    expected = [e for e in events if not e.get("start_utc")]
    hero = upcoming[0] if upcoming else None
    rest = upcoming[1:] if upcoming else []
    parts = [top, '      <article class="ev-page">\n']
    parts.append(
        '        <header class="ev-intro">\n'
        '          <div class="ev-kick">Daily Tech Briefing · Events</div>\n'
        '          <h1>The year in <span class="ev-blue">tech events</span></h1>\n'
        "          <p class=\"ev-lede\">Every show worth your attention, in order — "
        "what's next, what's coming each quarter, and what we already covered. "
        'Filter by topic, or put the whole year on your calendar.</p>\n'
        '          <div class="ev-intro-row"><div class="ev-stats">'
        '<span class="ev-stat"><b>%d</b> dated ahead</span>'
        '<span class="ev-stat"><b>%d</b> dates to be announced</span>'
        '<span class="ev-stat"><b>%d</b> recently ended</span>'
        '</div></div>\n        </header>\n'
        % (len(upcoming), len(expected), len(past)))
    if hero:
        ev = hero
        h_state, _ = state(ev)
        live = h_state == "live"
        # Countdown target from the registry only: Media Days start when
        # present (CES Jan 4, 11 AM ET), else the event start; while live,
        # count down to the end instead of clamping at zero.
        if live:
            target = ev.get("end_utc") or ev["start_utc"]
        else:
            target = ev.get("media_start_utc") or ev["start_utc"]
        badge = "Live now" if live else "Next up"
        if ev["slug"] == "ces-2027":
            dates = "Media Days Jan 4–5 · Show floor Jan 6–9, 2027"
            expect = ("<b>What to expect:</b> the biggest tech show on Earth — "
                      "the week the year's gadgets, cars and AI products make "
                      "their debut. We cover it online from the hub, media days "
                      "through the show floor.")
            main = ('<a class="ev-btn" href="../ces-2027/">'
                    'Open the CES 2027 hub →</a>')
            if live:
                note = ("Live now — Media Days Jan 4–5, show floor Jan 6–9. "
                        "Counting down to the end of the show.")
            else:
                note = ("Counting down to Media Days, Jan 4, 11:00 AM ET. "
                        "Live coverage runs Jan 4–9 in the hub.")
        else:
            dates = date_label(ev)
            expect = "<b>What to expect:</b> %s" % esc(ev["short"])
            main = '<a class="ev-btn" href="%s.html">Full guide →</a>' % ev["slug"]
            note = ("Live now — counting down to the end." if live
                    else "Counting down to %s." % dates)
        off = ""
        if ev.get("official_url"):
            off = ('<a class="ev-ghost" href="%s" target="_blank" '
                   'rel="noopener">Official site</a>'
                   % html.escape(ev["official_url"], quote=True))
        cells = "".join(
            '<div class="ev-cell"><div class="ev-num" id="ev-cd-%s">–</div>'
            '<div class="ev-lab">%s</div></div>' % (k, lab)
            for k, lab in (("d", "Days"), ("h", "Hours"),
                           ("m", "Mins"), ("s", "Secs")))
        aria = ("Time left in %s" % ev["name"] if live
                else "Countdown to %s" % ev["name"])
        parts.append(
            '        <section class="ev-sec">\n'
            '          <div class="ev-sec-head"><h2>%s</h2>'
            '<span>The one that matters first</span></div>\n'
            '          <div class="ev-card ev-ces"><div class="ev-ces-grid">\n'
            '            <div><div class="ev-ces-top">'
            '<span class="ev-badge">%s</span>%s</div>\n'
            '            <h2>%s</h2>\n'
            '            <p class="ev-ces-dates">%s</p>\n'
            '            <p class="ev-where">%s</p>\n'
            '            <p class="ev-expect">%s</p>\n'
            '            <div class="ev-actions">%s'
            '<a class="ev-ghost" href="%s.ics">＋ Add to calendar</a>%s</div></div>\n'
            '            <div><div class="ev-count" role="timer" '
            'aria-label="%s">%s</div>'
            '<p class="ev-count-note">%s</p></div>\n'
            '          </div></div>\n        </section>\n'
            % (badge, badge, _tags(ev), esc(ev["name"]), esc(dates),
               esc(ev.get("city", "")), expect, main, ev["slug"], off,
               esc(aria), cells, esc(note)))
        parts.append(
            '        <script>(function(){var t=new Date(%s).getTime();'
            'function p(n){return (n<10?"0":"")+n;}'
            'function tick(){var s=Math.max(0,Math.floor((t-Date.now())/1000));'
            'document.getElementById("ev-cd-d").textContent=Math.floor(s/86400);'
            'document.getElementById("ev-cd-h").textContent=p(Math.floor(s%%86400/3600));'
            'document.getElementById("ev-cd-m").textContent=p(Math.floor(s%%3600/60));'
            'document.getElementById("ev-cd-s").textContent=p(s%%60);}'
            'tick();setInterval(tick,1000);})();</script>\n'
            % json.dumps(target))
    chips = ['<button type="button" class="ev-chip2" data-v="All topics" '
             'aria-pressed="true">All topics</button>']
    for t in TOPICS:
        chips.append('<button type="button" class="ev-chip2" data-v="%s" '
                     'aria-pressed="false">%s</button>' % (esc(t), esc(t)))
    parts.append(
        '        <section class="ev-sec">\n'
        '          <div class="ev-sec-head"><h2>Browse by topic</h2>'
        '<span>Filters the timeline and the undated strip</span></div>\n'
        '          <div class="ev-chips" role="group" '
        'aria-label="Filter events by topic">%s</div>\n'
        '          <p class="ev-filter-note" id="ev-filter-note" aria-live="polite">'
        'Showing all %d dated events in the timeline, plus %d undated.</p>\n'
        '        </section>\n' % ("".join(chips), len(rest), len(expected)))
    qnames = {1: "Jan – Mar", 2: "Apr – Jun", 3: "Jul – Sep", 4: "Oct – Dec"}
    parts.append(
        '        <section class="ev-sec" id="ev-timeline">\n'
        '          <div class="ev-sec-head"><h2>Timeline by quarter</h2>'
        '<span>%s, in order</span></div>\n' % _years_label(rest))
    cur_q = None
    for ev in rest:
        s = _local(ev, ev["start_utc"])
        q = (s.year, (s.month - 1) // 3 + 1)
        if q != cur_q:
            if cur_q is not None:
                parts.append('          </div></div>\n')
            cur_q = q
            parts.append(
                '          <div class="ev-q" data-quarter="%d-Q%d">'
                '<div class="ev-q-head"><h3>Q%d %d</h3><span>%s</span></div>'
                '<div class="ev-card ev-rows">\n'
                % (q[0], q[1], q[1], q[0], qnames[q[1]]))
        parts.append(_row(ev))
    if cur_q is not None:
        parts.append('          </div></div>\n')
    parts.append('          <div class="ev-empty" id="ev-timeline-empty" hidden>'
                 'No dated events in this topic yet — check the undated strip '
                 'below.</div>\n        </section>\n')
    parts.append(
        '        <section class="ev-sec"><div class="ev-card ev-feed">'
        '<div class="ev-feed-text"><h3>Subscribe to the whole year</h3>'
        '<p>One calendar feed with every upcoming dated event above. '
        'Subscribe once and new dates update automatically '
        'in Google, Apple or Outlook Calendar.</p></div>'
        '<a class="ev-btn" href="events.ics">⬇ Subscribe to the feed (.ics)</a>'
        '</div></section>\n')
    if expected:
        parts.append(
            '        <section class="ev-sec" id="ev-tba">\n'
            '          <div class="ev-sec-head"><h2>Date to be announced</h2>'
            '<span>%d regulars, with their usual month</span></div>\n'
            '          <div class="ev-card ev-tba-strip">\n' % len(expected))
        for ev in expected:
            usual = USUAL_SHORT.get(ev.get("usual_month", ""),
                                    ev.get("usual_month", ""))
            pill = ('<span class="ev-usual">%s</span>' % esc(usual)) if usual else ""
            if ev.get("official_url"):
                right = ('<a class="ev-off" href="%s" target="_blank" '
                         'rel="noopener">Official site</a>'
                         % html.escape(ev["official_url"], quote=True))
            else:
                right = '<span class="ev-none">No official page yet</span>'
            parts.append(
                '            <div class="ev-tba-row" data-topics="%s"><div>'
                '<h4><a href="%s.html">%s</a></h4>%s<p>%s</p>'
                '<div class="ev-meta2">%s</div></div>%s</div>\n'
                % (esc("|".join(topics(ev))), ev["slug"], esc(ev["name"]),
                   pill, esc(ev["short"]), _tags(ev), right))
        parts.append('          </div>\n'
                     '          <div class="ev-empty" id="ev-tba-empty" hidden>'
                     'No undated events in this topic.</div>\n        </section>\n')
    if past:
        parts.append(
            '        <section class="ev-sec">\n'
            '          <div class="ev-sec-head"><h2>Recently ended</h2>'
            '<span>What just happened, and our coverage where we ran it</span></div>\n'
            '          <div class="ev-card ev-covered">\n')
        for ev in reversed(past):
            cov = ev.get("coverage") or []
            if cov:
                items = "".join(
                    '<li><a href="../%s">%s</a></li>' % (ln["href"], esc(ln["label"]))
                    if ln.get("site") else
                    '<li><a href="%s" target="_blank" rel="noopener">%s</a></li>'
                    % (html.escape(ln["href"], quote=True), esc(ln["label"]))
                    for ln in cov)
                cov_html = "<ul>%s</ul>" % items
            else:
                watch = ""
                if ev.get("watch_url"):
                    watch = (' <a class="ev-off" href="%s" target="_blank" '
                             'rel="noopener">%s</a>'
                             % (html.escape(ev["watch_url"], quote=True),
                                watch_label(ev)))
                cov_html = ('<p class="ev-nocov">No DTBrief briefing '
                            'coverage linked for this event.%s</p>' % watch)
            s = _local(ev, ev["start_utc"])
            e = _local(ev, ev.get("end_utc") or ev["start_utc"])
            when = (s.strftime("%b %-d, %Y") if s.date() == e.date() else
                    "%s – %s, %d" % (s.strftime("%b %-d"), e.strftime("%b %-d"),
                                     e.year))
            parts.append(
                '            <div class="ev-cov"><div class="ev-cov-head">'
                '<span class="ev-cov-when">%s</span>'
                '<h4><a href="%s.html">%s</a></h4>'
                '<span class="ev-place">%s</span>%s</div><p>%s</p>%s</div>\n'
                % (when, ev["slug"], esc(ev["name"]),
                   esc(ev.get("city", "")), _tags(ev),
                   esc(ev["short"]), cov_html))
        parts.append('          </div>\n        </section>\n')
    parts.append(
        "        <footer class=\"ev-foot\"><p>Dates checked against each "
        "organizer's listing — every guide shows its own last-checked date. "
        "Undated events show their usual month until "
        'the organizer confirms.</p></footer>\n')
    parts.append(
        '        <script>(function(){'
        'var note=document.getElementById("ev-filter-note");'
        'document.querySelectorAll(".ev-chip2").forEach(function(b){'
        'b.addEventListener("click",function(){'
        'document.querySelectorAll(".ev-chip2").forEach(function(x){'
        'x.setAttribute("aria-pressed","false");});'
        'b.setAttribute("aria-pressed","true");'
        'var v=b.getAttribute("data-v"),nd=0,nu=0;'
        'document.querySelectorAll("#ev-timeline .ev-row").forEach(function(el){'
        'var show=v==="All topics"||el.getAttribute("data-topics").split("|").indexOf(v)>-1;'
        'el.style.display=show?"":"none";if(show)nd++;});'
        'document.querySelectorAll("#ev-tba .ev-tba-row").forEach(function(el){'
        'var show=v==="All topics"||el.getAttribute("data-topics").split("|").indexOf(v)>-1;'
        'el.style.display=show?"":"none";if(show)nu++;});'
        'document.querySelectorAll(".ev-q").forEach(function(q){'
        'var any=false;q.querySelectorAll(".ev-row").forEach(function(r){'
        'if(r.style.display!=="none")any=true;});'
        'q.style.display=any?"":"none";});'
        'var te=document.getElementById("ev-timeline-empty");'
        'if(te)te.hidden=nd>0;'
        'var ue=document.getElementById("ev-tba-empty");'
        'if(ue)ue.hidden=nu>0;'
        'note.textContent=v==="All topics"?'
        '"Showing all %d dated events in the timeline, plus %d undated.":'
        '"Showing "+nd+" dated and "+nu+" undated in "+v+'
        '". %s stays up top either way.";'
        '});});})();</script>\n'
        % (len(rest), len(expected),
           esc(hero["name"]) if hero else "The next event"))
    parts.append(BAND)
    parts.append('      </article>\n    </div>\n\n')
    parts.append(tail)
    page = "".join(parts)
    assert "cloudflareinsights" in page, "analytics beacon missing"
    return page


def og_image_url(ev):
    return "https://dtbrief.com/assets/og/events/%s.jpg" % ev["slug"]


def event_page(ev):
    title = "%s — DTBrief Tech Events" % ev["name"]
    desc = esc(ev["short"])
    # CES guide canonicalizes to the hub (Dec 31, 2026 dedupe): the hub is
    # the live-coverage page; the guide stays as the evergreen explainer,
    # linked from the hub, but search/social consolidate on the hub.
    if ev["slug"] == "ces-2027":
        url = "https://dtbrief.com/ces-2027/"
    else:
        url = "https://dtbrief.com/events/%s.html" % ev["slug"]
    top, tail = shell(title, desc, url, og_image=og_image_url(ev))
    st0, _ = state(ev)
    if ev.get("start_utc"):
        ld = {"@context": "https://schema.org", "@type": "Event",
              "name": ev["name"], "description": ev["short"],
              "startDate": ev.get("media_start_utc") or ev["start_utc"],
              "endDate": ev.get("end_utc") or ev["start_utc"],
              "eventStatus": "https://schema.org/EventScheduled",
              "location": {"@type": "Place",
                           "name": ev.get("venue") or ev.get("city", ""),
                           "address": ev.get("city", "")},
              "organizer": {"@type": "Organization",
                            "name": ev.get("organizer", "")},
              "url": url}
        top = top.replace(
            "</head>",
            '<script type="application/ld+json">%s</script>\n    </head>'
            % json.dumps(ld), 1)
    parts = [top]
    parts.append('      <article class="ev-body">\n')
    parts.append('        <div class="dateline-row">\n'
                 '          <span class="kicker" style="color:#0090C8;">Tech Events</span>\n'
                 '        </div>\n')
    parts.append('        <h1>%s</h1>\n' % esc(ev["name"]))
    parts.append('        <p class="deck">%s</p>\n' % esc(ev["short"]))
    if ev["slug"] == "ces-2027":
        parts.append('        <p><strong>Live coverage lives in the '
                     '<a href="../ces-2027/">CES 2027 hub</a></strong> — '
                     'announcements as embargoes lift, Jan 4–9. This page '
                     'is the evergreen guide to the show itself.</p>\n')
    parts.append('        <dl class="ev-facts">\n')
    parts.append('          <div><dt>When</dt><dd>%s</dd></div>\n'
                 % esc(when_label(ev)))
    st, _ = state(ev)
    if st == "past":
        end = parse(ev.get("end_utc"))
        parts.append('          <div><dt>Status</dt><dd>Wrapped — this event ended %s.</dd></div>\n'
                     % esc(_fmt_day_long(end.astimezone(ET))))
    elif st == "live":
        end = parse(ev.get("end_utc"))
        parts.append('          <div><dt>Status</dt><dd>Live now — ends %s.</dd></div>\n'
                     % esc(_fmt_day_long(end.astimezone(ET))))
    where = ev.get("city", "")
    if ev.get("venue"):
        where = "%s — %s" % (ev["venue"], where) if where else ev["venue"]
    parts.append('          <div><dt>Where</dt><dd>%s</dd></div>\n' % esc(where))
    parts.append('          <div><dt>Organizer</dt><dd>%s</dd></div>\n'
                 % esc(ev["organizer"]))
    if ev.get("official_url"):
        parts.append('          <div><dt>Official</dt><dd><a href="%s" '
                     'target="_blank" rel="noopener">%s</a></dd></div>\n'
                     % (html.escape(ev["official_url"], quote=True),
                        esc(ev.get("official_label") or
                            ev["official_url"].replace("https://", "")
                            .replace("www.", "").rstrip("/"))))
    parts.append('        </dl>\n')
    past = st0 == "past"
    parts.append('        <h2 class="ev-sec">%s</h2>\n'
                 % ("What it was" if past else "What it is"))
    parts.append('        <p>%s</p>\n' % esc(ev["what"]))
    conf = ev.get("expect_confirmed") or []
    rep_items = ev.get("expect_reported") or []
    parts.append('        <h2 class="ev-sec">%s</h2>\n'
                 % ("What was expected" if past else "What to expect"))
    if conf or rep_items:
        if conf:
            parts.append('        <p><strong>Confirmed:</strong></p>\n        <ul>\n')
            for item in conf:
                parts.append('          <li>%s</li>\n' % esc(item))
            parts.append('        </ul>\n')
        if rep_items:
            parts.append('        <p><strong>Widely reported — not confirmed:</strong></p>\n'
                         '        <ul>\n')
            for item in rep_items:
                parts.append('          <li>%s</li>\n' % esc(item))
            parts.append('        </ul>\n')
    else:
        # No published program yet: fill from registry facts only, labeled.
        parts.append('        <p>The detailed program is not published yet. '
                     'What we know from the organizer listing:</p>\n        <ul>\n')
        facts = []
        if ev.get("organizer") and ev.get("venue"):
            facts.append("%s runs it at %s (%s)."
                         % (ev["organizer"], ev["venue"], ev.get("city", "")))
        facts.append(ev["short"])
        if ev.get("topic"):
            facts.append("Topic focus: %s." % ev["topic"])
        facts.append("DTBrief covers the announcements in the next "
                     "morning's briefing.")
        for item in facts:
            parts.append('          <li>%s</li>\n' % esc(item))
        parts.append('        </ul>\n')
    parts.append('        <h2 class="ev-sec">%s</h2>\n'
                 % ("How it was watched" if past else "How to watch"))
    watch_note = (ev.get("watch_note_past") if past else None) \
        or ev.get("watch_note", "")
    parts.append('        <p>%s</p>\n' % esc(watch_note))
    if ev.get("watch_url"):
        label = watch_label(ev)
        if ev.get("official_label") and label == "Official site":
            label = "Official site (%s)" % ev["official_label"]
        parts.append('        <p><a href="%s" target="_blank" rel="noopener">'
                     '%s</a></p>\n'
                     % (html.escape(ev["watch_url"], quote=True), esc(label)))
    if ev.get("start_utc") and not past:
        parts.append('        <p><a href="%s.ics">Add to calendar</a> · '
                     '<a href="events.ics">Subscribe to the calendar feed</a></p>\n'
                     % ev["slug"])
    cov = coverage_html(ev)
    if cov:
        parts.append('        <h2 class="ev-sec">DTBrief coverage</h2>\n')
        parts.append('        <div class="ev-links">%s</div>\n' % cov)
    elif past:
        parts.append('        <h2 class="ev-sec">DTBrief coverage</h2>\n')
        parts.append('        <p>No DTBrief briefing coverage is linked '
                     'for this event.</p>\n')
    parts.append('        <p class="ev-verified">Dates last checked against the '
                 'official source: %s. <a href="index.html">All tech events</a></p>\n'
                 % esc(ev.get("last_verified", "")))
    parts.append(BAND)
    parts.append('      </article>\n    </div>\n\n')
    parts.append(tail)
    page = "".join(parts)
    assert "cloudflareinsights" in page, "analytics beacon missing"
    return page


def _ics_escape(s):
    return (s or "").replace("\\", "\\\\").replace(";", "\\;") \
        .replace(",", "\\,").replace("\n", "\\n")


def _ics_event(ev):
    start = parse(ev.get("media_start_utc") or ev["start_utc"])
    end = parse(ev.get("end_utc")) or start
    fmt = "%Y%m%dT%H%M%SZ"
    lines = ["BEGIN:VEVENT",
             "UID:%s@dtbrief.com" % ev["slug"],
             "DTSTAMP:%s" % (ev.get("last_verified", "2026-12-28")
                             .replace("-", "") + "T000000Z"),
             "DTSTART:%s" % start.strftime(fmt),
             "DTEND:%s" % end.strftime(fmt),
             "SUMMARY:%s" % _ics_escape(ev["name"]),
             "DESCRIPTION:%s" % _ics_escape(
                 ev["short"]
                 + ("" if ev.get("time_status") == "confirmed"
                    else " Start time is typical, not confirmed by the "
                         "organizer; dates are confirmed.")
                 + " Guide: " + ("https://dtbrief.com/ces-2027/"
                                  if ev["slug"] == "ces-2027"
                                  else "https://dtbrief.com/events/%s.html"
                                  % ev["slug"])),
             "LOCATION:%s" % _ics_escape(ev.get("city", "")),
             "URL:%s" % ("https://dtbrief.com/ces-2027/"
                         if ev["slug"] == "ces-2027"
                         else "https://dtbrief.com/events/%s.html"
                         % ev["slug"]),
             "END:VEVENT"]
    return "\r\n".join(lines)


def ics_calendar(events):
    body = ["BEGIN:VCALENDAR", "VERSION:2.0",
            "PRODID:-//Daily Tech Briefing//Tech Events//EN",
            "X-WR-CALNAME:DTBrief Tech Events"]
    body += [_ics_event(e) for e in events if e.get("start_utc")]
    body.append("END:VCALENDAR")
    return "\r\n".join(body) + "\r\n"


def _short_range(ev):
    """Compact card date label, event-local, e.g. 'Jun 1 – Jun 4'."""
    start = parse(ev.get("media_start_utc") or ev.get("start_utc"))
    end = parse(ev.get("end_utc")) or start
    tz = ZoneInfo(ev.get("tz") or "America/New_York")
    s, e = start.astimezone(tz), end.astimezone(tz)
    if s.date() == e.date():
        return s.strftime("%a, %b %-d")
    return "%s – %s" % (s.strftime("%b %-d"), e.strftime("%b %-d"))


def strip_html(events):
    """Signal Room homepage event cards (Dec 4, 2026 fidelity pass):
    live events first, then the next upcoming dated events — 4 cards
    total, countdown-style, styled by /assets/v3.css (.sr-events).
    Sits between the events-strip markers inside the homepage's
    Events section."""
    live, upcoming = [], []
    for ev in events:
        st, days = state(ev)
        key = ev.get("media_start_utc") or ev.get("start_utc") or ""
        if st == "live":
            live.append((key, ev, st, days))
        elif st == "upcoming":
            upcoming.append((key, ev, st, days))
    live.sort()
    upcoming.sort()
    chosen = (live + upcoming)[:4]
    if not chosen:
        return STRIP_START + "\n" + STRIP_END
    cards = []
    for _, ev, st, days in chosen:
        if st == "live":
            end = parse(ev.get("end_utc"))
            ends_today = (end is not None and
                          end.astimezone(ET).date() == NOW.astimezone(ET).date())
            count = "Ends today" if ends_today else "Live now"
            cls = "sr-event sr-live"
            flag = '<span class="sr-liveflag">Live</span>'
        else:
            count = ("Today" if days == 0 else
                     "Tomorrow" if days == 1 else "In %d days" % days)
            cls = "sr-event"
            flag = ""
        city = esc(ev.get("city") or "")
        if ev.get("card_note"):
            city = city + " · " + esc(ev["card_note"])
        cards.append(
            '      <div class="%s">\n'
            '        <span class="sr-when">%s%s</span>\n'
            '        <h3><a href="%s">%s</a></h3>\n'
            '        <p class="sr-where">%s</p>\n'
            '        <div class="sr-count">%s</div>\n'
            '      </div>'
            % (cls, _short_range(ev), flag,
               "ces-2027/" if ev["slug"] == "ces-2027"
               else "events/%s.html" % ev["slug"],
               esc(ev["name"]), city, count))
    block = (STRIP_START + "\n"
             '    <div class="sr-events">\n'
             + "\n".join(cards) +
             '\n    </div>\n'
             + STRIP_END)
    return block


def update_homepage(events):
    home = open(HOME, encoding="utf-8").read()
    block = strip_html(events)
    if STRIP_START in home:
        pat = re.compile(re.escape(STRIP_START) + r".*?" + re.escape(STRIP_END),
                         re.S)
        new, n = pat.subn(lambda _: block, home, count=1)
        assert n == 1, "events strip replace failed"
    else:
        # No markers yet (e.g. a freshly rebuilt homepage): the strip
        # belongs inside the Events section, right before the newsletter
        # band — insert it just ahead of the band.
        anchor = '<div class="newsletter-band'
        assert anchor in home, "events markers and newsletter band not found"
        at = home.index(anchor)
        new = home[:at] + block + "\n" + home[at:]
    if new != home:
        open(HOME, "w", encoding="utf-8").write(new)
        print("index.html: events strip updated")
    else:
        print("index.html: events strip unchanged")


def make_og_images(events):
    """Per-event share cards 1200x630 (assets/og/events/<slug>.jpg).
    Deterministic Signal Room card: name, local dates, city, topic.
    Binaries ship via GitHub web UI (push-files is UTF-8 only)."""
    try:
        from PIL import Image, ImageDraw, ImageFont, ImageFilter
    except ImportError:
        print("OG images skipped: PIL unavailable")
        return
    fonts = "/home/hatch/workspace/youtube/daily-tech-briefing/brand/fonts"
    def F(name, size):
        return ImageFont.truetype(os.path.join(fonts, name), size)
    out_dir = os.path.join(ROOT, "assets", "og", "events")
    os.makedirs(out_dir, exist_ok=True)
    INK, SIGNAL, VOLT = (10, 15, 30), (0, 194, 255), (255, 200, 0)
    WHITE, AIR, MUTED = (255, 255, 255), (237, 241, 248), (169, 180, 204)
    cards = list(events) + [{
        "slug": "index", "name": "Tech Events", "city": "Every show worth your time",
        "topic": "Dates · guides · coverage", "start_utc": None,
        "date_note": "The year in tech events"}]
    for ev in cards:
        W, H = 1200, 630
        img = Image.new("RGB", (W, H), INK)
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.ellipse((W - 520, -440, W + 280, 360), fill=(0, 194, 255, 64))
        img = Image.alpha_composite(
            img.convert("RGBA"),
            glow.filter(ImageFilter.GaussianBlur(140))).convert("RGB")
        d = ImageDraw.Draw(img)
        d.rectangle((0, H - 14, W, H), fill=SIGNAL)
        f_kick = F("IBMPlexMono-SemiBold.ttf", 30)
        d.text((72, 64), "DTBRIEF.COM · TECH EVENTS", font=f_kick, fill=VOLT)
        # wrap event name to <=3 lines, shrink to fit
        size = 92
        while size > 44:
            f_name = F("Sora-ExtraBold.ttf", size)
            words, lines, cur = ev["name"].split(), [], ""
            for w in words:
                t = (cur + " " + w).strip()
                if d.textlength(t, font=f_name) <= W - 144 or not cur:
                    cur = t
                else:
                    lines.append(cur); cur = w
            if cur:
                lines.append(cur)
            if len(lines) <= 3:
                break
            size -= 8
        y = 150
        for ln in lines[:3]:
            d.text((72, y), ln, font=f_name, fill=WHITE)
            y += int(size * 1.12)
        when = date_label(ev)
        f_when = F("IBMPlexMono-SemiBold.ttf", 36)
        while d.textlength(when, font=f_when) > W - 144 and f_when.size > 20:
            f_when = F("IBMPlexMono-SemiBold.ttf", f_when.size - 2)
        d.text((72, y + 18), when, font=f_when, fill=SIGNAL)
        meta = " · ".join(x for x in (ev.get("city", ""), ev.get("topic", ""))
                          if x)
        f_meta = F("IBMPlexSans-Regular.ttf", 34)
        while d.textlength(meta, font=f_meta) > W - 144 and f_meta.size > 18:
            f_meta = F("IBMPlexSans-Regular.ttf", f_meta.size - 2)
        d.text((72, y + 78), meta, font=f_meta, fill=MUTED)
        out = os.path.join(out_dir, ev["slug"] + ".jpg")
        img.save(out, quality=88)
    print("assets/og/events/*.jpg written: %d cards" % len(cards))


def main():
    data = json.load(open(REGISTRY, encoding="utf-8"))
    events = data["events"]
    os.makedirs(OUT_DIR, exist_ok=True)
    page = index_page(events)
    open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8").write(page)
    print("events/index.html written: %d events, %d bytes" % (len(events), len(page)))
    for ev in events:
        p = event_page(ev)
        out = os.path.join(OUT_DIR, ev["slug"] + ".html")
        open(out, "w", encoding="utf-8").write(p)
        print("events/%s.html written: %d bytes" % (ev["slug"], len(p)))
    dated = [e for e in events if e.get("start_utc")]
    feed = [e for e in dated if state(e)[0] != "past"]
    open(os.path.join(OUT_DIR, "events.ics"), "w", encoding="utf-8",
         newline="").write(ics_calendar(feed))
    for ev in dated:
        open(os.path.join(OUT_DIR, ev["slug"] + ".ics"), "w",
             encoding="utf-8", newline="").write(ics_calendar([ev]))
    print("events/*.ics written: feed (%d upcoming/live) + %d events"
          % (len(feed), len(dated)))
    make_og_images(events)
    # Weekend markets refresh (Dec 12, 2026 fix): the 07:54 ET events
    # refresh runs seven days a week, but the homepage Markets block was
    # only rebuilt on weekday mornings — Friday's close never replaced
    # Thursday's over the weekend. On Sat/Sun, refill the block with the
    # latest close and rebuild the homepage before patching the strip.
    # Never let a markets failure block the events refresh.
    if datetime.now(ET).weekday() >= 5:
        try:
            subprocess.run(
                [sys.executable,
                 os.path.join(ROOT, "tools", "refresh-homepage-markets.py")],
                check=True)
        except Exception as exc:
            print("weekend markets refresh skipped: %s" % exc)
    update_homepage(events)
    return 0


if __name__ == "__main__":
    sys.exit(main())
