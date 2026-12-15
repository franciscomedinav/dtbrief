#!/usr/bin/env python3
"""Build dtbrief.com/paths/ — Learning Paths (Pepe, Dec 14, 2026).

"Learning Agentic AI, in Public": Pepe's public journey to cloud
consultant in agentic AI. Episode cards from EPISODES below (append
future episodes there), five phases of the 16-week plan (wording from
plans/agentic-ai-cloud-consultant.html), truthful progress bar.

Main menu stays 8 items — no nav entry; linked from Learning Center
(build-lesson.py index) and footer. Standalone:
python3 tools/build-paths.py
"""
import glob
import html as html_mod
import json
import os
import re

BASE = os.path.expanduser("~/workspace/dtbrief-blog")
OUT_DIR = os.path.join(BASE, "paths")
GENERIC_OG = "https://dtbrief.com/assets/og-card-1200x630.png"

# Progress: update week as Pepe reports study progress. Week 1 of 16
# is truthful at launch (plan published Nov 19, 2026; no tracked
# study weeks yet).
PROGRESS = {"week": 1, "of": 16}

EPISODES = [
    {
        "no": 1,
        "date_long": "November 19, 2026",
        "meta": "Video 7:56",
        "title": "How to Become a Cloud Consultant in Agentic AI "
                 "&mdash; The Free 16-Week Path",
        "deck": "The complete map: AWS foundations, GenAI "
                "fundamentals, the agentic core, production skills, "
                "then the consulting layer. Sixteen weeks, five "
                "phases, a real project built every week, and $0 "
                "spent on courses.",
        "links": [
            ("Watch episode", "https://youtu.be/m-LMvVGS-IA", True),
            ("Plan PDF",
             "https://dtbrief.com/plans/"
             "agentic-ai-cloud-consultant.pdf", False),
            ("Study guide",
             "https://dtbrief.com/plans/"
             "agentic-ai-cloud-consultant-study-guide.pdf", False),
            ("Plan page", "../plans/agentic-ai-cloud-consultant.html",
             False),
        ],
    },
]

# Phase wording from plans/agentic-ai-cloud-consultant.html.
PHASE_WEEKS = [(1, 4), (5, 7), (8, 12), (13, 14), (15, 16)]
WEEK_TITLES = {}
try:
    import json as _json
    WEEK_TITLES = {w["week"]: w["title"] for w in _json.load(
        open(os.path.join(BASE, "tools", "paths-weeks.json"),
             encoding="utf-8"))["weeks"]}
except Exception:
    WEEK_TITLES = {}

PHASES = [
    ("Cloud foundations", "Weeks 1&ndash;4",
     "Compute, storage, networking, identity and access management "
     "(IAM), and billing on one cloud &mdash; AWS first. Ends with a "
     "mini-project live in a free-tier account, billing alert set on "
     "day one."),
    ("Generative AI fundamentals", "Weeks 5&ndash;7",
     "How large language models actually work: tokens, context "
     "windows, embeddings, retrieval-augmented generation (RAG), and "
     "why models hallucinate. First API calls and a tiny RAG notebook "
     "over your own documents."),
    ("Agentic AI, the core", "Weeks 8&ndash;12",
     "Build agents, not just prompts &mdash; an agent plans, calls "
     "tools, observes results, and loops until a task is done. Four "
     "projects, from a tool-using agent to a multi-agent workflow."),
    ("Production &amp; consulting-grade skills", "Weeks 13&ndash;14",
     "The things clients actually pay consultants for: security, "
     "evaluation and observability, deployment patterns, and cost "
     "and latency control."),
    ("Become a consultant", "Weeks 15&ndash;16",
     "Turn skills into a credible first offer: a GitHub portfolio, "
     "two demos aimed at one starter niche, and a one-page scoped "
     "pilot offer."),
]

PATHS_CSS = """
      /* Learning Paths (Dec 14, 2026): progress + episode cards */
      .path-progress { border: 1px solid var(--rule); border-radius: 12px; padding: 14px 16px; margin: 22px 0; background: var(--card); }
      .path-progress .row { display: flex; justify-content: space-between; gap: 12px; font-family: "IBM Plex Mono", monospace; font-size: 11.5px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: var(--ink-faint); margin-bottom: 9px; }
      .path-bar { height: 8px; background: var(--rule); border-radius: 99px; overflow: hidden; }
      .path-bar i { display: block; height: 100%; background: var(--accent); border-radius: 99px; }
      .path-ep { border: 1px solid var(--rule); border-radius: 12px; padding: 16px 18px; margin: 0 0 14px; background: var(--card); }
      .path-ep .w-label { display: block; margin-bottom: 5px; font-family: "IBM Plex Mono", monospace; font-size: 11.5px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: var(--accent); }
      .path-ep h2 { font-family: "Sora", sans-serif; font-size: 20px; line-height: 1.3; margin: 0 0 6px; }
      .path-ep p { font-size: 15.5px; line-height: 1.55; color: var(--ink-soft); margin: 0 0 12px; }
      .path-btns { display: flex; gap: 8px; flex-wrap: wrap; }
      .path-btn { font-family: "IBM Plex Mono", monospace; font-size: 12.5px; font-weight: 600; text-decoration: none; border-radius: 999px; padding: 7px 14px; border: 1px solid var(--accent); color: var(--accent); }
      .path-btn.solid { background: var(--accent); color: var(--chip-ink); }
      .path-phase { border-top: 1px solid var(--rule); padding: 13px 0; display: flex; gap: 14px; align-items: flex-start; }
      .path-phase .num { font-family: "IBM Plex Mono", monospace; font-weight: 700; color: var(--accent); font-size: 16px; }
      .path-phase b { display: block; font-size: 15.5px; margin-bottom: 2px; }
      .path-phase .weeks { font-family: "IBM Plex Mono", monospace; font-size: 11.5px; letter-spacing: .08em; text-transform: uppercase; color: var(--ink-faint); }
      .path-phase p.path-weeklinks { font-family: "IBM Plex Mono", monospace; font-size: 12.5px; line-height: 1.9; }
      .path-phase p { font-size: 14.5px; line-height: 1.55; color: var(--ink-soft); margin: 4px 0 0; }
"""


def load_topnav():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "set_topnav", os.path.join(BASE, "tools", "set-topnav.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sub_once(html, pattern, repl, name):
    new, n = re.subn(pattern, lambda _: repl, html, count=1, flags=re.S)
    assert n == 1, "anchor not found exactly once: %s" % name
    return new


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

def build_paths():
    posts = sorted(glob.glob(os.path.join(BASE, "posts",
                                          "????-??-??-*.html")))
    assert posts, "no post template found"
    with open(posts[-1], encoding="utf-8") as f:
        h = f.read()
    # No nav item for Paths (menu stays 8); Learning Center active.
    h = load_topnav().apply_to_html(h, "../", "learn")
    h = re.sub(r"[ ]*<!-- podcast-schema -->.*?<!-- /podcast-schema -->\n?",
               "", h, flags=re.S)
    h = re.sub(r"[ ]*<!-- breadcrumbs -->.*?<!-- /breadcrumbs -->\n?",
               "", h, flags=re.S)
    h = sub_once(h, r"    </style>", PATHS_CSS + "    </style>",
                 "paths css")
    desc = ("Learning Paths &mdash; Francisco Medina learning "
            "agentic AI in public: the free 16-week path to cloud "
            "consultant, episode by episode, with plan, study guide "
            "and progress.")
    h = sub_once(h, r'<meta name="description" content="[^"]*" />',
                 '<meta name="description" content="%s" />' % desc,
                 "meta description")
    h = sub_once(h, r'<meta property="og:title" content="[^"]*" />',
                 '<meta property="og:title" content="Learning Paths '
                 '&mdash; Learning Agentic AI, in Public &mdash; '
                 'Daily Tech Briefing" />', "og title")
    h = sub_once(h, r'<meta property="og:description" content="[^"]*" />',
                 '<meta property="og:description" content="%s" />' % desc,
                 "og description")
    h = sub_once(h, r'<meta property="og:url" content="[^"]*" />',
                 '<meta property="og:url" '
                 'content="https://dtbrief.com/paths/" />', "og url")
    if re.search(r'[ ]*<link rel="canonical" href="[^"]*" />', h):
        h = re.sub(r'[ ]*<link rel="canonical" href="[^"]*" />',
                   '    <link rel="canonical" '
                   'href="https://dtbrief.com/paths/" />', h, count=1)
    else:
        h = sub_once(h, r'<meta property="og:url" content="[^"]*" />',
                     '<meta property="og:url" '
                     'content="https://dtbrief.com/paths/" />\n'
                     '    <link rel="canonical" '
                     'href="https://dtbrief.com/paths/" />',
                     "canonical insert")
    h = sub_once(h, r'<meta property="og:image" content="[^"]*" />',
                 '<meta property="og:image" content="%s" />' % GENERIC_OG,
                 "og image")
    h = sub_once(h, r'<meta name="twitter:image" content="[^"]*" />',
                 '<meta name="twitter:image" content="%s" />' % GENERIC_OG,
                 "twitter image")
    h = sub_once(h, r"<title>[^<]*</title>",
                 "<title>Learning Paths &mdash; Learning Agentic AI, "
                 "in Public &mdash; Daily Tech Briefing</title>",
                 "title")
    h = sub_once(h, r'<div class="sr-mast-date">.*?</div>',
                 '<div class="sr-mast-date"><strong>Learning Paths'
                 '</strong><span>Learning agentic AI, in public</span>'
                 '</div>', "masthead meta")

    schema = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "Learning Paths — Learning Agentic AI, in Public",
        "url": "https://dtbrief.com/paths/",
        "description": html_mod.unescape(desc),
        "author": {"@type": "Person", "name": "Francisco Medina",
                   "jobTitle": "Editor, Daily Tech Briefing",
                   "url": "https://dtbrief.com/newsroom/"},
    }
    h = sub_once(
        h, r'\{"@context":"https://schema\.org".*?\}\n    </script>',
        json.dumps(schema, ensure_ascii=False) + "\n    </script>",
        "json-ld")

    pct = round(100.0 * PROGRESS["week"] / PROGRESS["of"])
    article = ['      <article>',
               '        <div class="dateline-row">',
               '          <span class="kicker">Learning Paths</span>',
               '        </div>',
               '',
               '        <h1>Learning Agentic AI, in Public</h1>',
               '',
               '        <p class="deck">I&rsquo;m Francisco Medina, '
               'editor of the Daily Tech Briefing. I&rsquo;m learning '
               'to become a cloud consultant in agentic AI &mdash; '
               'and publishing the whole path: the plan, the study '
               'guides, the videos, and my progress. Free resources '
               'only, about 1 to 1.5 hours a day alongside a job. '
               'Follow along or steal the map.</p>',
               '',
               '        <div class="path-progress">',
               '          <div class="row"><span>16-week path</span>'
               '<span>Week %d of %d</span></div>'
               % (PROGRESS["week"], PROGRESS["of"]),
               '          <div class="path-bar" role="progressbar" '
               'aria-valuenow="%d" aria-valuemin="0" '
               'aria-valuemax="%d" aria-label="Week %d of %d">'
               '<i style="width:%d%%"></i></div>'
               % (PROGRESS["week"], PROGRESS["of"],
                  PROGRESS["week"], PROGRESS["of"], pct),
               '        </div>',
               '']
    for ep in EPISODES:
        article += [
            '        <section class="path-ep">',
            '          <span class="w-label">Episode %d &middot; %s '
            '&middot; %s</span>'
            % (ep["no"], ep["date_long"], ep["meta"]),
            '          <h2>%s</h2>' % ep["title"],
            '          <p>%s</p>' % ep["deck"],
            '          <div class="path-btns">']
        for label, href, solid in ep["links"]:
            ext = ' target="_blank" rel="noopener"' \
                if href.startswith("http") else ""
            article.append(
                '            <a class="path-btn%s" href="%s"%s>%s</a>'
                % (" solid" if solid else "", href, ext, label))
        article += ['          </div>',
                    '        </section>',
                    '']
    article += ['        <h2><span class="num">5</span> The five '
                'phases</h2>', '']
    for i, (name, weeks, text) in enumerate(PHASES, 1):
        lo, hi = PHASE_WEEKS[i - 1]
        week_links = " &middot; ".join(
            '<a href="week-%d/">Week %d: %s</a>'
            % (n, n, WEEK_TITLES.get(n, ""))
            for n in range(lo, hi + 1))
        article += [
            '        <div class="path-phase">',
            '          <span class="num">%d</span>' % i,
            '          <div><b>%s</b> '
            '<span class="weeks">%s</span><p>%s</p>'
            '<p class="path-weeklinks">%s</p></div>'
            % (name, weeks, text, week_links),
            '        </div>']
    article += ['',
                '        <p style="margin-top:20px;">New episodes land '
                'here as I work through the weeks. The daily lessons '
                'in the <a href="../learn/">Learning Center</a> are '
                'the short version; this is the long road.</p>',
                '',
                '        ' + SUBSCRIBE_BAND,
                '      </article>']
    h = sub_once(h, r"      <article>.*?</article>",
                 "\n".join(article), "paths article")
    return h


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    page = build_paths()
    out = os.path.join(OUT_DIR, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print("paths/index.html written: %d bytes, %d episodes"
          % (len(page), len(EPISODES)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
