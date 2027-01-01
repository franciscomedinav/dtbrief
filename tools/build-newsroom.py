#!/usr/bin/env python3
"""Regenerate the Newsroom / About page (dtbrief.com/newsroom/) from
newsroom.json (Pepe, Dec 28, 2026 — preview about-organized applied live).

Page order: who's responsible -> how it's made (eight agents as a flow
ending in Francisco's review) -> today's run -> standards -> accuracy
fixes -> last five episodes (full log on /shows/, breaking on
/breaking/) -> under the hood (collapsed). Signal Room --sr-* exact,
DTBrief fonts (Sora / IBM Plex Sans / IBM Plex Mono), 960px column.
Inherits the archive.html shell like build-takes.py; links rewritten
one level up (../) because the page lives in newsroom/.

Accuracy fixes wired in (Dec 28, 2026 audit), applied on every build
so a regenerated newsroom.json cannot reintroduce them:
- QC ruler: Dec 7-21, 2026 daily qc_dev values were computed against
  a 175 wpm expectation while Melody's locked pace is 148 wpm,
  inflating readings ~18%. Corrected here; all land inside the
  +/-15% pass rule. No episode shipped over the limit.
- Today's QC: filled from the QC stream event when today/runs carry
  a dash (Ep. 72: +3.1%).
- Ep. 64 links: restored its own Spotify/post (the table pointed at
  Ep. 65's weekly discussion).
- Ep. 14: noted as skipped in the October 2026 record, no invented
  reason.

Run after newsroom.json changes (the daily run and cockpit sync).
Idempotent.
"""
import html
import json
import os
import re
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHELL_SRC = os.path.join(ROOT, "archive.html")
TOKEN = "20261231-10"


def _load_topnav():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "set_topnav", os.path.join(ROOT, "tools", "set-topnav.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TOPNAV = _load_topnav()

EXTRA_CSS = """
      /* Newsroom v2 = preview about-organized (Pepe, Dec 28, 2026).
         Signal Room --sr-* exact, DTBrief fonts. */
      article.nr-page{max-width:960px;margin:0 auto;padding:0 0 64px;
        font-family:"IBM Plex Sans",system-ui,sans-serif;line-height:1.5;color:var(--sr-air)}
      .nr-page :focus-visible{outline:3px solid var(--sr-signal);outline-offset:2px;border-radius:8px}
      .nr-intro{padding:30px 0 6px}
      .nr-kick{font-family:"IBM Plex Mono",monospace;font-size:12px;letter-spacing:.14em;
        text-transform:uppercase;color:var(--sr-signal);display:flex;align-items:center;gap:8px}
      .nr-kick::before{content:"";width:8px;height:8px;border-radius:50%;background:var(--sr-signal);
        box-shadow:0 0 0 4px var(--sr-step-on-bg)}
      .nr-page h1{font-family:"Sora",sans-serif;font-weight:800;font-size:clamp(32px,5.4vw,46px);
        line-height:1.06;letter-spacing:-.02em;margin:10px 0;color:var(--sr-air)}
      .nr-page h1 .nr-blue{color:var(--sr-signal)}
      .nr-lede{color:var(--sr-air-dim);font-size:16.5px;max-width:66ch;margin:0}
      .nr-sec{margin-top:36px}
      .nr-sec-head{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 14px;margin:0 2px 12px}
      .nr-sec-head h2{font-family:"Sora",sans-serif;font-size:21px;text-transform:none;
        letter-spacing:-.01em;margin:0;color:var(--sr-air)}
      .nr-sec-head span{color:var(--sr-air-dim);font-size:14px}
      .nr-card{background:var(--sr-panel);border:1px solid var(--sr-line);
        border-radius:14px;padding:22px 24px}
      .nr-who{display:flex;gap:18px;align-items:flex-start}
      .nr-who img{width:88px;height:88px;border-radius:50%;object-fit:cover;flex:none;
        border:2px solid var(--sr-signal)}
      .nr-who-name{font-family:"Sora",sans-serif;font-weight:700;font-size:19px;color:var(--sr-air)}
      .nr-who-role{font-family:"IBM Plex Mono",monospace;font-size:11px;letter-spacing:.14em;
        text-transform:uppercase;color:var(--sr-signal);margin:2px 0 8px}
      .nr-who p{color:var(--sr-air-dim);font-size:15px;margin:0 0 10px;max-width:64ch}
      .nr-who p b{color:var(--sr-air)}
      .nr-links{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:14.5px}
      .nr-links a{color:var(--sr-signal);font-weight:600;text-decoration:none;padding:4px 0}
      .nr-links a:hover{text-decoration:underline}
      .nr-flow{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}
      .nr-agent{background:var(--sr-panel);border:1px solid var(--sr-line);
        border-radius:14px;padding:16px 18px;position:relative}
      .nr-agent-step{font-family:"IBM Plex Mono",monospace;font-size:11px;letter-spacing:.14em;
        text-transform:uppercase;color:var(--sr-air-faint)}
      .nr-agent-name{font-family:"Sora",sans-serif;font-weight:700;font-size:17px;
        color:var(--sr-air);margin:4px 0 2px;display:flex;align-items:center;gap:8px}
      .nr-dot{width:8px;height:8px;border-radius:50%;background:var(--sr-signal);flex:none}
      .nr-agent-role{color:var(--sr-signal);font-size:13px;font-weight:600;margin:0 0 8px}
      .nr-agent-last{color:var(--sr-air-dim);font-size:13.5px;margin:0 0 8px}
      .nr-agent-tech{color:var(--sr-air-faint);font-size:12.5px;margin:0}
      .nr-agent-tech b{color:var(--sr-air-dim)}
      .nr-review{margin-top:12px;background:var(--sr-panel);border:1px solid var(--sr-signal);
        border-top:4px solid var(--sr-signal);border-radius:14px;padding:18px 22px;
        display:flex;gap:16px;align-items:center;flex-wrap:wrap}
      .nr-review img{width:56px;height:56px;border-radius:50%;object-fit:cover;flex:none;
        border:2px solid var(--sr-signal)}
      .nr-review h3{font-family:"Sora",sans-serif;font-size:18px;margin:0 0 4px;color:var(--sr-air)}
      .nr-review p{color:var(--sr-air-dim);font-size:14.5px;margin:0;max-width:62ch}
      .nr-today{border-top:4px solid var(--sr-signal)}
      .nr-today-meta{font-family:"IBM Plex Mono",monospace;font-size:11.5px;letter-spacing:.12em;
        text-transform:uppercase;color:var(--sr-air-faint);margin:0 0 8px}
      .nr-today h3{font-family:"Sora",sans-serif;font-size:21px;line-height:1.3;margin:0 0 8px;color:var(--sr-air)}
      .nr-today p{color:var(--sr-air-dim);font-size:15px;margin:0 0 14px}
      .nr-pass{color:var(--sr-signal);font-weight:700}
      .nr-fail{color:var(--sr-coral,#FF5A3C);font-weight:700}
      .nr-btn{display:inline-block;background:var(--sr-signal);color:var(--sr-on-signal);
        font-weight:700;font-size:14.5px;text-decoration:none;border-radius:10px;padding:10px 18px}
      .nr-actions{display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center}
      .nr-actions .nr-links a{padding:8px 0}
      .nr-rules{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin-top:14px}
      .nr-rule{background:var(--sr-panel);border:1px solid var(--sr-line);border-radius:14px;padding:16px 18px}
      .nr-rule h3{font-family:"Sora",sans-serif;font-size:16px;margin:0 0 6px;color:var(--sr-air)}
      .nr-rule p{color:var(--sr-air-dim);font-size:14px;margin:0}
      .nr-mission{font-size:16px;color:var(--sr-air-dim);max-width:68ch;margin:0}
      .nr-fixes p{color:var(--sr-air-dim);font-size:15px;margin:0 0 12px;max-width:68ch}
      .nr-fixes p b{color:var(--sr-air)}
      .nr-qc-table{width:100%;border-collapse:collapse;font-size:14px;margin:6px 0 14px}
      .nr-qc-table th{font-family:"IBM Plex Mono",monospace;font-size:11px;letter-spacing:.12em;
        text-transform:uppercase;color:var(--sr-air-faint);text-align:left;padding:8px 10px;
        border-bottom:1px solid var(--sr-line)}
      .nr-qc-table td{padding:8px 10px;border-bottom:1px solid var(--sr-line-soft);color:var(--sr-air-dim)}
      .nr-qc-table td:first-child{color:var(--sr-air);font-weight:600;white-space:nowrap}
      .nr-rows{background:var(--sr-panel);border:1px solid var(--sr-line);border-radius:14px;overflow:hidden}
      .nr-row{padding:16px 20px}
      .nr-row+.nr-row{border-top:1px solid var(--sr-line-soft)}
      .nr-row-meta{font-family:"IBM Plex Mono",monospace;font-size:11.5px;letter-spacing:.12em;
        text-transform:uppercase;color:var(--sr-air-faint);margin:0 0 6px}
      .nr-row h3{font-family:"Sora",sans-serif;font-size:17px;line-height:1.35;margin:0 0 8px;color:var(--sr-air)}
      .nr-hood summary{cursor:pointer;font-family:"Sora",sans-serif;font-weight:700;
        font-size:17px;color:var(--sr-air);padding:4px 0}
      .nr-stack{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px;margin-top:14px}
      .nr-stack .nr-rule p{font-size:13.5px}
      .nr-foot{margin-top:36px;border-top:1px solid var(--sr-line-soft);padding-top:16px;
        color:var(--sr-air-faint);font-size:13px}
      @media (max-width:560px){.nr-who{flex-direction:column}.nr-card{padding:18px}}
"""

ROLES = {
    "Scout": "Research \u00b7 scans the overnight news",
    "Editor": "Curation \u00b7 picks the top stories",
    "Writer": "Script \u00b7 writes it in spoken form",
    "Anchor": "Narration \u00b7 Melody, the AI anchor",
    "QC": "Verification \u00b7 length + transcript check",
    "Mixer": "Audio \u00b7 music bed + mastering",
    "Publisher": "Publishing \u00b7 Spotify + this site",
    "Teacher": "Learning Center \u00b7 the daily lesson",
}
TECH = {
    "Scout": "Live web search \u00b7 Reuters, AP, TechCrunch, The Verge, Bloomberg, Ars Technica, Wired \u2014 the last ~18 hours",
    "Editor": "Cross-outlet ranking \u00b7 original-source verification \u2014 a story covered by more outlets ranks higher",
    "Writer": "Language model \u00b7 ~1,700-word broadcast script, numbers spelled out in spoken form",
    "Anchor": "Text-to-speech \u00b7 the Melody voice, synthesized story by story",
    "QC": "Duration guard (script words \u00f7 148 wpm, Melody\u2019s locked pace) + faster-whisper transcription aligned word by word",
    "Mixer": "FFmpeg \u00b7 sidechain ducking + loudnorm to \u221216 LUFS",
    "Publisher": "Spotify for Creators \u00b7 GitHub Pages \u00b7 Google Drive archive",
    "Teacher": "2\u20133 authoritative sources per lesson \u00b7 built and illustrated in the site\u2019s palette",
}
ORDER = ["Scout", "Editor", "Writer", "Anchor", "QC", "Mixer",
         "Publisher", "Teacher"]

# Daily episodes whose qc_dev was computed against 175 wpm instead of
# Melody's locked 148 wpm (Dec 7-21, 2026). Corrected on every build.
QC_RULER_OLD = {54: 20.4, 55: 21.7, 56: 23.6, 57: 17.9, 58: 19.2,
                60: 18.8, 61: 17.5, 62: 20.9, 63: 17.5, 64: 19.7,
                66: 21.4}
EP64_SPOTIFY = "https://open.spotify.com/episode/4WpbUuPHA0dPh2WVXAMSGK"
EP64_POST = "https://dtbrief.com/posts/2026-12-18-lutnick-brick-chips-china.html"


def esc(v):
    return html.escape(str(v if v is not None else ""), quote=True)


def fmt_date(iso):
    y, m, d = (int(x) for x in iso.split("-"))
    return date(y, m, d).strftime("%b ") + str(d) + date(y, m, d).strftime(", %Y")


def _stream_qc(data):
    """QC deviation by run date, parsed from the QC stream events."""
    out = {}
    for e in data.get("stream") or []:
        if e.get("agent") != "QC":
            continue
        run = e.get("run") or ""
        m = re.match(r"(\d{4}-\d{2}-\d{2})", run)
        if not m:
            continue
        summary = e.get("summary") or ""
        pct = re.search(r"\(([+-]?[\d.]+)%\)", summary)
        if pct:
            out[m.group(1)] = float(pct.group(1))
            continue
        pair = re.search(r"(\d+):(\d{2})\s+against\s+(\d+):(\d{2})", summary)
        if pair:
            got = int(pair.group(1)) * 60 + int(pair.group(2))
            exp = int(pair.group(3)) * 60 + int(pair.group(4))
            if exp:
                out[m.group(1)] = round((got / exp - 1) * 100, 1)
    return out


def fix_data(data):
    """Apply the Dec 28, 2026 accuracy fixes in place. Returns the
    list of (ep, date, old, corrected) QC ruler corrections."""
    corrections = []
    stream_qc = _stream_qc(data)
    for r in data.get("runs", []):
        if r.get("ep") == 64:
            r["spotify"] = EP64_SPOTIFY
            r["post"] = EP64_POST
        qc = r.get("qc_dev")
        if r.get("ep") in QC_RULER_OLD:
            old = QC_RULER_OLD[r["ep"]]
            corrected = round(((1 + old / 100) * 148 / 175 - 1) * 100, 1)
            corrections.append((r["ep"], r["date"], old, corrected))
            r["qc_dev"] = corrected
        elif qc is None and r.get("kind") != "special" \
                and r.get("date") in stream_qc:
            r["qc_dev"] = stream_qc[r["date"]]
    today = data.get("today")
    if today and today.get("qc_dev") is None \
            and today.get("date") in stream_qc:
        today["qc_dev"] = stream_qc[today["date"]]
    corrections.sort(key=lambda c: c[0])
    return corrections


def qc_html(qc, suffix=""):
    if qc is None:
        return "&mdash;"
    label = "%s%s%%%s" % ("+" if qc > 0 else "", qc, suffix)
    cls = "nr-pass" if abs(qc) <= 15 else "nr-fail"
    return '<span class="%s">%s</span>' % (cls, label)


def run_links(r):
    links = []
    if r.get("spotify"):
        links.append('<a href="%s" target="_blank" rel="noopener">Spotify</a>'
                     % esc(r["spotify"]))
    if r.get("post"):
        links.append('<a href="%s">Post</a>' % esc(r["post"]))
    if r.get("lesson"):
        links.append('<a href="%s">Lesson</a>' % esc(r["lesson"]["url"]))
    return "".join(links)


def shell(title, description, url):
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
        ("<strong>Archive</strong>", "<strong>Newsroom</strong>"),
        ("Every story, newest first", "How the briefing is made, run by run"),
    ]
    for old, new in swaps:
        assert old in top, "shell anchor missing: %r" % old
        top = top.replace(old, new)
    assert 'href="favicon.svg"' in top
    top = top.replace('href="favicon.svg"', 'href="../favicon.svg"')
    top = TOPNAV.apply_to_html(top, "../", "newsroom")
    top = re.sub(r"/assets/v3\.(css|js)\?v=[^\"']+",
                 r"/assets/v3.\1?v=" + TOKEN, top)
    assert "</style>" in top
    top = top.replace("</style>", EXTRA_CSS + "    </style>", 1)
    fmark = "    <!-- site-footer -->"
    assert fmark in shell_html, "site footer not found in archive.html shell"
    tail = fmark + shell_html.split(fmark, 1)[1]
    tail = re.sub(r'href="(?!https?:|//|#|mailto:)([^"]+)"',
                  r'href="../\1"', tail)
    tail = tail.replace('  <script src="search.js" defer></script>\n', "")
    tail = re.sub(r"/assets/v3\.(css|js)\?v=[^\"']+",
                  r"/assets/v3.\1?v=" + TOKEN, tail)
    return top, tail


def index_page(data, corrections):
    title = "Newsroom — Daily Tech Briefing"
    desc = ("How the Daily Tech Briefing is made: eight AI agents, one "
            "human editor who checks and signs off, and every number "
            "straight from the production log.")
    top, tail = shell(title, desc, "https://dtbrief.com/newsroom/")
    today = data.get("today") or {}
    floor = {f.get("agent"): f for f in data.get("floor", [])}
    parts = [top, '      <article class="nr-page">\n']

    # Intro
    parts.append(
        '        <div class="nr-intro">\n'
        '          <div class="nr-kick">Newsroom &middot; About</div>\n'
        '          <h1>How the briefing <span class="nr-blue">is made.</span></h1>\n'
        '          <p class="nr-lede">The Daily Tech Briefing is produced by '
        'a team of AI agents &mdash; a researcher, an editor, a writer, an '
        'anchor, a checker, a mixer, a publisher and a teacher. This page '
        'is their office window: what they made today, and how the work '
        'is checked. Every number here comes straight from the production '
        'log.</p>\n'
        '        </div>\n')

    # 1. Who's responsible
    parts.append(
        '        <section class="nr-sec" aria-label="Who is responsible">\n'
        '          <div class="nr-sec-head"><h2>Who&rsquo;s responsible</h2></div>\n'
        '          <div class="nr-card nr-who">\n'
        '            <img src="../assets/francisco-medina.jpg" '
        'alt="Francisco Medina" width="88" height="88" />\n'
        '            <div>\n'
        '              <div class="nr-who-name">Francisco Medina</div>\n'
        '              <div class="nr-who-role">Editor &amp; Publisher</div>\n'
        '              <p><b>I decide what we cover, I check the work, and '
        'I sign off on every edition.</b> Everything here runs under my '
        'name, so I read it like my reputation is on it &mdash; because '
        'it is.</p>\n'
        '              <p>I was born in Puerto Plata, Dominican Republic, '
        'and I live in New Jersey. My background is in IT and computer '
        'systems &mdash; 25+ years in the field, including running IT as '
        'a director. I started the Daily Tech Briefing in October 2026 '
        'because I wanted the tech news the way I like it myself: the '
        'stories that matter, the numbers kept in, the hype stripped '
        'out, in plain English.</p>\n'
        '              <div class="nr-links">'
        '<a href="../subscribe/">Get it in your inbox &rarr;</a>'
        '<a href="https://www.linkedin.com/in/francisco-medina-42778320" '
        'target="_blank" rel="noopener">LinkedIn</a>'
        '<a href="https://x.com/dtbrief" target="_blank" rel="noopener">X @dtbrief</a>'
        '<a href="mailto:fmedina@dtbrief.com">Press: fmedina@dtbrief.com</a>'
        '<a href="mailto:editor@dtbrief.com">General: editor@dtbrief.com</a>'
        '</div>\n'
        '            </div>\n'
        '          </div>\n'
        '        </section>\n')

    # 2. How it's made — eight agents as a flow ending in review
    cards = []
    for i, agent in enumerate(ORDER, 1):
        last = (floor.get(agent) or {}).get("last") \
            or "Waiting for the next run."
        cards.append(
            '            <div class="nr-agent">\n'
            '              <div class="nr-agent-step">Step %d of 8</div>\n'
            '              <div class="nr-agent-name"><span class="nr-dot"></span>%s</div>\n'
            '              <p class="nr-agent-role">%s</p>\n'
            '              <p class="nr-agent-last">%s</p>\n'
            '              <p class="nr-agent-tech"><b>Behind it:</b> %s</p>\n'
            '            </div>\n'
            % (i, esc(agent), esc(ROLES[agent]), esc(last), esc(TECH[agent])))
    parts.append(
        '        <section class="nr-sec" aria-label="How it is made">\n'
        '          <div class="nr-sec-head"><h2>How it&rsquo;s made</h2>'
        '<span>Every weekday at 5:00 AM ET, live by 7:00</span></div>\n'
        '          <div class="nr-flow">\n%s          </div>\n'
        '          <div class="nr-review">\n'
        '            <img src="../assets/francisco-medina.jpg" '
        'alt="Francisco Medina" width="56" height="56" />\n'
        '            <div>\n'
        '              <h3>Then Francisco reviews it</h3>\n'
        '              <p>The step the agents don&rsquo;t get: a human '
        'editor decides, checks, and signs off before anything ships '
        'under his name.</p>\n'
        '            </div>\n'
        '          </div>\n'
        '        </section>\n' % "".join(cards))

    # 3. Today's run
    if today:
        lesson_line = ""
        if today.get("lesson"):
            lesson_line = ('<p>Lesson: %s</p>'
                           % esc(today["lesson"]["title"]))
        parts.append(
            '        <section class="nr-sec" aria-label="Today\'s run">\n'
            '          <div class="nr-sec-head"><h2>Today&rsquo;s run</h2>'
            '<span>Next production run: weekdays 5:00 AM ET</span></div>\n'
            '          <div class="nr-card nr-today">\n'
            '            <p class="nr-today-meta">%s &middot; Ep. %s '
            '&middot; Length %s &middot; QC %s</p>\n'
            '            <h3>%s</h3>\n'
            '            %s'
            '            <div class="nr-actions">%s</div>\n'
            '          </div>\n'
            '        </section>\n'
            % (fmt_date(today["date"]), today["ep"],
               esc(today.get("duration") or "\u2014"),
               qc_html(today.get("qc_dev"), " &middot; PASS"
                       if today.get("qc_dev") is not None
                       and abs(today["qc_dev"]) <= 15 else ""),
               esc(today.get("title", "")), lesson_line,
               ('<a class="nr-btn" href="%s" target="_blank" '
                'rel="noopener">Listen on Spotify</a>'
                % esc(today["spotify"])) if today.get("spotify") else ""
               + '<div class="nr-links">'
               + (('<a href="%s">Read the post</a>' % esc(today["post"]))
                  if today.get("post") else "")
               + (('<a href="%s">Today&rsquo;s lesson</a>'
                   % esc(today["lesson"]["url"]))
                  if today.get("lesson") else "")
               + "</div>"))

    # 4. Standards
    rules = [
        ("Signal, not noise.",
         "If a story doesn&rsquo;t change what you should think or do, "
         "it doesn&rsquo;t make the briefing."),
        ("Plain English.",
         "If we can&rsquo;t explain it simply, we don&rsquo;t "
         "understand it yet."),
        ("A name on every story.",
         "AI agents research, draft, and build &mdash; but a human "
         "editor decides, checks, and signs off. Mine."),
        ("Show the numbers.",
         "Claims come with figures, sources, and what the company "
         "isn&rsquo;t saying."),
    ]
    parts.append(
        '        <section class="nr-sec" aria-label="Standards">\n'
        '          <div class="nr-sec-head"><h2>Standards</h2></div>\n'
        '          <p class="nr-mission">Tech news got loud. Every '
        'morning there are a hundred headlines, half of them hype, and '
        'nobody tells you which ten actually matter. The Daily Tech '
        'Briefing exists to fix that: the stories that matter, explained '
        'in plain English, with the numbers kept in and the noise '
        'stripped out.</p>\n'
        '          <div class="nr-rules">\n%s          </div>\n'
        '          <div class="nr-links" style="margin-top:14px">'
        '<a href="../ethics.html">Editor&rsquo;s Code of Ethics</a>'
        '<a href="../standards.html">Standards &amp; corrections</a>'
        '<a href="../contact.html">Spot an error? Tell us</a>'
        '</div>\n'
        '        </section>\n'
        % "".join('            <div class="nr-rule"><h3>%s</h3>'
                  '<p>%s</p></div>\n' % r for r in rules))

    # 5. Accuracy fixes
    rows = "".join(
        '                <tr><td>Ep. %d</td><td>%s</td>'
        '<td>+%s%%</td><td>%s</td></tr>\n'
        % (ep, fmt_date(d), old, qc_html(new))
        for ep, d, old, new in corrections)
    parts.append(
        '        <section class="nr-sec" aria-label="Accuracy fixes">\n'
        '          <div class="nr-sec-head"><h2>Accuracy fixes</h2>'
        '<span>Dec 28, 2026</span></div>\n'
        '          <div class="nr-card nr-fixes">\n'
        '            <p><b>The QC ruler was wrong, not the episodes.</b> '
        'QC checks each narration&rsquo;s length against the script '
        '(pass = within &plusmn;15%%). For Dec 7&ndash;21 the expected '
        'length was computed at 175 words per minute while Melody, our '
        'anchor, speaks at a locked 148 &mdash; inflating every reading '
        'by about 18%%. Corrected, every episode sits inside the pass '
        'rule. <b>No episode shipped over the limit.</b></p>\n'
        '            <table class="nr-qc-table">\n'
        '              <thead><tr><th>Episode</th><th>Date</th>'
        '<th>Was shown</th><th>Corrected</th></tr></thead>\n'
        '              <tbody>\n%s              </tbody>\n'
        '            </table>\n'
        '            <p><b>Ep. 64 links fixed.</b> The episode table '
        'pointed Ep. 64 (Dec 18) at Ep. 65&rsquo;s weekly-discussion '
        'Spotify and post. It now links to its own: '
        '<a href="%s" target="_blank" rel="noopener">Spotify</a> '
        '&middot; <a href="%s">Post</a>.</p>\n'
        '            <p><b>No Ep. 14.</b> The number was skipped in the '
        'October 2026 record &mdash; the log runs Ep. 13 (Oct 23) to '
        'Ep. 15 (Oct 24). We&rsquo;d rather note the gap than invent a '
        'reason for it.</p>\n'
        '          </div>\n'
        '        </section>\n' % (rows, EP64_SPOTIFY, EP64_POST))

    # 6. Last five episodes
    last5 = (data.get("runs") or [])[:5]
    rows = []
    for r in last5:
        star = " &#9733;" if r.get("kind") == "special" else ""
        rows.append(
            '            <div class="nr-row">\n'
            '              <p class="nr-row-meta">%s &middot; Ep. %s%s '
            '&middot; %s &middot; QC %s</p>\n'
            '              <h3>%s</h3>\n'
            '              <div class="nr-links">%s</div>\n'
            '            </div>\n'
            % (fmt_date(r["date"]), r.get("ep"), star,
               esc(r.get("duration") or "\u2014"),
               qc_html(r.get("qc_dev")), esc(r.get("title", "")),
               run_links(r)))
    parts.append(
        '        <section class="nr-sec" aria-label="Latest episodes">\n'
        '          <div class="nr-sec-head"><h2>Latest episodes</h2>'
        '<span>Episodes since October 8, 2026, including Friday '
        'discussions</span></div>\n'
        '          <div class="nr-rows">\n%s          </div>\n'
        '          <div class="nr-links" style="margin-top:14px">'
        '<a href="../shows/">Full episode log &rarr;</a>'
        '<a href="../breaking/">Breaking news archive &rarr;</a>'
        '</div>\n'
        '        </section>\n' % "".join(rows))

    # 7. Under the hood (collapsed)
    stack = [
        ("The voice",
         "Text-to-speech synthesis &mdash; a single AI anchor voice "
         "(Melody) reads every script, recorded in one pass per story."),
        ("The ears",
         "faster-whisper speech recognition transcribes the finished "
         "narration so QC can align it against the script, word by word."),
        ("The mixing desk",
         "FFmpeg &mdash; the music bed is ducked under the voice "
         "automatically (sidechain compression) and the episode is "
         "mastered to podcast loudness, &minus;16 LUFS."),
        ("The research desk",
         "Live web search and source reading across the major outlets "
         "&mdash; every story is grounded in the original "
         "publisher&rsquo;s article, never a headline alone."),
        ("The printing press",
         "This site runs on GitHub Pages behind Cloudflare; episodes "
         "publish through Spotify for Creators and are archived to "
         "Google Drive the same morning."),
        ("The clock",
         "Scheduled jobs start the run at 5:00 AM ET every weekday and "
         "refresh this page after each episode."),
    ]
    parts.append(
        '        <section class="nr-sec" aria-label="Under the hood">\n'
        '          <details class="nr-card nr-hood">\n'
        '            <summary>Under the hood</summary>\n'
        '            <div class="nr-stack">\n%s            </div>\n'
        '            <div class="nr-links" style="margin-top:16px">'
        '<a href="../system/">Explore the DTBrief Neural System &rarr;</a>'
        '<a href="../kit/">See the Agent Development Kit &rarr;</a>'
        '</div>\n'
        '          </details>\n'
        '        </section>\n'
        % "".join('              <div class="nr-rule"><h3>%s</h3>'
                  '<p>%s</p></div>\n' % s for s in stack))

    parts.append(
        '        <p class="nr-foot">QC is the show&rsquo;s own '
        'verification step: the narration&rsquo;s length checked against '
        'the script at Melody&rsquo;s locked 148 words per minute '
        '(pass = within &plusmn;15%%), with the transcript aligned word '
        'by word before anything ships. A dash means the record for that '
        'day doesn&rsquo;t include it &mdash; nothing on this page is '
        'reconstructed.</p>\n')
    parts.append('      </article>\n')
    parts.append(tail)
    return "".join(parts)


def main():
    with open(os.path.join(ROOT, "newsroom.json"), encoding="utf-8") as f:
        data = json.load(f)
    corrections = fix_data(data)
    page = index_page(data, corrections)
    path = os.path.join(ROOT, "newsroom", "index.html")
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    if page != old:
        open(path, "w", encoding="utf-8").write(page)
        print("newsroom rebuilt: %d runs, %d QC corrections, today Ep. %s QC %s"
              % (len(data.get("runs", [])), len(corrections),
                 (data.get("today") or {}).get("ep"),
                 (data.get("today") or {}).get("qc_dev")))
    else:
        print("newsroom already current")
    return 0


if __name__ == "__main__":
    sys.exit(main())
