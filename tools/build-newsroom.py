#!/usr/bin/env python3
"""Pre-render the Newsroom episode table (Dec 22, 2026 Claude audit).

The table was filled only by client-side JS fetching newsroom.json, so
crawlers and text fetchers saw an empty table. This stamps the same rows
into newsroom/index.html between markers; the page JS still refreshes
them live from newsroom.json. Run after newsroom.json changes (the daily
run and cockpit sync). Idempotent.
"""
import html
import json
import os
import re
import sys
from datetime import date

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
    if new != page:
        open(path, "w", encoding="utf-8").write(new)
        print("newsroom table pre-rendered:", len(data.get("runs", [])), "rows")
    else:
        print("newsroom table already current:", len(data.get("runs", [])), "rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
