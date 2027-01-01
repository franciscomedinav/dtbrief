#!/usr/bin/env python3
"""Generate one DTBrief post per Breaking News registry item (Pepe, Dec 20,
2026): the homepage strip headline links to the item's own post at
breaking/YYYY-MM-DD-slug.html; the post carries a plain-English summary
(body paragraphs), a Sources section linking the original reporting, and
a link to the latest briefing. Registry: tools/breaking-news.json; each
item needs "post" (site-relative path) and "body" (list of paragraphs);
falls back to "summary" when body is absent. Shell inherited from
archive.html, same pattern as build-breaking-archive.py."""
import glob
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ROOT, "tools", "breaking-news.json")


def _load_topnav():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "set_topnav", os.path.join(ROOT, "tools", "set-topnav.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TOPNAV = _load_topnav()
ASSET_TOKEN = "20261231-10"
SHELL_SRC = os.path.join(ROOT, "archive.html")

EXTRA_CSS = """
      .bn-src { border: 1px solid var(--rule); border-left: 4px solid #FF5A3C;
        background: var(--card); border-radius: 14px; padding: 16px 20px; margin: 24px 0; }
      .bn-src h2 { font-family: "IBM Plex Mono", monospace; font-size: 12px;
        letter-spacing: .14em; text-transform: uppercase; margin: 0 0 10px; }
      .bn-src ul { margin: 0; padding-left: 18px; line-height: 1.9; }
      .bn-src a { color: var(--accent); font-weight: 600; text-decoration: none; }
      .bn-related { display: flex; flex-wrap: wrap; gap: 6px 18px; font-size: 15px; margin: 18px 0; }
      .bn-related a { color: var(--accent); font-weight: 600; text-decoration: none; }
      .bn-outcome { border: 1px solid var(--rule); border-left: 4px solid var(--accent);
        background: var(--card); border-radius: 14px; padding: 16px 20px; margin: 24px 0; }
      .bn-outcome h2 { font-family: "IBM Plex Mono", monospace; font-size: 12px;
        letter-spacing: .14em; text-transform: uppercase; margin: 0 0 10px; color: var(--accent); }
      .bn-outcome p { margin: 0 0 10px; }
      .bn-caveat { border: 1px dashed #FFC800; border-radius: 10px; padding: 11px 13px; }
"""

BAND = """
        <div class="nl-band">
          <div class="nl-h nl-h-sm">The Daily Tech Briefing, in your inbox by 7 AM</div>
          <p class="nl-p">Weekday mornings: the 8&ndash;10 tech stories that matter, explained in plain English in about 4 minutes. Friday at noon: Melody and Ted discuss the week. Free, no spam, unsubscribe anytime.</p>
          <form class="nl-form" data-nl-form><input type="email" name="email" required placeholder="you@example.com" aria-label="Email address"><button type="submit" class="nl-btn">Subscribe</button><p class="nl-msg" role="status" aria-live="polite"></p></form>
          <div class="nl-more"><a href="/subscribe/">See what you get &rarr;</a></div>
        </div>
"""


def latest_briefing():
    posts = sorted(p for p in glob.glob(os.path.join(ROOT, "posts", "*.html")) if "weekly-discussion" not in p)
    return "../posts/" + os.path.basename(posts[-1]) if posts else "../archive.html"


def build_post(shell, it, by_id):
    headline = it["headline"]
    desc = html.escape(it["summary"][:200], quote=True)
    url = "https://dtbrief.com/" + it["post"]
    marker = '    <div class="wrap">'
    assert marker in shell
    top = shell.split(marker, 1)[0] + marker + "\n"
    swaps = [
        ("Archive — Daily Tech Briefing",
         html.escape(headline) + " — Breaking News — Daily Tech Briefing"),
        ('content="Every story from every Daily Tech Briefing, newest first — each linked to the original reporting."',
         'content="%s"' % desc),
        ('content="https://dtbrief.com/archive.html"', 'content="%s"' % url),
        ('<link rel="canonical" href="https://dtbrief.com/archive.html" />',
         '<link rel="canonical" href="%s" />' % url),
        ("<strong>Archive</strong>", "<strong>Breaking News</strong>"),
        ("Every story, newest first", "Breaking news, explained plainly"),
        ('href="favicon.svg"', 'href="../favicon.svg"'),
    ]
    for old, new in swaps:
        assert old in top, "shell anchor missing: %r" % old
        top = top.replace(old, new)
    top = TOPNAV.apply_to_html(top, "../", "breaking")
    top = re.sub(r"/assets/v3\.(css|js)\?v=[^\"']+", r"/assets/v3.\1?v=" + ASSET_TOKEN, top)
    schema = {"@context": "https://schema.org", "@type": "NewsArticle",
              "headline": headline, "description": it["summary"],
              "datePublished": it["date"], "dateModified": it.get("outcome_checked", it["date"]),
              "author": {"@type": "Person", "name": "Francisco Medina"},
              "publisher": {"@type": "Organization",
                            "name": "Daily Tech Briefing",
                            "url": "https://dtbrief.com/"},
              "mainEntityOfPage": url, "url": url}
    top = top.replace("</head>",
                      '    <script type="application/ld+json">'
                      + json.dumps(schema, ensure_ascii=False)
                      + "</script>\n  </head>", 1)
    assert "</style>" in top
    top = top.replace("</style>", EXTRA_CSS + "    </style>", 1)

    when = it["date_label"] + ((" · " + it["time_label"]) if it.get("time_label") else "")
    body = it.get("body") or [it["summary"]]
    paras = "\n".join("        <p>%s</p>" % html.escape(p) for p in body)
    sources = [ln for ln in it.get("links", []) if not ln.get("site")]
    src_items = "\n".join(
        '          <li><a href="%s" target="_blank" rel="noopener">%s</a></li>'
        % (html.escape(ln["href"], quote=True), html.escape(ln["label"]))
        for ln in sources)
    outcome = ""
    if it.get("outcome"):
        osrc = "".join(
            '<li><a href="%s" target="_blank" rel="noopener">%s</a></li>'
            % (html.escape(ln["href"], quote=True), html.escape(ln["label"]))
            for ln in it.get("outcome_links", []))
        outcome = (
            '        <section class="bn-outcome">\n'
            '          <h2>Outcome · %s · %s</h2>\n'
            '          <p>%s</p>\n'
            '          <p class="bn-caveat">%s</p>\n'
            '          <ul>%s</ul>\n'
            '        </section>\n'
            % (html.escape(it.get("status", "")), html.escape(it.get("category", "")),
               html.escape(it["outcome"]), html.escape(it.get("caveat", "")), osrc))
    related_links = "".join(
        '<a href="%s">Related: %s &rarr;</a>'
        % (by_id[rid]["post"].split("/")[-1], html.escape(by_id[rid]["headline"]))
        for rid in it.get("related", []) if rid in by_id)
    article = f"""      <article>
        <div class="dateline-row">
          <span class="kicker" style="color:#FF5A3C;">Breaking News</span>
        </div>
        <h1>{html.escape(headline)}</h1>
        <div class="byline">
          <span class="who">Daily Tech Briefing</span>
          <span class="dot" aria-hidden="true"></span>
          <span>{html.escape(when)}</span>
        </div>
{paras}
{outcome}        <section class="bn-src">
          <h2>Sources — read the original reporting</h2>
          <ul>
{src_items}
          </ul>
        </section>
        <div class="bn-related">
          <a href="{latest_briefing()}">Today's full briefing &rarr;</a>
          {related_links}
        </div>
{BAND}      </article>
    </div>

"""
    fmark = "    <!-- site-footer -->"
    assert fmark in shell
    tail = fmark + shell.split(fmark, 1)[1]
    tail = re.sub(r'href="(?!https?:|//|#|mailto:)([^"]+)"', r'href="../\1"', tail)
    tail = tail.replace('  <script src="search.js" defer></script>\n', "")
    tail = re.sub(r"/assets/v3\.(css|js)\?v=[^\"']+", r"/assets/v3.\1?v=" + ASSET_TOKEN, tail)
    page = top + article + tail
    assert "cloudflareinsights" in page
    return page


def main():
    data = json.load(open(REGISTRY, encoding="utf-8"))
    shell = open(SHELL_SRC, encoding="utf-8").read()
    n = 0
    for it in data["items"]:
        if not it.get("post"):
            print("SKIP no post path:", it["headline"][:60], file=sys.stderr)
            continue
        out = os.path.join(ROOT, it["post"])
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, "w", encoding="utf-8").write(build_post(shell, it, {x.get("id"): x for x in data["items"]}))
        n += 1
    print("breaking posts written: %d" % n)


if __name__ == "__main__":
    sys.exit(main())
