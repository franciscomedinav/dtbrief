#!/usr/bin/env python3
"""Pre-render the Newsroom latest-run blocks + episode table.

Dec 22, 2026 Claude audit: the table was filled only by client-side JS
fetching newsroom.json, so crawlers and text fetchers saw an empty
table. Dec 28, 2026 audit #12: the same applied to the latest-run
status line ("Loading the latest from the newsroom..."), today's
production board, the team floor, the log stream and the breaking
desk. This stamps all of them into newsroom/index.html at build time,
mirroring the page JS; the JS still refreshes them live from
newsroom.json. Run after newsroom.json changes (the daily run and
cockpit sync). Idempotent.
"""
import html
import json
import os
import re
import sys
from datetime import date, datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START = "<!-- nr-runs-prerender -->"
END = "<!-- /nr-runs-prerender -->"


def fmt_date(iso):
    y, m, d = (int(x) for x in iso.split("-"))
    return date(y, m, d).strftime("%b ") + str(d) + date(y, m, d).strftime(", %Y")


def rows(data):
    out = []
    for r in data.get("runs", []):
        qc = r.get("qc_dev")
        if qc is None:
            qc_html = "&mdash;"
        elif abs(qc) <= 15:
            qc_html = '<span class="nr-pass">%s%s%%</span>' % ("+" if qc > 0 else "", qc)
        else:
            qc_html = '<span class="nr-fail">%s%%</span>' % qc
        links = []
        if r.get("spotify"):
            links.append('<a href="%s" target="_blank" rel="noopener">Spotify</a>'
                         % html.escape(r["spotify"], quote=True))
        if r.get("post"):
            links.append('<a href="%s">Post</a>' % html.escape(r["post"], quote=True))
        if r.get("lesson"):
            links.append('<a href="%s">Lesson</a>'
                         % html.escape(r["lesson"]["url"], quote=True))
        ep = "&mdash;" if r.get("ep") is None else str(r["ep"])
        if r.get("kind") == "special":
            ep += " &#9733;"
        out.append(
            "<tr><td>%s</td><td>%s</td><td class=\"nr-t\">%s</td><td>%s</td>"
            "<td>%s</td><td>%s</td></tr>" % (
                fmt_date(r["date"]), ep, html.escape(r.get("title", "")),
                html.escape(r.get("duration") or "—"), qc_html,
                " &middot; ".join(links) if links else "&mdash;"))
    return "\n              ".join(out)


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
    "QC": "Duration guard (script words \u00f7 175 wpm) + faster-whisper transcription aligned word by word",
    "Mixer": "FFmpeg \u00b7 sidechain ducking + loudnorm to \u221216 LUFS",
    "Publisher": "Spotify for Creators \u00b7 GitHub Pages \u00b7 Google Drive archive",
    "Teacher": "2\u20133 authoritative sources per lesson \u00b7 built and illustrated in the site\u2019s palette",
}


def esc(v):
    return html.escape(str(v if v is not None else ""), quote=True)


def status_text(data):
    today = data.get("today")
    if not today:
        return "Loading the latest from the newsroom&hellip;"
    return ("Last run: %s &middot; Ep. %s published &middot; "
            "Next production run: weekdays 5:00 AM ET"
            % (fmt_date(today["date"]), today["ep"]))


def board_html(data):
    today = data.get("today")
    if not today:
        return ""
    links = ""
    if today.get("spotify"):
        links += ('<a href="%s" target="_blank" rel="noopener">'
                  'Listen on Spotify</a>' % esc(today["spotify"]))
    if today.get("post"):
        links += '<a href="%s">Read the post</a>' % esc(today["post"])
    if today.get("lesson"):
        links += ('<a href="%s">Today\u2019s lesson</a>'
                  % esc(today["lesson"]["url"]))
    qc = today.get("qc_dev")
    if qc is None:
        qc_html = "&mdash;"
    elif abs(qc) <= 15:
        qc_html = ('<span class="nr-pass">%s%s%% &middot; PASS</span>'
                   % ("+" if qc > 0 else "", qc))
    else:
        qc_html = '<span class="nr-fail">%s%%</span>' % qc
    out = ('<div class="nr-ep">Ep. %s &mdash; %s</div>'
           '<div class="nr-meta">%s &middot; Length %s &middot; QC %s</div>'
           % (today["ep"], esc(today["title"]), fmt_date(today["date"]),
              esc(today.get("duration") or "\u2014"), qc_html))
    if today.get("lesson"):
        out += ('<div class="nr-meta">Lesson: %s</div>'
                % esc(today["lesson"]["title"]))
    return out + '<div class="nr-links">' + links + "</div>"


def floor_html(data):
    tiles = []
    for f in data.get("floor", []):
        agent = f.get("agent", "")
        tech = ('<div class="nr-tech"><b>Behind it:</b> %s</div>'
                % esc(TECH[agent])) if agent in TECH else ""
        tiles.append(
            '<div class="nr-tile"><div class="nr-agent">'
            '<span class="nr-dot %s"></span>%s</div>'
            '<div class="nr-role">%s</div>'
            '<div class="nr-last">%s</div>%s</div>'
            % (esc(f.get("state", "")), esc(agent),
               esc(ROLES.get(agent, "")),
               esc(f.get("last") or "Waiting for the next run."), tech))
    return "".join(tiles)


def stream_html(data):
    out = []
    for e in (data.get("stream") or [])[:12]:
        try:
            when = datetime.fromisoformat(e["ts"].replace("Z", "+00:00"))
            label = when.strftime("%b ") + str(when.day) + when.strftime(
                " \u00b7 %-I:%M %p UTC")
        except Exception:
            label = e.get("ts", "")
        out.append('<div class="nr-ev"><span class="nr-when">%s</span>'
                   ' &middot; <span class="nr-who">%s</span> &mdash; %s</div>'
                   % (esc(label), esc(e.get("agent", "")),
                      esc(e.get("summary", ""))))
    return "".join(out)


def breaking_html(data):
    out = []
    for b in data.get("breaking") or []:
        out.append('<div class="nr-ev"><span class="nr-when">%s</span>'
                   ' &middot; <span class="nr-who">%s</span> &mdash; %s</div>'
                   % (esc(b.get("date_label") or b.get("date", "")),
                      "LIVE NOW" if b.get("live") else "Past story",
                      esc(b.get("headline", ""))))
    return "".join(out) or '<div class="nr-ev">No breaking stories on file.</div>'


def stamp(page, element_id, inner):
    """Replace the inner HTML of the element with this id (build-time
    pre-render; the page JS overwrites it on load). Marker-wrapped so
    re-runs replace exactly the previous pre-render, nested divs and
    all."""
    start = "<!-- nr-prerender:%s -->" % element_id
    end = "<!-- /nr-prerender:%s -->" % element_id
    block = start + inner + end
    if start in page:
        new, n = re.subn(re.escape(start) + r".*?" + re.escape(end),
                         lambda _: block, page, count=1, flags=re.S)
    else:
        # First run: element is empty or holds plain placeholder text.
        pat = re.compile(r'(<[^>]*\bid="%s"[^>]*>)[^<]*(</(?:p|div)>)'
                         % re.escape(element_id))
        new, n = pat.subn(lambda m: m.group(1) + block + m.group(2),
                          page, count=1)
    assert n == 1, "element #%s not found exactly once" % element_id
    return new


def main():
    with open(os.path.join(ROOT, "newsroom.json"), encoding="utf-8") as f:
        data = json.load(f)
    path = os.path.join(ROOT, "newsroom", "index.html")
    page = open(path, encoding="utf-8").read()
    body = START + "\n              " + rows(data) + "\n              " + END
    if START in page:
        new, n = re.subn(re.escape(START) + r".*?" + re.escape(END),
                         lambda _: body, page, count=1, flags=re.S)
    else:
        new, n = re.subn(r'(<tbody id="nr-runs">).*?(</tbody>)',
                         lambda m: m.group(1) + body + m.group(2),
                         page, count=1, flags=re.S)
    assert n == 1, "nr-runs tbody not found exactly once"
    new = stamp(new, "nr-status", status_text(data))
    new = stamp(new, "nr-board", board_html(data))
    new = stamp(new, "nr-floor", floor_html(data))
    new = stamp(new, "nr-stream", stream_html(data))
    new = stamp(new, "nr-breaking", breaking_html(data))
    if new != page:
        open(path, "w", encoding="utf-8").write(new)
        print("newsroom pre-rendered:", len(data.get("runs", [])), "rows + latest-run blocks")
    else:
        print("newsroom already current:", len(data.get("runs", [])), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
