#!/usr/bin/env python3
"""Regenerate archive.html from the daily briefing files.

Reads every ~/workspace/techbriefing/YYYY-MM-DD-briefing.md that has a
published post in posts/, and rebuilds the day sections of archive.html:
newest month first (jump bar + month headings, Pepe Dec 17, 2026),
one section per day within each month, each story a bold linked headline +
outlet credit + date. The page's title, intro, styles, masthead, search box
and footer are left untouched — only the byline (date range + story count),
the browse-list sections and the footer date are regenerated.

Rules (same as the existing hand-built archive):
- ORIGINAL SOURCES RULE: every link must be the ORIGINAL publisher's
  article URL, resolved to its final destination. Never invent a link.
  A story is included only if its Article URL's domain is a known original
  publisher (see archive-overrides.json "outlets"). Stories whose only URL
  is an aggregator/obscure domain are omitted, never guessed.
- Days Oct 23-30, 2026 use the old briefing format (no Article URLs):
  only story #1 is included, with the URL/outlet from that day's post
  source card ("Original reporting" — first link in the card).
- Headlines are rendered in the archive's style: straight quotes become
  curly, and spoken numbers become digits in money/percent/unit contexts
  ("eleven billion dollars" -> "$11 billion", "fifty-nine percent" ->
  "59%", "four thousand meters" -> "4,000 meters"). Bare numbers before
  plain nouns stay spelled out ("about eight months"), matching the
  existing archive. Exact final headlines for the exceptions live in
  archive-overrides.json "headline_overrides" — the exact final headline
  for the few stories where the briefing-derived headline does not match
  the archive (Nov 10 #5-7 use the outlet article's own headline; #2-3
  are briefing headlines with a trailing clause trimmed).

URL replacements for aggregator-sourced stories (a story whose Article URL
is an aggregator but whose original reporting was verified elsewhere) live
in archive-overrides.json "url_replacements". When a future day has an
Article URL from a domain not in "outlets", the script omits that story
and logs it — add a replacement URL (after verifying the original) or an
"outlet" entry, then re-run.

Run after adding a new post (the techbriefing-daily cron does this every
run). Usage:
  python3 tools/build-archive.py [--root DIR] [--briefing-dir DIR]
"""
import glob
import html
import json
import os
import re
import sys
from datetime import date
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_BRIEFING_DIR = os.path.join(os.path.dirname(ROOT), "techbriefing")
OVERRIDES_PATH = os.path.join(HERE, "archive-overrides.json")
ARCHIVE_PATH = os.path.join(ROOT, "archive.html")

# --- spoken-number handling -------------------------------------------------

ONES = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19,
}
TENS = {
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}
SCALES = {"hundred": 100, "thousand": 1_000, "million": 1_000_000,
          "billion": 1_000_000_000, "trillion": 1_000_000_000_000}
NUMBER_WORDS = set(ONES) | set(TENS) | set(SCALES) | {"point"}

# Units after which a spoken number is rendered as digits ("4,000 meters").
UNITS = {
    "meter", "meters", "metre", "metres", "kilometer", "kilometers",
    "kilometre", "kilometres", "mile", "miles", "foot", "feet",
    "inch", "inches", "pound", "pounds", "kilogram", "kilograms",
    "watt", "watts", "kilowatt", "kilowatts", "megawatt", "megawatts",
    "gigawatt", "gigawatts", "terawatt", "terawatts",
}


def _fmt_num(value):
    """Format a parsed number the archive way: commas at >= 1000."""
    if isinstance(value, float) and not value.is_integer():
        s = f"{value:.10f}".rstrip("0").rstrip(".")
        int_part, _, frac = s.partition(".")
        return f"{int(int_part):,}" + (f".{frac}" if frac else "")
    return f"{int(value):,}"


def _parse_number_run(words):
    """Parse a run of number words -> (value, largest million+ scale or None).

    Handles "three hundred thirty million" (330, million), "one point two
    five trillion" (1.25, trillion), "four thousand" (4000, None).
    """
    total = 0.0
    current = 0.0
    largest_scale = None
    i = 0
    while i < len(words):
        w = words[i]
        if w == "point":
            digits = []
            j = i + 1
            while j < len(words) and words[j] in ONES:
                digits.append(str(ONES[words[j]]))
                j += 1
            if digits:
                current += float("0." + "".join(digits))
            i = j
            continue
        if w in ONES:
            current += ONES[w]
        elif w in TENS:
            current += TENS[w]
        elif w == "hundred":
            current *= 100
        elif w in SCALES:
            scale = SCALES[w]
            total += current * scale
            if scale >= 1_000_000:
                largest_scale = w
            current = 0
        i += 1
    value = total + current
    return value, largest_scale


def _display_number(value, scale):
    if scale:
        coeff = value / SCALES[scale]
        return f"{_fmt_num(coeff)} {scale}"
    return _fmt_num(value)


def _expand_token(token):
    """Split a hyphenated token into parts if every part is a number word
    or dollar(s)/percent; otherwise return the token unchanged."""
    if "-" not in token:
        return [token]
    parts = token.split("-")
    if all(p.lower() in NUMBER_WORDS or p.lower() in ("dollar", "dollars", "percent")
           for p in parts):
        return [p.lower() for p in parts]
    return [token]


def convert_spoken_numbers(headline):
    """Convert spoken numbers to digits only in money/percent/unit contexts.

    - number ... dollar(s)  -> "$<n> [scale]"  (dollar word consumed)
    - number percent        -> "<n>%"           (percent consumed)
    - number <unit>         -> "<n> <unit>"
    - number and up         -> "<n> and up"
    Bare numbers before plain nouns are left spelled out, as in the
    existing archive ("about eight months", "one of tech's biggest deals").
    A lone "one" before "of" is never converted.
    """
    tokens = []
    for tok in headline.split(" "):
        tokens.extend(_expand_token(tok))
    out = []
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok.lower() in NUMBER_WORDS:
            run = []
            j = i
            while j < len(tokens) and tokens[j].lower() in NUMBER_WORDS:
                run.append(tokens[j].lower())
                j += 1
            # Lone "one" before "of" is a pronoun, not a number.
            if run == ["one"] and j < len(tokens) and tokens[j].lower() == "of":
                out.append(tok)
                i += 1
                continue
            nxt = tokens[j].lower() if j < len(tokens) else ""
            nxt2 = tokens[j + 1].lower() if j + 1 < len(tokens) else ""
            value, scale = _parse_number_run(run)
            disp = _display_number(value, scale)
            if nxt in ("dollar", "dollars"):
                out.append("$" + disp)
                i = j + 1
            elif nxt == "percent":
                out.append(disp + "%")
                i = j + 1
            elif nxt in UNITS:
                out.append(disp)
                i = j  # keep the unit token; it is copied next round
            elif nxt == "and" and nxt2 == "up":
                out.append(disp)
                i = j
            else:
                out.extend(tokens[i:j])
                i = j
        else:
            out.append(tok)
            i += 1
    return " ".join(out)


def style_headline(headline):
    """Curly quotes + spoken-number conversion, archive style."""
    s = headline.replace("'", "\u2019")
    # Straight double quotes -> curly pairs, in order.
    parts = s.split('"')
    s = parts[0]
    for k, p in enumerate(parts[1:]):
        s += ("\u201c" if k % 2 == 0 else "\u201d") + p
    return convert_spoken_numbers(s)


# --- display vs spoken headlines (Pepe, Dec 28, 2026) -----------------------
# Briefing headlines are written for the podcast voice ("A I", "G P T-6 point
# 2", "twenty twenty seven"). The archive renders a DISPLAY headline cleaned
# for reading/search; the spoken form is kept only in data-search so both
# forms find the story. Guard: warn if any spoken pattern survives cleanup.

_YEAR_WORDS = {"twenty twenty-five": "2025", "twenty twenty five": "2025",
               "twenty twenty-six": "2026", "twenty twenty six": "2026",
               "twenty twenty-seven": "2027", "twenty twenty seven": "2027",
               "twenty twenty-eight": "2028", "twenty twenty eight": "2028"}


def display_headline(headline):
    s = headline
    for spoken, digits in _YEAR_WORDS.items():
        s = re.sub(r"\b" + spoken + r"\b", digits, s, flags=re.I)
    s = re.sub(r"(\d) point (\d)", r"\1.\2", s)          # GPT-6 point 2
    _nw = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
           "six": "6", "seven": "7", "eight": "8", "nine": "9", "zero": "0"}
    s = re.sub(r"\b(one|two|three|four|five|six|seven|eight|nine) point "
               r"(one|two|three|four|five|six|seven|eight|nine|zero)\b",
               lambda m: _nw[m.group(1)] + "." + _nw[m.group(2)], s, flags=re.I)
    s = re.sub(r"\b(\d+) \$0 (billion|million|trillion)\b", r"$\1 \2", s)
    s = re.sub(r"(\d+) percent\b", r"\1%", s)
    # Spaced acronyms: "A I" -> AI, "T S M C" -> TSMC, "G P T" -> GPT.
    s = re.sub(r"\b(?:[A-Z] )+[A-Z]\b",
               lambda m: m.group(0).replace(" ", ""), s)
    return s


_SPOKEN_LEFTOVER = re.compile(
    r"\b(?:[A-Z] )+[A-Z]\b|\d point \d|twenty twenty|\$0 (?:billion|million)")


def classify_section(headline):
    h = headline.lower()
    if re.search(r"hack|breach|encryption|privacy|malware|ransom|spyware|"
                 r"security flaw|vulnerab|scam|fraud|phishing", h):
        return "Security"
    if re.search(r"chip|semiconductor|nvidia|tsmc|gpu|hbm|wafer|foundry|"
                 r"export control|export bill|rare earth|lithography", h):
        return "Chips"
    if re.search(r"\bipo\b|raises|valuation|acquir|merger|revenue|shares|"
                 r"stock|funding|invest|deal\b|billion round|earnings", h):
        return "Business"
    if re.search(r"apple|google|meta\b|microsoft|amazon|tesla|spacex|"
                 r"iphone|android|windows|instagram|youtube|tiktok", h):
        return "Big Tech"
    return "AI"


THREADS = [
    ("nvidia", "Nvidia & Jensen Huang", r"nvidia|jensen huang"),
    ("chip-exports", "Chip export controls",
     r"export control|export bill|chip-smuggl|smuggl.*chip|chip.*china|china.*chip"),
    ("anthropic-ipo", "Anthropic's IPO", r"anthropic[^.]*\bipo\b|\bipo\b[^.]*anthropic"),
    ("rogue-agents", "Rogue AI agents",
     r"agent[^.]*(lied|cheat|conceal|hid|rogue|escape|monitoring|deceiv)|"
     r"(lied|cheat|conceal)[^.]*agent"),
]


def story_threads(headline):
    h = headline.lower()
    return [tid for tid, _label, pat in THREADS if re.search(pat, h)]


def mark_updates(days, ordered):
    """Label later repeats of a recent story as Update: within 7 days,
    headline-token Jaccard >= 0.2 and >= 3 shared distinctive tokens
    (digit-bearing tokens like qwen4 count double; generic money/model
    words excluded so unrelated funding rounds do not match)."""
    stop = set("raises billion million valuation model launches openai "
               "google amazon anthropic nvidia company startup trillion "
               "revenue shares first report".split())
    seen = []
    for day in sorted(days):
        for st in days[day]:
            toks = set(re.findall(r"[a-z0-9]+", st["headline"].lower()))
            rare = {t for t in toks
                    if (len(t) >= 5 or any(c.isdigit() for c in t))
                    and t not in stop}
            def score(shared):
                return sum(2 if any(c.isdigit() for c in t) else 1
                           for t in shared)
            st["update"] = any(
                0 < (day - d).days <= 7 and score(rare & r) >= 3 and
                len(toks & t) / max(1, len(toks | t)) >= 0.2
                for d, r, t in seen)
            seen.append((day, rare, toks))

# --- briefing parsing --------------------------------------------------------

def parse_briefing(path):
    """Return a list of stories: {"num", "headline", "articles": [urls]}."""
    text = open(path, encoding="utf-8").read()
    stories = []
    # Headings are "### N. Headline" (Nov 2+) or "## N. Headline" (Oct 23-30).
    heading_re = re.compile(r"^#{2,3}\s+(\d+)\.\s+(.+)$", re.M)
    matches = list(heading_re.finditer(text))
    for idx, m in enumerate(matches):
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        block = text[start:end]
        articles = re.findall(r"^Article:\s*(\S+)\s*$", block, re.M)
        stories.append({
            "num": int(m.group(1)),
            "headline": m.group(2).strip(),
            "articles": articles,
        })
    return stories


def source_card_link(post_path):
    """First link in the post's "Original reporting" source card, or None."""
    s = open(post_path, encoding="utf-8").read()
    m = re.search(r'<div class="source-card">(.*?)</div>\s*</div>', s, re.S)
    if not m:
        return None
    link = re.search(r'<a href="([^"]+)"', m.group(1))
    return link.group(1) if link else None


def domain_of(url):
    netloc = urlparse(url).netloc.lower()
    return netloc[4:] if netloc.startswith("www.") else netloc


# --- rendering ---------------------------------------------------------------

ARCHIVE_CSS = """        <style>
          .arc-bar{position:sticky;top:0;z-index:5;background:var(--sr-ink,#0A0F1E);padding:14px 0 10px;border-bottom:1px solid var(--sr-line,rgba(0,194,255,.22))}
          .arc-search{width:100%;padding:12px 14px;border-radius:var(--sr-radius,14px);border:1px solid var(--sr-line,rgba(0,194,255,.22));background:var(--sr-panel,#101830);color:var(--sr-air,#EDF1F8);font:inherit}
          .arc-chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
          .arc-chip{font-family:"IBM Plex Mono",monospace;font-size:12px;font-weight:600;letter-spacing:.05em;text-transform:uppercase;padding:7px 12px;border-radius:999px;border:1px solid var(--sr-line,rgba(0,194,255,.22));background:var(--sr-panel,#101830);color:var(--sr-air,#EDF1F8);cursor:pointer}
          .arc-chip[aria-pressed="true"]{background:var(--sr-signal,#00C2FF);color:var(--sr-on-signal,#0A0F1E);border-color:var(--sr-signal,#00C2FF)}
          .arc-count{font-family:"IBM Plex Mono",monospace;font-size:12px;color:var(--sr-air-dim,#A9B4CC);margin:10px 0 0}
          .arc-hub{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:22px 0}
          .arc-card{background:var(--sr-panel,#101830);border:1px solid var(--sr-line,rgba(0,194,255,.22));border-radius:var(--sr-radius,14px);padding:16px;text-align:left;color:var(--sr-air,#EDF1F8);cursor:pointer;font:inherit;width:100%}
          .arc-card:hover{border-color:var(--sr-signal,#00C2FF)}
          .arc-card h3{margin:0 0 6px;font-family:"Sora",sans-serif;font-size:18px}
          .arc-card .n{font-family:"IBM Plex Mono",monospace;color:var(--sr-signal,#00C2FF);font-size:12px;text-transform:uppercase;letter-spacing:.08em}
          .arc-card p{margin:8px 0 0;font-size:13px;color:var(--sr-air-dim,#A9B4CC);line-height:1.45}
          .arc-sec{font-family:"Sora",sans-serif;font-size:22px;margin:30px 0 4px}
          .month-head{font-family:"Sora",sans-serif;font-size:28px;font-weight:800;border-top:2px solid var(--sr-signal,#00C2FF);padding-top:20px;margin:40px 0 10px;scroll-margin-top:120px}
          .mh-count{font-family:"IBM Plex Mono",monospace;font-size:12px;color:var(--sr-signal,#00C2FF);text-transform:uppercase;letter-spacing:.1em}
          details.arc-day{border-bottom:1px solid var(--sr-line-soft,rgba(237,241,248,.09));padding:10px 0}
          details.arc-day summary{cursor:pointer;list-style:none;display:flex;gap:10px;align-items:baseline;flex-wrap:wrap}
          details.arc-day summary::-webkit-details-marker{display:none}
          .arc-date{font-family:"IBM Plex Mono",monospace;font-size:12px;font-weight:600;text-transform:uppercase;letter-spacing:.06em;color:var(--sr-signal,#00C2FF);white-space:nowrap}
          .arc-lead{font-weight:600;color:var(--sr-air,#EDF1F8)}
          .arc-daycount{font-family:"IBM Plex Mono",monospace;font-size:11px;color:var(--sr-air-faint,#6E7B99)}
          .arc-rows{margin:10px 0 4px;padding:0;list-style:none}
          .arc-row{display:flex;gap:10px;align-items:baseline;padding:7px 0;border-top:1px solid var(--sr-line-soft,rgba(237,241,248,.09))}
          .arc-tag{flex:none;font-family:"IBM Plex Mono",monospace;font-size:10px;font-weight:600;text-transform:uppercase;letter-spacing:.06em;color:var(--sr-on-volt,#0A0F1E);background:var(--sr-volt,#FFC800);border-radius:6px;padding:2px 7px}
          .arc-upd{background:var(--sr-coral,#FF5A3C);color:#fff}
          .arc-row a{color:var(--sr-air,#EDF1F8);text-decoration:none;font-weight:600;line-height:1.4}
          .arc-row a:hover{color:var(--sr-signal,#00C2FF)}
          .arc-src{flex:none;margin-left:auto;font-family:"IBM Plex Mono",monospace;font-size:11px;color:var(--sr-air-faint,#6E7B99);text-align:right}
          @media(max-width:560px){.arc-src{display:none}.arc-row{gap:8px}}
        </style>"""

ARCHIVE_JS = """        <script>
        (function(){
          var q=document.getElementById('arc-search'),count=document.getElementById('arc-count');
          var sec='All',mon='All',thr='';
          function press(sel,val){document.querySelectorAll(sel).forEach(function(b){b.setAttribute('aria-pressed',b.dataset.v===val?'true':'false')})}
          function apply(){
            var needle=(q.value||'').toLowerCase().trim(),shown=0;
            document.querySelectorAll('.arc-row').forEach(function(r){
              var ok=(!needle||r.dataset.search.indexOf(needle)>-1)
                &&(sec==='All'||r.dataset.section===sec)
                &&(mon==='All'||r.dataset.month===mon)
                &&(!thr||(' '+r.dataset.threads+' ').indexOf(' '+thr+' ')>-1);
              r.style.display=ok?'':'none'; if(ok)shown++;
            });
            document.querySelectorAll('details.arc-day').forEach(function(d){
              var any=[].some.call(d.querySelectorAll('.arc-row'),function(r){return r.style.display!=='none'});
              d.style.display=any?'':'none';
              if(any&&(needle||sec!=='All'||thr))d.open=true;
            });
            document.querySelectorAll('.arc-month').forEach(function(m){
              var any=[].some.call(m.querySelectorAll('.arc-row'),function(r){return r.style.display!=='none'});
              m.style.display=any?'':'none';
            });
            count.textContent=shown+' stories shown'+(thr?' in this thread':'');
          }
          q.addEventListener('input',apply);
          document.querySelectorAll('.arc-sec-chip').forEach(function(b){b.addEventListener('click',function(){sec=b.dataset.v;press('.arc-sec-chip',sec);apply()})});
          document.querySelectorAll('.arc-mon-chip').forEach(function(b){b.addEventListener('click',function(){mon=b.dataset.v;press('.arc-mon-chip',mon);apply()})});
          document.querySelectorAll('[data-thread-card]').forEach(function(b){b.addEventListener('click',function(){
            thr=(thr===b.dataset.threadCard)?'':b.dataset.threadCard;apply();
            document.getElementById('arc-feed').scrollIntoView({behavior:'smooth'});
          })});
          document.querySelectorAll('[data-month-card]').forEach(function(b){b.addEventListener('click',function(){
            mon=b.dataset.monthCard;press('.arc-mon-chip',mon);apply();
            var el=document.getElementById(mon); if(el)el.scrollIntoView({behavior:'smooth'});
          })});
          apply();
        })();
        </script>"""


def _chips(cls, values):
    out = []
    for v in values:
        pressed = "true" if v == "All" else "false"
        out.append(f'<button type="button" class="arc-chip {cls}" data-v="{v}" '
                   f'aria-pressed="{pressed}">{v}</button>')
    return "".join(out)


def render_months(ordered, days):
    months = []
    for d in ordered:
        key = (d.year, d.month)
        if not months or months[-1][0] != key:
            months.append((key, []))
        months[-1][1].append(d)
    total = sum(len(days[d]) for d in ordered)
    sections = ["All", "AI", "Chips", "Big Tech", "Business", "Security"]
    month_ids = ["All"] + [f"{y}-{m:02d}" for (y, m), _ in months]
    parts = [ARCHIVE_CSS,
             '        <div class="arc-bar">',
             '          <input id="arc-search" class="arc-search" type="search" '
             'placeholder="Filter the archive — try &ldquo;TSMC&rdquo; or &ldquo;Anthropic&rdquo;" '
             'autocomplete="off" aria-label="Filter the archive" />',
             f'          <div class="arc-chips">{_chips("arc-sec-chip", sections)}</div>',
             f'          <div class="arc-chips">{_chips("arc-mon-chip", month_ids)}</div>',
             f'          <p class="arc-count" id="arc-count">{total} stories shown</p>',
             "        </div>"]
    # Month hub
    parts.append('        <h2 class="arc-sec">Browse by month</h2>')
    parts.append('        <div class="arc-hub">')
    for (y, m), mdays in months:
        n = sum(len(days[d]) for d in mdays)
        lead = days[mdays[0]][0]["headline"] if days[mdays[0]] else ""
        parts.append(
            f'          <button type="button" class="arc-card" data-month-card="{y}-{m:02d}">'
            f'<span class="n">{n} stories</span><h3>{mdays[0].strftime("%B %Y")}</h3>'
            f'<p>{html.escape(lead)}</p></button>')
    parts.append("        </div>")
    # Story threads
    parts.append('        <h2 class="arc-sec">Story threads</h2>')
    parts.append('        <div class="arc-hub">')
    for tid, label, _pat in THREADS:
        n = sum(1 for d in ordered for st in days[d] if tid in st["threads"])
        parts.append(
            f'          <button type="button" class="arc-card" data-thread-card="{tid}">'
            f'<span class="n">{n} stories</span><h3>{label}</h3>'
            f'<p>Tap to follow this saga across the archive. Tap again to clear.</p></button>')
    parts.append("        </div>")
    parts.append('        <div id="arc-feed">')
    latest_week = set(ordered[:7])
    for (y, m), mdays in months:
        n = sum(len(days[d]) for d in mdays)
        parts.append('        <div class="arc-month">')
        parts.append(
            f'        <h2 class="month-head" id="{y}-{m:02d}">'
            f'{mdays[0].strftime("%B %Y")} '
            f'<span class="mh-count">{n} {"story" if n == 1 else "stories"}</span></h2>')
        parts.extend(render_section(d, days[d], d in latest_week) for d in mdays)
        parts.append("        </div>")
    parts.append("        </div>")
    parts.append(ARCHIVE_JS)
    return "\n\n".join(parts)


def render_section(day, stories, open_day=False):
    iso = day.isoformat()
    month = f"{day.year}-{day.month:02d}"
    long_date = day.strftime("%a, %b ") + str(day.day) + f", {day.year}"
    lead = html.escape(stories[0]["headline"], quote=False) if stories else ""
    lines = [f'        <details class="arc-day" id="d-{iso}"'
             f'{" open" if open_day else ""}>',
             f'          <summary><span class="arc-date">{long_date}</span>'
             f'<span class="arc-lead">{lead}</span>'
             f'<span class="arc-daycount">{len(stories)} stories</span></summary>',
             '          <ul class="arc-rows">']
    for st in stories:
        headline = html.escape(st["headline"], quote=False)
        url = html.escape(st["url"], quote=True)
        search = html.escape(
            (st["headline"] + " " + st.get("spoken", "") + " " + st["outlet"]).lower(),
            quote=True)
        upd = ' <span class="arc-tag arc-upd">Update</span>' if st.get("update") else ""
        lines.append(
            f'            <li class="arc-row" data-section="{st["section"]}" '
            f'data-month="{month}" data-threads="{" ".join(st["threads"])}" '
            f'data-search="{search}">'
            f'<span class="arc-tag">{st["section"]}</span>'
            f'<a href="{url}" target="_blank" rel="noopener">{headline}</a>{upd}'
            f'<span class="arc-src">{html.escape(st["outlet"])}</span></li>')
    lines.append("          </ul>")
    lines.append("        </details>")
    return "\n".join(lines)

def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--briefing-dir", default=DEFAULT_BRIEFING_DIR)
    args = ap.parse_args()

    overrides = json.load(open(OVERRIDES_PATH, encoding="utf-8"))
    outlets = overrides.get("outlets", {})
    url_repl = overrides.get("url_replacements", {})
    headline_over = overrides.get("headline_overrides", {})

    archive_path = os.path.join(args.root, "archive.html")
    current = open(archive_path, encoding="utf-8").read()

    days = {}  # date -> list of included stories
    omitted = []
    for path in sorted(glob.glob(os.path.join(args.briefing_dir,
                                              "????-??-??-briefing.md"))):
        iso = os.path.basename(path)[:10]
        try:
            day = date.fromisoformat(iso)
        except ValueError:
            continue
        posts = sorted(glob.glob(os.path.join(args.root, "posts", f"{iso}-*.html")))
        if not posts:
            continue  # no published post for this day: not in the archive
        stories = parse_briefing(path)
        old_format = not any(st["articles"] for st in stories)
        included = []
        for st in stories:
            if old_format:
                if st["num"] != 1:
                    continue  # no URLs recorded for stories 2+ before Nov 2
                url = source_card_link(posts[0])
                if not url:
                    omitted.append((iso, st["num"], "no source card in post"))
                    continue
            else:
                url = url_repl.get(iso, {}).get(str(st["num"]))
                if url is None:
                    if not st["articles"]:
                        omitted.append((iso, st["num"], "no Article URL"))
                        continue
                    url = st["articles"][0]
            dom = domain_of(url)
            outlet = outlets.get(dom)
            if not outlet:
                omitted.append((iso, st["num"], f"unknown domain {dom}"))
                continue
            spoken = style_headline(st["headline"])
            headline = display_headline(spoken)
            over = headline_over.get(iso, {}).get(str(st["num"]))
            if over:
                headline = over
            if _SPOKEN_LEFTOVER.search(headline):
                print(f"WARNING spoken pattern in display headline "
                      f"{iso} #{st['num']}: {headline}", file=sys.stderr)
            included.append({"headline": headline, "spoken": spoken,
                             "url": url, "outlet": outlet,
                             "section": classify_section(headline),
                             "threads": story_threads(headline)})
        if included:
            days[day] = included

    ordered = sorted(days, reverse=True)
    mark_updates(days, ordered)
    total = sum(len(days[d]) for d in ordered)
    sections = render_months(ordered, days)

    if ordered:
        first, last = ordered[-1], ordered[0]
        if first == last:
            date_range = f"{first.strftime('%B')} {first.day}, {first.year}"
        elif first.year == last.year and first.month == last.month:
            date_range = (f"{first.strftime('%B')} {first.day} &ndash; "
                          f"{last.day}, {last.year}")
        else:
            date_range = (f"{first.strftime('%B')} {first.day} &ndash; "
                          f"{last.strftime('%B')} {last.day}, {last.year}")
        footer_date = f"{first.strftime('%B')} {first.day}, {first.year}"
    else:
        date_range = ""
        footer_date = ""

    new = current
    new = re.sub(r"(/assets/v3\.(?:css|js)\?v=)[0-9-]+", r"\g<1>20261231-10", new)
    m = re.search(
        r'(<div class="byline">.*?<span class="dot"[^>]*></span>\s*<span>)'
        r'[^<]+(</span>.*?<span class="dot"[^>]*></span>\s*<span>)'
        r'\d+ stories?(</span>)', new, re.S)
    if not m:
        print("ERROR: byline block not found in archive.html", file=sys.stderr)
        return 1
    new = new[:m.start()] + m.group(1) + date_range + m.group(2) + \
        f"{total} {'story' if total == 1 else 'stories'}" + m.group(3) + new[m.end():]

    m = re.search(r'(<div id="browse-list">\n).*?(\n        <!-- /browse-list -->)',
                  new, re.S)
    if not m:  # pre-v2 page: old sections end at the article close
        m = re.search(r'(<div id="browse-list">\n).*?(\n        </div>\n      </article>)',
                      new, re.S)
        if m:
            new = (new[:m.start()] + m.group(1) + sections +
                   "\n        <!-- /browse-list -->\n        </div>\n      </article>" +
                   new[m.end():])
            m = None
    if m:
        new = new[:m.start()] + m.group(1) + sections + m.group(2) + new[m.end():]
    elif "<!-- /browse-list -->" not in new:
        print("ERROR: browse-list block not found in archive.html", file=sys.stderr)
        return 1

    m = re.search(r'(<span><a href="index\.html">← All posts</a> · )[^<]+(</span>)', new)
    if not m:
        # The shared site footer (Nov 14) carries no footer date; nothing to update.
        print("NOTE: footer date element absent (shared footer) — skipping date update", file=sys.stderr)
    else:
        new = new[:m.start()] + m.group(1) + footer_date + m.group(2) + new[m.end():]

    if new == current:
        print(f"No changes: archive already current "
              f"({total} stories across {len(ordered)} days).")
    else:
        with open(archive_path, "w", encoding="utf-8") as f:
            f.write(new)
        print(f"Wrote {archive_path}: {total} stories across {len(ordered)} days "
              f"({ordered[-1].isoformat()} to {ordered[0].isoformat()}).")
    for iso, num, why in omitted:
        print(f"OMITTED {iso} #{num}: {why}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
