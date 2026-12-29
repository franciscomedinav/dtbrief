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
      /* Scan-first index (Pepe, Dec 28, 2026): Next-up card, topic
         filters, quarter timeline, TBA strip — Signal Room --sr-*
         vars shared with From the Source v2 / Archive v2. */
      .ev-next { border:1px solid var(--sr-line); background:var(--sr-panel);
        border-radius:var(--sr-radius,14px); padding:22px; margin:0 0 26px; }
      .ev-next .ev-kicker { color:var(--sr-signal); }
      .ev-next h2 { font-family:"Sora",sans-serif; font-size:30px; margin:8px 0; }
      .ev-next h2 a { color:var(--sr-air); text-decoration:none; }
      .ev-next p { color:var(--sr-air-dim); line-height:1.6; margin:0 0 14px; }
      .ev-count { font-family:"IBM Plex Mono",monospace; color:var(--sr-volt-text);
        font-size:13px; letter-spacing:.1em; text-transform:uppercase; }
      .ev-btn { display:inline-block; background:var(--sr-signal); color:var(--sr-on-signal);
        font-weight:700; padding:10px 18px; border-radius:999px; text-decoration:none; margin-right:14px; }
      .ev-filters { display:flex; flex-wrap:wrap; gap:8px; margin:0 0 8px; }
      .ev-fchip { border:1px solid var(--sr-line); background:transparent; color:var(--sr-air-dim);
        border-radius:999px; padding:6px 14px; font-size:13px; cursor:pointer; }
      .ev-fchip[aria-pressed="true"] { background:var(--sr-signal); color:var(--sr-on-signal); font-weight:700; }
      .ev-q { font-family:"Sora",sans-serif; font-size:16px; color:var(--sr-signal); margin:22px 0 6px; }
      .ev-row { display:flex; flex-wrap:wrap; gap:4px 14px; align-items:baseline;
        padding:12px 4px; border-bottom:1px solid var(--sr-line-soft); }
      .ev-row .ev-when { flex:0 0 128px; font-family:"IBM Plex Mono",monospace;
        font-size:12px; color:var(--sr-air-faint); }
      .ev-row .ev-main { flex:1 1 260px; min-width:0; }
      .ev-row .ev-main a { color:var(--sr-air); font-weight:600; text-decoration:none; }
      .ev-row .ev-main a:hover { text-decoration:underline; }
      .ev-row .ev-short { display:block; color:var(--sr-air-dim); font-size:14px; line-height:1.5; }
      .ev-tag { font-size:11px; letter-spacing:.08em; text-transform:uppercase;
        color:var(--sr-signal); border:1px solid var(--sr-line); border-radius:999px; padding:2px 9px; }
      .ev-row .ev-links { font-size:13px; }
      .ev-tba { display:flex; flex-wrap:wrap; gap:8px; margin:0 0 8px; }
      .ev-tba a { border:1px dashed var(--sr-line); border-radius:999px; padding:7px 14px;
        color:var(--sr-air-dim); text-decoration:none; font-size:14px; }
      .ev-tba a b { color:var(--sr-air); font-weight:600; }
      .ev-feed { font-size:14px; margin:6px 0 0; }
      .ev-feed a { color:var(--sr-signal); font-weight:600; }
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


def state(ev):
    """(state, days_to_start) — days counted on Eastern dates."""
    start = parse(ev.get("start_utc"))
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


def watch_label(ev):
    """'How to watch' only when the link is a real watch page, not the
    organizer homepage (Dec 28, 2026 fix)."""
    w = (ev.get("watch_url") or "").rstrip("/")
    o = (ev.get("official_url") or "").rstrip("/")
    if w and w != o and "watch" in w:
        return "How to watch"
    return "Official site"


def date_label(ev):
    """Short range label in Eastern, e.g. 'Mon, Nov 30 - Fri, Dec 4, 2026'."""
    if ev.get("date_note"):
        return ev["date_note"] + ", 2027"
    start = parse(ev.get("start_utc"))
    if start is None:
        return "Date to be announced"
    end = parse(ev.get("end_utc")) or start
    s, e = start.astimezone(ET), end.astimezone(ET)
    if s.date() == e.date():
        return "%s, %d" % (_fmt_day(s), s.year)
    if s.year == e.year:
        return "%s - %s, %d" % (_fmt_day(s), _fmt_day(e), e.year)
    return "%s, %d - %s, %d" % (_fmt_day(s), s.year, _fmt_day(e), e.year)


def when_label(ev):
    """Full 'when' line: Eastern range + start time in local and Eastern."""
    start = parse(ev.get("start_utc"))
    if start is None:
        return "Date to be announced - the organizer has not confirmed one yet."
    if ev.get("date_note"):
        return ev["date_note"] + ", 2027 (Las Vegas)."
    local = start.astimezone(ZoneInfo(ev["tz"]))
    et = start.astimezone(ET)
    end = parse(ev.get("end_utc")) or start
    if start.astimezone(ET).date() == end.astimezone(ET).date():
        rng = _fmt_day_long(et)
    else:
        rng = "%s - %s" % (_fmt_day_long(start.astimezone(ET)),
                           _fmt_day_long(end.astimezone(ET)))
    t_local = local.strftime("%-I:%M %p ") + local.tzname()
    if ev["tz"] == "America/New_York":
        return "%s - starts %s Eastern." % (rng, t_local)
    t_et = et.strftime("%-I:%M %p Eastern")
    return "%s - starts %s local (%s)." % (rng, t_local, t_et)


def shell(title, description, url, body_css=True):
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


def _row(ev, links):
    return ('        <div class="ev-row" data-topic="%s">\n'
            '          <span class="ev-when">%s</span>\n'
            '          <span class="ev-main"><a href="%s.html">%s</a>'
            '<span class="ev-short">%s</span></span>\n'
            '          <span class="ev-tag">%s</span>\n'
            '          <span class="ev-links">%s</span>\n'
            '        </div>\n'
            % (esc(topic(ev)), esc(date_label(ev)), ev["slug"],
               esc(ev["name"]), esc(ev["short"]), esc(topic(ev)),
               "".join(links)))


def index_page(events):
    title = "Tech Events — Daily Tech Briefing"
    desc = ("The major tech events worth your time — dates, start times, "
            "what to expect and how to watch, in plain English.")
    top, tail = shell(title, desc, "https://dtbrief.com/events/")
    dated = sorted([e for e in events if e.get("start_utc")],
                   key=lambda e: e["start_utc"])
    upcoming = [e for e in dated if state(e)[0] in ("live", "upcoming")]
    past = [e for e in dated if state(e)[0] == "past"]
    expected = [e for e in events if not e.get("start_utc")]
    parts = [top]
    parts.append('      <article>\n')
    parts.append('        <div class="dateline-row">\n'
                 '          <span class="kicker" style="color:#0090C8;">Tech Events</span>\n'
                 '        </div>\n')
    parts.append('        <h1>Tech events, <span class="money">without the noise.</span></h1>\n')
    parts.append('        <p class="deck">The handful of tech events each year that are '
                 'actually worth your time — when they are, what to expect and how to '
                 'watch, in plain English. Dates checked against the organizer.</p>\n')
    # 1. Next up — large card, countdown, one main button. CES counts
    # down to Media Days (media_start_utc) and its main button is the
    # live hub, not the guide (Dec 28, 2026: hub is the main link).
    if upcoming:
        ev = upcoming[0]
        start = parse(ev.get("media_start_utc") or ev["start_utc"])
        days = (start.astimezone(ET).date() - NOW.astimezone(ET).date()).days
        count = ("Live now" if state(ev)[0] == "live" or days <= 0 else
                 "Tomorrow" if days == 1 else "In %d days" % days)
        if ev["slug"] == "ces-2027":
            main = '<a class="ev-btn" href="../ces-2027/">CES 2027 hub — live coverage</a>'
        else:
            main = '<a class="ev-btn" href="%s.html">Full guide</a>' % ev["slug"]
        parts.append(
            '        <section class="ev-next" data-topic="%s">\n'
            '          <div class="ev-meta"><span class="ev-kicker">Next up</span>'
            '<span class="ev-date">%s</span><span class="ev-count">%s</span></div>\n'
            '          <h2><a href="%s.html">%s</a></h2>\n'
            '          <p>%s</p>\n'
            '          <div>%s<span class="ev-links">'
            '<a href="%s.ics">Add to calendar</a></span></div>\n'
            '        </section>\n'
            % (esc(topic(ev)), esc(date_label(ev)), count, ev["slug"],
               esc(ev["name"]), esc(ev["short"]), main, ev["slug"]))
    # 2. Topic filters + calendar feed.
    chips = ['<button type="button" class="ev-fchip" data-v="All" '
             'aria-pressed="true">All</button>']
    for t in TOPICS:
        chips.append('<button type="button" class="ev-fchip" data-v="%s" '
                     'aria-pressed="false">%s</button>' % (esc(t), esc(t)))
    parts.append('        <div class="ev-filters">%s</div>\n' % "".join(chips))
    parts.append('        <p class="ev-feed"><a href="events.ics">Subscribe to the '
                 'calendar feed</a> — every dated event, updates as dates land.</p>\n')
    # 3. Timeline by quarter — compact rows.
    rest = upcoming[1:] if upcoming else []
    cur_q = None
    for ev in rest:
        s = parse(ev["start_utc"]).astimezone(ET)
        q = (s.year, (s.month - 1) // 3 + 1)
        if q != cur_q:
            cur_q = q
            parts.append('        <h2 class="ev-q ev-qhead" data-q="%d-Q%d">'
                         'Q%d %d</h2>\n' % (q[0], q[1], q[1], q[0]))
        links = ['<a href="%s.html">Guide</a>' % ev["slug"],
                 '<a href="%s.ics">Add to calendar</a>' % ev["slug"]]
        if ev.get("watch_url"):
            links.append('<a href="%s" target="_blank" rel="noopener">%s</a>'
                         % (html.escape(ev["watch_url"], quote=True),
                            watch_label(ev)))
        parts.append(_row(ev, links))
    # 4. Date to be announced — one compact strip, usual month, said once.
    if expected:
        parts.append('        <h2 class="ev-sec">Date to be announced</h2>\n')
        strip = []
        for ev in expected:
            usual = (" · " + esc(ev["usual_month"])) if ev.get("usual_month") else ""
            strip.append('<a href="%s.html" data-topic="%s"><b>%s</b>%s</a>'
                         % (ev["slug"], esc(topic(ev)), esc(ev["name"]), usual))
        parts.append('        <div class="ev-tba">%s</div>\n' % "".join(strip))
    # 5. Recently covered — coverage links under each event.
    if past:
        parts.append('        <h2 class="ev-sec">Recently covered</h2>\n')
        for ev in reversed(past):
            links = []
            cov = coverage_html(ev)
            if cov:
                links.append(cov)
            links.append('<a href="%s.html">Guide</a>' % ev["slug"])
            parts.append(_row(ev, links))
    parts.append(
        '        <script>\n'
        '        document.querySelectorAll(".ev-fchip").forEach(function(b){\n'
        '          b.addEventListener("click",function(){\n'
        '            document.querySelectorAll(".ev-fchip").forEach(function(x){'
        'x.setAttribute("aria-pressed","false");});\n'
        '            b.setAttribute("aria-pressed","true");\n'
        '            var v=b.getAttribute("data-v");\n'
        '            document.querySelectorAll("[data-topic]").forEach(function(el){\n'
        '              el.style.display=(v==="All"||el.getAttribute("data-topic")===v)?"":"none";});\n'
        '          });});\n'
        '        </script>\n')
    parts.append(BAND)
    parts.append('      </article>\n    </div>\n\n')
    parts.append(tail)
    page = "".join(parts)
    assert "cloudflareinsights" in page, "analytics beacon missing"
    return page


def event_page(ev):
    title = "%s — DTBrief Tech Events" % ev["name"]
    desc = esc(ev["short"])
    url = "https://dtbrief.com/events/%s.html" % ev["slug"]
    top, tail = shell(title, desc, url)
    parts = [top]
    parts.append('      <article class="ev-body">\n')
    parts.append('        <div class="dateline-row">\n'
                 '          <span class="kicker" style="color:#0090C8;">Tech Events</span>\n'
                 '        </div>\n')
    parts.append('        <h1>%s</h1>\n' % esc(ev["name"]))
    parts.append('        <p class="deck">%s</p>\n' % esc(ev["short"]))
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
                        esc(ev["official_url"].replace("https://", "")
                            .replace("www.", "").rstrip("/"))))
    parts.append('        </dl>\n')
    parts.append('        <h2 class="ev-sec">What it is</h2>\n')
    parts.append('        <p>%s</p>\n' % esc(ev["what"]))
    conf = ev.get("expect_confirmed") or []
    rep = ev.get("expect_reported") or []
    if conf or rep:
        parts.append('        <h2 class="ev-sec">What to expect</h2>\n')
        if conf:
            parts.append('        <p><strong>Confirmed:</strong></p>\n        <ul>\n')
            for item in conf:
                parts.append('          <li>%s</li>\n' % esc(item))
            parts.append('        </ul>\n')
        if rep:
            parts.append('        <p><strong>Widely reported — not confirmed:</strong></p>\n'
                         '        <ul>\n')
            for item in rep:
                parts.append('          <li>%s</li>\n' % esc(item))
            parts.append('        </ul>\n')
    parts.append('        <h2 class="ev-sec">How to watch</h2>\n')
    parts.append('        <p>%s</p>\n' % esc(ev.get("watch_note", "")))
    if ev.get("watch_url"):
        parts.append('        <p><a href="%s" target="_blank" rel="noopener">'
                     '%s</a></p>\n'
                     % (html.escape(ev["watch_url"], quote=True),
                        watch_label(ev)))
    if ev.get("start_utc"):
        parts.append('        <p><a href="%s.ics">Add to calendar</a> · '
                     '<a href="events.ics">Subscribe to the calendar feed</a></p>\n'
                     % ev["slug"])
    cov = coverage_html(ev)
    if cov:
        parts.append('        <h2 class="ev-sec">DTBrief coverage</h2>\n')
        parts.append('        <div class="ev-links">%s</div>\n' % cov)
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
                 ev["short"] + " Guide: https://dtbrief.com/events/%s.html"
                 % ev["slug"]),
             "LOCATION:%s" % _ics_escape(ev.get("city", "")),
             "URL:https://dtbrief.com/events/%s.html" % ev["slug"],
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
    """Compact card date label in Eastern, e.g. 'Nov 30 – Dec 4'."""
    start = parse(ev.get("media_start_utc") or ev.get("start_utc"))
    end = parse(ev.get("end_utc")) or start
    s, e = start.astimezone(ET), end.astimezone(ET)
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
        if ev.get("media_start_utc") and st == "upcoming":
            ms = parse(ev["media_start_utc"])
            days = (ms.astimezone(ET).date() - NOW.astimezone(ET).date()).days
        if st == "live":
            live.append((ev["start_utc"] or "", ev, st, days))
        elif st == "upcoming":
            upcoming.append((ev["start_utc"] or "", ev, st, days))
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
            '        <h3><a href="events/%s.html">%s</a></h3>\n'
            '        <p class="sr-where">%s</p>\n'
            '        <div class="sr-count">%s</div>\n'
            '      </div>'
            % (cls, _short_range(ev), flag, ev["slug"],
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
    open(os.path.join(OUT_DIR, "events.ics"), "w", encoding="utf-8",
         newline="").write(ics_calendar(dated))
    for ev in dated:
        open(os.path.join(OUT_DIR, ev["slug"] + ".ics"), "w",
             encoding="utf-8", newline="").write(ics_calendar([ev]))
    print("events/*.ics written: feed + %d events" % len(dated))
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
