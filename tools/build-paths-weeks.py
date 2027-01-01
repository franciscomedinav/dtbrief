#!/usr/bin/env python3
"""Build dtbrief.com/paths/week-N/ study-guide pages (Pepe, Dec 14, 2026).

All 16 weeks of the agentic-AI path as HTML, format approved from the
Week 1 preview. Content extracted from the plan PDF (v2 published) +
study guide PDF into tools/paths-weeks.json — edit there, re-run here.
Signal Room shell via set-topnav (Learning Center active; menu stays
8), token from the post template, both themes via site CSS vars.
Standalone: python3 tools/build-paths-weeks.py
"""
import glob
import html as html_mod
import importlib.util
import json
import os
import re

BASE = os.path.expanduser("~/workspace/dtbrief-blog")
DATA = os.path.join(BASE, "tools", "paths-weeks.json")
GENERIC_OG = "https://dtbrief.com/assets/og-card-1200x630.png"

WEEK_CSS = """
      /* Learning Paths week pages (Dec 14, 2026) */
      .path-goal { border: 1px solid var(--rule); border-left: 3px solid var(--accent); border-radius: 12px; padding: 14px 16px; margin: 0 0 14px; background: var(--card); font-size: 15.5px; line-height: 1.55; color: var(--ink-soft); }
      .path-goal b { color: var(--ink); }
      .path-card { border: 1px solid var(--rule); border-radius: 12px; padding: 16px 18px; margin: 0 0 12px; background: var(--card); }
      .path-card .w-label { display: block; margin-bottom: 5px; font-family: "IBM Plex Mono", monospace; font-size: 11.5px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: var(--accent); }
      .path-card h3 { font-family: "Sora", sans-serif; font-size: 17px; line-height: 1.3; margin: 0 0 6px; }
      .path-card p { font-size: 15px; line-height: 1.55; color: var(--ink-soft); margin: 0 0 12px; }
      .path-card p:last-child { margin-bottom: 0; }
      .path-free { font-family: "IBM Plex Mono", monospace; font-size: 10.5px; letter-spacing: .08em; text-transform: uppercase; color: var(--ink-faint); align-self: center; }
      ul.path-check { list-style: none; padding: 0; margin: 0; }
      ul.path-check li { border: 1px solid var(--rule); border-radius: 12px; padding: 12px 14px; margin-bottom: 8px; background: var(--card); color: var(--ink-soft); font-size: 15px; line-height: 1.5; display: flex; gap: 10px; align-items: flex-start; }
      ul.path-check input { margin-top: 4px; width: 16px; height: 16px; accent-color: var(--accent); flex: none; }
      ol.path-self { color: var(--ink-soft); font-size: 15px; line-height: 1.55; padding-left: 22px; }
      ol.path-self li { margin-bottom: 8px; }
      .path-note { color: var(--ink-faint); font-size: 13.5px; line-height: 1.55; }
      .path-prevnext { display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-top: 36px; border-top: 1px solid var(--rule); padding-top: 18px; }
      .path-prevnext a { color: var(--accent); text-decoration: none; font-family: "IBM Plex Mono", monospace; font-size: 13px; font-weight: 600; }
      .path-prevnext .off { color: var(--ink-faint); font-family: "IBM Plex Mono", monospace; font-size: 13px; }
"""


def load(name, fname):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(BASE, "tools", fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def esc(s):
    return html_mod.escape(str(s), quote=False)


# Subscribe band (Pepe, Dec 14, 2026): exact existing nl-band markup
# (build-lesson.py newsletter_block), form handled by v3.js -> owned
# Worker /subscribe. Added so these pages carry the signup form.
SUBSCRIBE_BAND = (
    '<div class="newsletter-band nl-band">'
    '<div class="nl-h">The Daily Tech Briefing, in your inbox by 7 AM</div>'
    '<p class="nl-p">Weekday mornings: the 8&ndash;10 tech stories that '
    'matter, explained in plain English in about 4 minutes. Friday at '
    'noon: Melody and Ted discuss the week. Free, no spam, unsubscribe '
    'anytime.</p>'
    '<form class="nl-form" data-nl-form><input type="email" name="email" '
    'required placeholder="you@example.com" aria-label="Email address">'
    '<button type="submit" class="nl-btn">Subscribe</button>'
    '<p class="nl-msg" role="status" aria-live="polite"></p></form>'
    '<div class="nl-more"><a href="/subscribe/">See what you get '
    '&rarr;</a></div></div>')

def build_week(w, weeks, template, topnav, paths_mod):
    n = w["week"]
    url = "https://dtbrief.com/paths/week-%d/" % n
    title = "Week %d: %s" % (n, w["title"])
    h = topnav.apply_to_html(template, "../../", "learn")
    h = re.sub(r"[ ]*<!-- podcast-schema -->.*?<!-- /podcast-schema -->\n?",
               "", h, flags=re.S)
    h = re.sub(r"[ ]*<!-- breadcrumbs -->.*?<!-- /breadcrumbs -->\n?",
               "", h, flags=re.S)
    h = paths_mod.sub_once(
        h, r"    </style>",
        paths_mod.PATHS_CSS + WEEK_CSS + "    </style>", "week css")
    desc = esc(w["deck"])
    h = paths_mod.sub_once(
        h, r'<meta name="description" content="[^"]*" />',
        '<meta name="description" content="%s" />' % desc.replace('"', "&quot;"),
        "meta description")
    h = paths_mod.sub_once(
        h, r'<meta property="og:title" content="[^"]*" />',
        '<meta property="og:title" content="%s &mdash; Learning Paths '
        '&mdash; Daily Tech Briefing" />' % esc(title), "og title")
    h = paths_mod.sub_once(
        h, r'<meta property="og:description" content="[^"]*" />',
        '<meta property="og:description" content="%s" />'
        % desc.replace('"', "&quot;"), "og description")
    h = paths_mod.sub_once(
        h, r'<meta property="og:url" content="[^"]*" />',
        '<meta property="og:url" content="%s" />' % url, "og url")
    if re.search(r'[ ]*<link rel="canonical" href="[^"]*" />', h):
        h = re.sub(r'[ ]*<link rel="canonical" href="[^"]*" />',
                   '    <link rel="canonical" href="%s" />' % url,
                   h, count=1)
    else:
        h = paths_mod.sub_once(
            h, r'<meta property="og:url" content="[^"]*" />',
            '<meta property="og:url" content="%s" />\n'
            '    <link rel="canonical" href="%s" />' % (url, url),
            "canonical insert")
    h = paths_mod.sub_once(
        h, r'<meta property="og:image" content="[^"]*" />',
        '<meta property="og:image" content="%s" />' % GENERIC_OG,
        "og image")
    h = paths_mod.sub_once(
        h, r'<meta name="twitter:image" content="[^"]*" />',
        '<meta name="twitter:image" content="%s" />' % GENERIC_OG,
        "twitter image")
    h = paths_mod.sub_once(
        h, r"<title>[^<]*</title>",
        "<title>%s &middot; Learning Paths &middot; Daily Tech "
        "Briefing</title>" % esc(title), "title")
    h = paths_mod.sub_once(
        h, r'<div class="sr-mast-date">.*?</div>',
        '<div class="sr-mast-date"><strong>Learning Paths</strong>'
        '<span>Week %d of 16 &middot; %s</span></div>'
        % (n, esc(w["phase"].split(" — ")[0])), "masthead meta")

    schema = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": title + " — Learning Paths",
        "url": url,
        "description": w["deck"],
        "author": {"@type": "Person", "name": "Francisco Medina",
                   "jobTitle": "Editor, Daily Tech Briefing",
                   "url": "https://dtbrief.com/newsroom/"},
        "isPartOf": {"@type": "CollectionPage",
                     "name": "Learning Paths — Learning Agentic AI, "
                             "in Public",
                     "url": "https://dtbrief.com/paths/agentic-ai/"},
    }
    h = paths_mod.sub_once(
        h, r'\{"@context":"https://schema\.org".*?\}\n    </script>',
        json.dumps(schema, ensure_ascii=False) + "\n    </script>",
        "json-ld")

    pct = round(100.0 * n / 16)
    a = ['      <article>',
         '        <div class="dateline-row">',
         '          <span class="kicker">Learning Paths &middot; %s '
         '&middot; Week %d</span>' % (esc(w["phase"]), n),
         '        </div>',
         '',
         '        <h1>%s</h1>' % esc(title),
         '',
         '        <p class="deck">%s</p>' % esc(w["deck"]),
         '',
         '        <div class="path-progress">',
         '          <div class="row"><span>16-week path</span>'
         '<span>Week %d of 16</span></div>' % n,
         '          <div class="path-bar" role="progressbar" '
         'aria-valuenow="%d" aria-valuemin="0" aria-valuemax="16" '
         'aria-label="Week %d of 16"><i style="width:%d%%"></i></div>'
         % (n, n, pct),
         '        </div>',
         '',
         '        <h2>The goal</h2>',
         '        <div class="path-goal"><b>%s goal:</b> %s '
         '<b>Week %d:</b> %s</div>'
         % (esc(w["phase"].split(" — ")[0]), esc(w["phase_goal"]),
            n, esc(w["goal"])),
         '',
         '        <h2>Your sessions</h2>',
         '        <p class="path-note">The plan&rsquo;s rhythm: learn '
         'Mon / Wed / Fri, build Tue / Thu, ship something every '
         'Saturday. Watching is not learning &mdash; every week ends '
         'with something you made.</p>',
         '']
    for s in w["sessions"]:
        a += ['        <div class="path-card">',
              '          <span class="w-label">%s</span>' % esc(s["meta"]),
              '          <h3>%s</h3>' % esc(s["title"]),
              '          <p>%s</p>' % esc(s["body"])]
        if s["links"]:
            a.append('          <div class="path-btns">')
            for lk in s["links"]:
                a.append(
                    '            <a class="path-btn%s" href="%s" '
                    'target="_blank" rel="noopener">%s</a>'
                    ' <span class="path-free">%s</span>'
                    % (" solid" if lk.get("solid") else "",
                       html_mod.escape(lk["url"], quote=True),
                       esc(lk["label"]), esc(lk.get("free", "Free"))))
            a.append('          </div>')
        a += ['        </div>', '']
    a += ['        <h2>Key concepts, in plain English</h2>', '']
    for c in w["concepts"]:
        a += ['        <div class="path-card">',
              '          <h3>%s</h3>' % esc(c["title"]),
              '          <p>%s</p>' % esc(c["body"]),
              '        </div>', '']
    a += ['        <h2>Week %d is done when&hellip;</h2>' % n,
          '        <ul class="path-check">']
    for i, item in enumerate(w["checklist"], 1):
        a.append('          <li><input type="checkbox" id="c%d">'
                 '<label for="c%d">%s</label></li>'
                 % (i, i, esc(item)))
    a += ['        </ul>', '',
          '        <h2>Self-check</h2>',
          '        <p class="path-note">Answer out loud, in your own '
          'words. If one sticks, re-read that concept card above.</p>',
          '        <ol class="path-self">']
    for q in w["selfcheck"]:
        a.append('          <li>%s</li>' % esc(q))
    a += ['        </ol>', '',
          '        <h2>Why it matters</h2>',
          '        <div class="path-goal">%s</div>' % esc(w["why"]),
          '',
          '        <p class="path-note" style="margin-top:18px">Free '
          'means free to learn when checked (November 2026; links '
          're-verified December 14, 2026). Providers change free '
          'tiers &mdash; if a link now asks for payment, skip to the '
          'next free resource rather than paying. Full plan PDF and '
          'study guide are on the <a href="../agentic-ai/">Learning Paths '
          'page</a>.</p>',
          '']
    prev_w = weeks[n - 2] if n > 1 else None
    next_w = weeks[n] if n < 16 else None
    a.append('        <div class="path-prevnext">')
    if prev_w:
        a.append('          <a href="../week-%d/">&larr; Week %d: '
                 '%s</a>' % (prev_w["week"], prev_w["week"],
                             esc(prev_w["title"])))
    else:
        a.append('          <span class="off">&larr; Start of '
                 'path</span>')
    if next_w:
        a.append('          <a href="../week-%d/">Week %d: %s '
                 '&rarr;</a>' % (next_w["week"], next_w["week"],
                                 esc(next_w["title"])))
    else:
        a.append('          <a href="../agentic-ai/">Back to Learning Paths '
                 '&rarr;</a>')
    a += ['        </div>', '', '        ' + SUBSCRIBE_BAND,
          '      </article>']
    h = paths_mod.sub_once(h, r"      <article>.*?</article>",
                           "\n".join(a), "week article")
    # Week pages sit two levels deep; the post template (and its
    # footer) sits one level deep. Fix depth-relative links outside
    # the article (article links are already correct: ../week-N/).
    head, sep, tail = h.partition("<!-- site-footer -->")
    assert sep, "site-footer marker not found"
    tail = tail.replace('href="../', 'href="../../')
    tail = tail.replace('src="../', 'src="../../')
    h = head + sep + tail
    h = h.replace('href="../favicon.svg"', 'href="../../favicon.svg"')
    # Footer Learn column: Python for AI + 60-Second AI Atlas
    # (Dec 29, 2026; source template tools/add-footer.py).
    foot_old = ('<a href="../../paths/">Learning Paths</a>'
                '<a href="../../events/">')
    assert foot_old in h, "week footer anchor not found"
    h = h.replace(foot_old,
                  '<a href="../../paths/">Learning Paths</a>'
                  '<a href="../../learn/python-ai/">Python for AI</a>'
                  '<a href="../../atlas/">60-Second AI Atlas</a>'
                  '<a href="../../events/">', 1)
    h = re.sub(r"(/assets/v3\.(?:css|js)\?v=)[0-9-]+",
               r"\g<1>20261231-11", h)
    return h


def main():
    weeks = json.load(open(DATA, encoding="utf-8"))["weeks"]
    assert len(weeks) == 16, "expected 16 weeks"
    posts = sorted(glob.glob(os.path.join(BASE, "posts",
                                          "????-??-??-*.html")))
    assert posts, "no post template found"
    with open(posts[-1], encoding="utf-8") as f:
        template = f.read()
    topnav = load("set_topnav", "set-topnav.py")
    paths_mod = load("build_paths", "build-paths.py")
    for w in weeks:
        page = build_week(w, weeks, template, topnav, paths_mod)
        out_dir = os.path.join(BASE, "paths", "week-%d" % w["week"])
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "index.html"), "w",
                  encoding="utf-8") as f:
            f.write(page)
        print("paths/week-%d/index.html written: %d bytes"
              % (w["week"], len(page)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
