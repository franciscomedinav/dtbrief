#!/usr/bin/env python3
"""Build a Learning Center lesson page and regenerate the learn index.

Usage:
  python3 tools/build-lesson.py tools/lessons/YYYY-MM-DD-<slug>.json
  python3 tools/build-lesson.py --reindex

The lesson JSON holds all content (title, deck, key ideas, sections, terms,
images, briefing link, sources). The lesson HTML is rendered from the newest
daily-post v2 template (newest file in posts/), with the Learning Center CSS
extras injected. The registry tools/lessons.json lists lessons newest-first;
learn/index.html is regenerated from it on every build.

Section rendering rules (kept simple so the daily cron worker can write the
JSON by hand):
  - "paras": list of raw HTML <p>...</p> strings, in order.
  - "loop": {"steps": [{"t": ..., "d": ...}]} renders the 4-step diagram
    after the section's FIRST paragraph (or after paragraph N with
    "loop_after": N, 0-based).
  - "figure": {"src", "alt", "caption"} renders after the FIRST paragraph
    (or after paragraph N with "figure_after": N).
  - "vs": [{"label", "text", "agent": bool}] renders comparison cards after
    the LAST paragraph.
  - "pull": a pull-quote string, rendered last in the section.
  - "hero": page-level figure rendered right after the byline.
"""
import glob
import html as html_mod
import json
import os
import re
import subprocess
import sys

BASE = os.path.expanduser("~/workspace/dtbrief-blog")
LEARN_DIR = os.path.join(BASE, "learn")
LESSONS_DIR = os.path.join(BASE, "tools", "lessons")
REGISTRY = os.path.join(BASE, "tools", "lessons.json")

EXTRA_CSS = """
      /* Learning Center extras: figures, loop diagram, comparison cards */
      .figure { margin: 28px 0; }
      .figure img { display: block; width: 100%; height: auto; border-radius: 14px; border: 1px solid var(--rule); }
      .figure figcaption { font-size: 13.5px; color: var(--ink-faint); margin-top: 10px; line-height: 1.5; }
      .figure a { display: block; text-decoration: none; }
      .latest-lesson { border: 1px solid var(--accent); border-radius: 14px; background: var(--accent-soft); padding: 18px 20px; margin: 24px 0 4px; }
      .latest-lesson .w-label { display: block; margin-bottom: 6px; font-family: "IBM Plex Mono", monospace; font-size: 12px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: var(--accent); }
      .latest-lesson h2 { font-family: "Sora", sans-serif; font-size: 23px; line-height: 1.3; margin: 0 0 8px; }
      .latest-lesson h2 a { color: var(--ink); text-decoration: none; }
      .latest-lesson h2 a:hover { text-decoration: underline; }
      .latest-lesson p { font-size: 15.5px; line-height: 1.55; color: var(--ink-soft); margin: 0 0 10px; }
      .latest-lesson .read-latest { font-family: "IBM Plex Mono", monospace; font-size: 13px; font-weight: 600; }
      .loop-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 22px 0; }
      .loop-step { background: var(--accent-soft); border: 1px solid var(--rule); border-radius: 12px; padding: 16px 18px; }
      .loop-step .loop-num { display: inline-flex; align-items: center; justify-content: center; width: 28px; height: 28px; border-radius: 50%; background: var(--chip-bg); color: var(--chip-ink); font-family: "IBM Plex Mono", monospace; font-size: 14px; font-weight: 600; margin-bottom: 8px; }
      .loop-step strong { display: block; font-family: "Sora", sans-serif; font-size: 17px; margin-bottom: 4px; }
      .loop-step span { display: block; font-size: 15px; line-height: 1.5; color: var(--ink-soft); }
      .vs-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 22px 0; }
      .vs-card { border: 1px solid var(--rule); border-radius: 12px; padding: 18px; background: var(--card); }
      .vs-card.agent { border-color: var(--accent); background: var(--accent-soft); }
      .vs-card strong { display: block; font-family: "Sora", sans-serif; font-size: 18px; margin-bottom: 6px; }
      .vs-card span { display: block; font-size: 15px; line-height: 1.55; color: var(--ink-soft); }
      @media (max-width: 560px) {
        .loop-grid, .vs-grid { grid-template-columns: 1fr; }
      }
"""

INDEX_CSS = """
      /* Learning Center index v2 (Dec 28, 2026, Pepe approved preview
         learn-organized): scan-first, Start here, topic cards.
         Exact Signal Room tokens via --sr-* in /assets/v3.css. */
      .wrap article { max-width: 960px; }
      .lc-how { color: var(--sr-air-dim, #A9B4CC); font-size: 16.5px; line-height: 1.6; margin: 10px 0 26px; max-width: 760px; }
      .lc-label { font-family: "IBM Plex Mono", monospace; font-size: 12px; font-weight: 600; letter-spacing: .12em; text-transform: uppercase; color: var(--sr-signal, #00C2FF); }
      .lc-today { border: 1px solid var(--sr-signal, #00C2FF); border-top: 4px solid var(--sr-signal, #00C2FF); border-radius: 14px; background: var(--sr-panel, #101830); padding: 0; margin: 0 0 34px; display: grid; grid-template-columns: minmax(240px, 40%) 1fr; overflow: hidden; align-items: stretch; }
      .lc-today-img { display: block; height: 100%; }
      .lc-today-img img { display: block; width: 100%; height: 100%; object-fit: cover; }
      .lc-today-body { padding: 22px 24px; align-self: center; }
      .lc-today h2 { font-family: "Sora", sans-serif; font-size: 26px; text-transform: none; letter-spacing: normal; line-height: 1.25; margin: 8px 0; }
      .lc-today h2 a { color: var(--sr-air, #EDF1F8); text-decoration: none; }
      .lc-today h2 a:hover { color: var(--sr-signal, #00C2FF); }
      .lc-today p { color: var(--sr-air-dim, #A9B4CC); font-size: 16px; line-height: 1.6; margin: 0 0 12px; }
      @media (max-width: 640px) { .lc-today { grid-template-columns: 34% 1fr; } .lc-today-body { padding: 14px; } .lc-today h2 { font-size: 19px; } .lc-today p { font-size: 14px; line-height: 1.5; } .lc-today .lc-label { font-size: 10.5px; } .lc-today .lc-btn { font-size: 13.5px; padding: 8px 14px; } }
      .lc-btn { display: inline-block; background: var(--sr-signal, #00C2FF); color: var(--sr-on-signal, #0A0F1E); font-weight: 700; font-size: 15px; padding: 10px 18px; border-radius: 999px; text-decoration: none; }
      .lc-sec { font-family: "Sora", sans-serif; font-size: 24px; text-transform: none; letter-spacing: normal; margin: 36px 0 6px; color: var(--sr-air, #EDF1F8); }
      .lc-sub { color: var(--sr-air-dim, #A9B4CC); font-size: 15.5px; line-height: 1.55; margin: 0 0 18px; }
      .lc-start { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
      @media (max-width: 900px) { .lc-start { grid-template-columns: repeat(2, 1fr); } }
      @media (max-width: 620px) { .lc-start { grid-template-columns: 1fr; } }
      .lc-thumb { position: relative; flex: 0 0 96px; width: 96px; height: 72px; border-radius: 10px; overflow: hidden; display: block; }
      .lc-thumb img { width: 100%; height: 100%; object-fit: cover; display: block; }
      @media (max-width: 400px) { .lc-thumb { flex-basis: 72px; width: 72px; height: 54px; } }
      .lc-step { border: 1px solid var(--sr-line, rgba(0,194,255,.22)); border-radius: 14px; background: var(--sr-panel, #101830); padding: 14px; text-decoration: none; display: flex; gap: 12px; align-items: flex-start; }
      .lc-step-body { flex: 1; min-width: 0; }
      .lc-step:hover { border-color: var(--sr-signal, #00C2FF); }
      .lc-step .n, .lc-lessons .rank { position: absolute; top: 4px; left: 4px; display: inline-flex; width: 24px; height: 24px; border-radius: 50%; background: var(--sr-volt, #FFC800); color: var(--sr-on-volt, #0A0F1E); font-family: "IBM Plex Mono", monospace; font-size: 13px; font-weight: 700; align-items: center; justify-content: center; }
      .lc-step strong { display: block; font-family: "Sora", sans-serif; font-size: 16.5px; line-height: 1.3; color: var(--sr-air, #EDF1F8); margin-bottom: 6px; }
      .lc-step span { display: block; font-size: 14px; line-height: 1.5; color: var(--sr-air-dim, #A9B4CC); }
      .lc-filterbar { position: sticky; top: 0; z-index: 20; background: var(--sr-ink, #0A0F1E); padding: 14px 0 10px; margin-top: 30px; }
      .lc-search { width: 100%; box-sizing: border-box; background: var(--sr-panel, #101830); border: 1px solid var(--sr-line, rgba(0,194,255,.22)); border-radius: 999px; color: var(--sr-air, #EDF1F8); font-size: 16px; padding: 12px 18px; outline: none; }
      .lc-search:focus { border-color: var(--sr-signal, #00C2FF); }
      .lc-chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
      .lc-chip { border: 1px solid var(--sr-line, rgba(0,194,255,.22)); background: transparent; color: var(--sr-air-dim, #A9B4CC); border-radius: 999px; padding: 7px 13px; font-size: 13.5px; font-weight: 600; cursor: pointer; font-family: inherit; }
      .lc-chip[aria-pressed="true"] { background: var(--sr-signal, #00C2FF); color: var(--sr-on-signal, #0A0F1E); border-color: var(--sr-signal, #00C2FF); }
      .lc-count { font-family: "IBM Plex Mono", monospace; font-size: 12.5px; color: var(--sr-air-faint, #6E7B99); margin: 12px 0 0; }
      .lc-topics { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 18px; }
      @media (max-width: 720px) { .lc-topics { grid-template-columns: 1fr; } }
      .lc-topic { border: 1px solid var(--sr-line-soft, rgba(237,241,248,.09)); border-radius: 14px; background: var(--sr-panel, #101830); padding: 20px; }
      .lc-topic h3 { font-family: "Sora", sans-serif; font-size: 19px; margin: 0 0 4px; color: var(--sr-air, #EDF1F8); }
      .lc-topic .lc-tcount { font-family: "IBM Plex Mono", monospace; font-size: 12px; color: var(--sr-air-faint, #6E7B99); text-transform: uppercase; letter-spacing: .08em; }
      .lc-lessons { list-style: none; margin: 14px 0 0; padding: 0; }
      .lc-lessons li { padding: 11px 0; border-top: 1px solid var(--sr-line-soft, rgba(237,241,248,.09)); display: flex; gap: 12px; align-items: flex-start; }
      .lc-lesson-body { flex: 1; min-width: 0; }
      .lc-lessons a.lc-title { color: var(--sr-air, #EDF1F8); font-weight: 600; font-size: 15.5px; line-height: 1.4; text-decoration: none; }
      .lc-lessons a.lc-title:hover { color: var(--sr-signal, #00C2FF); }
      .lc-date { display: block; font-family: "IBM Plex Mono", monospace; font-size: 12px; color: var(--sr-air-faint, #6E7B99); margin-top: 3px; }
      .lc-new { background: var(--sr-coral, #FF5A3C); color: #fff; font-family: "IBM Plex Mono", monospace; font-size: 10.5px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; border-radius: 999px; padding: 2px 8px; margin-left: 8px; vertical-align: 2px; }
      .lc-terms { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
      .lc-terms a { font-size: 12px; color: var(--sr-air-dim, #A9B4CC); border: 1px solid var(--sr-line-soft, rgba(237,241,248,.09)); border-radius: 999px; padding: 3px 9px; text-decoration: none; }
      .lc-terms a:hover { color: var(--sr-signal, #00C2FF); border-color: var(--sr-signal, #00C2FF); }
      .lc-seeall { margin-top: 14px; background: none; border: 1px solid var(--sr-line, rgba(0,194,255,.22)); color: var(--sr-signal, #00C2FF); border-radius: 999px; padding: 8px 16px; font-weight: 700; font-size: 14px; cursor: pointer; font-family: inherit; }
      .lc-hidden { display: none !important; }
      .lc-paths { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 18px; }
      @media (max-width: 720px) { .lc-paths { grid-template-columns: 1fr; } }
      .lc-path { border: 1px solid var(--sr-line, rgba(0,194,255,.22)); border-radius: 14px; background: var(--sr-panel, #101830); padding: 20px; }
      .lc-path h3 { font-family: "Sora", sans-serif; font-size: 19px; margin: 6px 0 8px; }
      .lc-path h3 a { color: var(--sr-air, #EDF1F8); text-decoration: none; }
      .lc-path p { color: var(--sr-air-dim, #A9B4CC); font-size: 15px; line-height: 1.6; margin: 0 0 12px; }
      .lc-empty { color: var(--sr-air-dim, #A9B4CC); padding: 24px 0; font-size: 16px; }
"""

# Basic-to-advanced rank per topic (Dec 28, 2026 preview). New lessons
# not listed here append at the end of their topic by date until ranked.
LESSON_RANK = {
 "2026-12-04-ai-inference-explained": 1, "2026-12-02-open-weight-models-explained": 2,
 "2026-11-16-mixture-of-experts-explained": 3, "2026-11-23-vision-encoders-explained": 4,
 "2026-12-14-native-multimodality-explained": 5, "2026-11-20-diffusion-language-models-explained": 6,
 "2026-11-19-world-models-explained": 7, "2026-11-17-model-distillation-explained": 8,
 "2026-12-16-interpretability-explained": 9,
 "2026-11-10-ai-agents-explained": 1, "2026-12-15-computer-use-explained": 2,
 "2026-12-10-agent-search-explained": 3, "2026-12-08-interoperable-context-explained": 4,
 "2026-12-22-agent-standards-explained": 5, "2026-12-11-neuralese-explained": 6,
 "2026-12-21-misalignment-explained": 7,
 "2026-11-18-on-device-ai-explained": 1, "2026-11-30-custom-ai-chips-explained": 2,
 "2026-11-13-neoclouds-explained": 3, "2026-11-26-ebpf-explained": 4,
 "2026-12-18-advanced-packaging-explained": 5, "2026-12-09-export-controls-explained": 6,
 "2026-12-23-rare-earths-explained": 7, "2026-12-25-chip-bricking-explained": 8,
 "2026-12-28-social-engineering-explained": 1, "2026-12-17-zero-day-vulnerabilities-explained": 2,
 "2026-11-24-formal-verification-explained": 3, "2026-11-25-quantum-computing-explained": 4,
 "2026-12-01-post-quantum-cryptography-explained": 5,
 "2026-12-07-vibe-coding-explained": 1, "2026-12-24-formal-verification-explained": 2,
 "2026-11-11-vla-robot-brains": 1, "2026-11-27-brain-computer-interfaces-explained": 2,
 "2026-11-12-alphagenome-dna": 1, "2026-12-03-ai-scientists-explained": 2,
}
START_HERE = [
 ("2026-12-04-ai-inference-explained", "AI Inference", "How a model makes its answer \u2014 and why it is now the money layer."),
 ("2026-11-10-ai-agents-explained", "AI Agents", "A chatbot answers you. An agent does the job."),
 ("2026-12-02-open-weight-models-explained", "Open-Weight Models", "What you really get when you download the model."),
 ("2026-11-16-mixture-of-experts-explained", "Mixture of Experts", "Hundreds of specialists, one tiny traffic cop."),
 ("2026-12-15-computer-use-explained", "Computer Use", "Look, decide, click, look again."),
]
DISPLAY_TITLE = {
 "2026-11-24-formal-verification-explained": "Formal Verification, Part 1: Checking proofs",
 "2026-12-24-formal-verification-explained": "Formal Verification, Part 2: Checking code",
}
TOPIC_MERGE = {"Chips & Hardware": "Chips & Infrastructure",
               "Cloud & Infrastructure": "Chips & Infrastructure"}


def sub_once(html, pattern, repl, name):
    new, n = re.subn(pattern, repl, html, count=1, flags=re.S)
    assert n == 1, "anchor not found exactly once: %s" % name
    return new


def set_canonical(html, url):
    """Point the canonical tag at url (Dec 12, 2026 fix). The inherited
    post shell carries the previous post's canonical; swap it, or insert
    after og:url when the shell predates canonical tags."""
    tag = '    <link rel="canonical" href="%s" />' % url
    if re.search(r'[ ]*<link rel="canonical" href="[^"]*" />', html):
        return re.sub(r'[ ]*<link rel="canonical" href="[^"]*" />',
                      lambda _: tag, html, count=1)
    return sub_once(html, r'(<meta property="og:url" content="[^"]*" />)',
                    r'\1\n' + tag.replace("\\", "\\\\"), "canonical insert")


AUTHOR = {"@type": "Person", "name": "Francisco Medina",
          "jobTitle": "Editor, Daily Tech Briefing",
          "url": "https://dtbrief.com/newsroom/"}
PUBLISHER = {"@type": "Organization", "name": "Daily Tech Briefing",
             "url": "https://dtbrief.com/"}
GENERIC_OG = "https://dtbrief.com/assets/og-card-1200x630.png"


def set_share_image(html, url):
    """Point og:image + twitter:image at url (Dec 12, 2026). The
    inherited post shell carries the previous post's per-article
    image (assets/og/<slug>.jpg, tools/make-og-image.py); a lesson
    swaps in its own, the learn index resets to the generic card."""
    html = sub_once(html, r'<meta property="og:image" content="[^"]*" />',
                    '<meta property="og:image" content="%s" />' % url,
                    "og image")
    html = sub_once(html, r'<meta name="twitter:image" content="[^"]*" />',
                    '<meta name="twitter:image" content="%s" />' % url,
                    "twitter image")
    return html


def newest_post_template():
    posts = sorted(glob.glob(os.path.join(BASE, "posts", "????-??-??-*.html")))
    assert posts, "no post template found"
    return posts[-1]


def figure_html(fig, lazy=False):
    lazy_attr = ' loading="lazy"' if lazy else ""
    return ('        <figure class="figure">\n'
            '          <img src="%s" alt="%s" width="2048" height="1152"%s />\n'
            '          <figcaption>%s</figcaption>\n'
            '        </figure>' % (fig["src"], fig["alt"], lazy_attr,
                                   fig["caption"]))


def render_section(sec):
    out = ['        <section aria-labelledby="s%d">' % sec["num"],
           '          <h2 id="s%d"><span class="num">%d</span> %s</h2>'
           % (sec["num"], sec["num"], sec["title"])]
    paras = sec.get("paras", [])
    loop_after = sec.get("loop_after", 0)
    figure_after = sec.get("figure_after", 0)
    for i, p in enumerate(paras):
        out.append("          " + p)
        if i == loop_after:
            if sec.get("loop"):
                steps = sec["loop"]["steps"]
                out.append('          <div class="loop-grid" role="img" '
                           'aria-label="The agent loop: ' +
                           ", ".join(s["t"].lower() for s in steps) +
                           ', then repeat">')
                for j, s in enumerate(steps, 1):
                    out.append('            <div class="loop-step"><span '
                               'class="loop-num">%d</span><strong>%s</strong>'
                               '<span>%s</span></div>'
                               % (j, s["t"], s["d"]))
                out.append('          </div>')
        if i == figure_after:
            if sec.get("figure"):
                out.append(figure_html(sec["figure"], lazy=True))
    if sec.get("vs"):
        out.append('          <div class="vs-grid">')
        for card in sec["vs"]:
            cls = "vs-card agent" if card.get("agent") else "vs-card"
            out.append('            <div class="%s"><strong>%s</strong>'
                       '<span>%s</span></div>'
                       % (cls, card["label"], card["text"]))
        out.append('          </div>')
    if sec.get("pull"):
        out.append('          <div class="pull">%s</div>' % sec["pull"])
    out.append('        </section>')
    return "\n".join(out)


def render_terms(terms):
    out = ['        <section aria-labelledby="terms">',
           '          <h2 id="terms">Key terms</h2>',
           '          <ul class="watch">']
    for t in terms:
        out.append('            <li>\n'
                   '              <span class="w-label">%s</span>\n'
                   '              <span>%s</span>\n'
                   '            </li>' % (t["term"], t["def"]))
    out.append('          </ul>')
    out.append('        </section>')
    return "\n".join(out)


def lesson_body(lesson):
    parts = []
    if lesson.get("hero"):
        parts.append(figure_html(lesson["hero"]))
    parts.append('        <div class="keynums" role="group" '
                 'aria-label="Key ideas">')
    for k in lesson["key_ideas"]:
        parts.append('          <div class="keynum">\n'
                     '            <div class="fig">%s</div>\n'
                     '            <div class="lbl">%s</div>\n'
                     '          </div>' % (k["fig"], k["lbl"]))
    parts.append('        </div>')
    parts.append("")
    for sec in lesson["sections"]:
        parts.append(render_section(sec))
        parts.append("")
    if lesson.get("terms"):
        parts.append(render_terms(lesson["terms"]))
        parts.append("")
    b = lesson["briefing"]
    parts.append('        <div class="source-card">\n'
                 '          <div class="sc-label">From today&rsquo;s briefing'
                 '</div>\n'
                 '          <p>This lesson comes from today&rsquo;s Daily Tech '
                 'Briefing (Episode %d, %s): %s. Read the full briefing: '
                 '<a href="%s">%s</a>.</p>\n'
                 '        </div>'
                 % (b["episode"], lesson["date_long"], b["summary"],
                    b["url"], b["label"]))
    parts.append("")
    parts.append(render_sources(lesson["sources"]))
    return "\n".join(parts)

def render_sources(sources):
    """Sources card. Preferred form (Dec 28, 2026 audit #9): a list of
    {"label", "url", "note"} dicts, rendered as linked sources — the
    Standards rule is that a fact we cannot link does not run. A plain
    string still renders as-is for older lessons."""
    if isinstance(sources, list):
        items = []
        for src in sources:
            note = (" &mdash; %s" % src["note"]) if src.get("note") else ""
            items.append('            <li><a href="%s" target="_blank" '
                         'rel="noopener">%s</a>%s</li>'
                         % (src["url"], src["label"], note))
        return ('        <div class="source-card">\n'
                '          <div class="sc-label">Sources</div>\n'
                '          <ul>\n' + "\n".join(items) + '\n'
                '          </ul>\n'
                '        </div>')
    return ('        <div class="source-card">\n'
            '          <div class="sc-label">Sources</div>\n'
            '          <p>%s</p>\n'
            '        </div>' % sources)


def _load_topnav():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "set_topnav", os.path.join(BASE, "tools", "set-topnav.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TOPNAV = _load_topnav()


def fix_learn_nav(h):
    """Learn pages live in learn/ (prefix ../) and Learn is the active nav
    item. Since Nov 14, 2026 the header is the set-topnav.py block (the old
    .topnav string swaps are gone): regenerate the block in place with the
    Learn active state so rebuilt lessons keep the current header."""
    h = TOPNAV.apply_to_html(h, "../", "learn")
    # Dec 21, 2026 nav: active state is sr-active + aria-current
    # (the old data-nav="learn" class="active" markup is gone).
    assert 'class="dtb-tab sr-active" aria-current="page">Learn</a>' in h, \
        "learn nav fix failed"
    return h


def share_row(url, title, label):
    """Self-contained share row (inline styles; no CSS dependency).
    Added Nov 12, 2026 (Pepe) to posts and lessons."""
    from urllib.parse import quote
    u = quote(url, safe="")
    t = quote(title, safe="")
    pill = ("display:inline-block;background:#0A0F1E;color:#F4F6F8;"
            "border-radius:999px;padding:8px 16px;font-family:'IBM Plex Mono',"
            "monospace;font-size:13px;font-weight:600;text-decoration:none;")
    return (
        '        <div class="share-row" style="margin:28px 0 8px;'
        'padding-top:18px;border-top:1px solid #D8DEE7;">\n'
        '          <span style="font-family:\'IBM Plex Mono\',monospace;'
        'font-size:12px;letter-spacing:.12em;text-transform:uppercase;'
        'color:#5A6478;">%s</span>\n'
        '          <div style="margin-top:10px;display:flex;flex-wrap:wrap;'
        'gap:8px;">\n'
        '            <a href="https://twitter.com/intent/tweet?url=%s&text=%s" '
        'target="_blank" rel="noopener" style="%s">Post to X</a>\n'
        '            <a href="https://wa.me/?text=%s%%20%s" target="_blank" '
        'rel="noopener" style="%s">WhatsApp</a>\n'
        '            <a href="https://www.facebook.com/sharer/sharer.php?u=%s" '
        'target="_blank" rel="noopener" style="%s">Facebook</a>\n'
        '            <a href="#" onclick="navigator.clipboard.writeText'
        '(\'%s\');this.textContent=\'Link copied\';return false;" '
        'style="%s">Copy link</a>\n'
        '          </div>\n'
        '        </div>'
        % (label, u, t, pill, t, u, pill, u, pill, url, pill))


def newsletter_block():
    """Site-built newsletter band (Nov 13, 2026 — replaced the beehiiv JS
    embed, whose live rendering ignored the builder's width settings on
    phones). Same copy as the beehiiv form; the button links to the
    publication's beehiiv subscribe page (which does not support email
    prefill — verified Nov 13, 2026). v3 (Dec 4, 2026): class-based
    markup styled by /assets/v3.css (.nl-band — black in both themes)."""
    return (
        '<div class="newsletter-band nl-band">'
        '<div class="nl-h">Get the free CES 2027 guide + the daily briefing</div>'
        '<p class="nl-p"><em>CES 2027: The 10 Announcements That Will Matter</em> (free PDF, arrives with your welcome email) plus the 8&ndash;10 tech stories that matter, weekday mornings by 7 AM ET, in plain English in about 4 minutes. Free, no spam, unsubscribe anytime.</p>'
        '<form class="nl-form" data-nl-form><input type="email" name="email" required placeholder="you@example.com" aria-label="Email address"><button type="submit" class="nl-btn">Subscribe</button><p class="nl-msg" role="status" aria-live="polite"></p></form>'
        '<div class="nl-more"><a href="/subscribe/">See what you get &rarr;</a></div>'
        '</div>')


def build_lesson(lesson):
    with open(newest_post_template(), encoding="utf-8") as f:
        h = f.read()
    slug = lesson["slug"]
    # Strip the template post's PodcastEpisode + BreadcrumbList blocks
    # (Dec 12, 2026): a lesson is not a podcast episode, and its own
    # breadcrumb is added fresh by _add_breadcrumbs() after the build.
    h = re.sub(r"[ ]*<!-- podcast-schema -->.*?<!-- /podcast-schema -->\n?",
               "", h, flags=re.S)
    h = re.sub(r"[ ]*<!-- breadcrumbs -->.*?<!-- /breadcrumbs -->\n?",
               "", h, flags=re.S)
    h = re.sub(r"[ ]*<!-- seo-go-deeper -->.*?<!-- /seo-go-deeper -->\n?",
               "", h, flags=re.S)
    h = re.sub(r"[ ]*<!-- today-lesson -->.*?<!-- /today-lesson -->\n?",
               "", h, flags=re.S)
    h = fix_learn_nav(h)
    h = sub_once(h, r'    </style>', EXTRA_CSS + '    </style>', "extra css")
    h = sub_once(h, r'<meta name="description" content="[^"]*" />',
                 '<meta name="description" content="%s" />'
                 % lesson["meta_description"], "meta description")
    h = sub_once(h, r'<meta property="og:title" content="[^"]*" />',
                 '<meta property="og:title" content="%s" />'
                 % lesson["og_title"], "og title")
    h = sub_once(h, r'<meta property="og:description" content="[^"]*" />',
                 '<meta property="og:description" content="%s" />'
                 % lesson["og_description"], "og description")
    h = sub_once(h, r'<meta property="og:url" content="[^"]*" />',
                 '<meta property="og:url" content="https://dtbrief.com/learn/%s.html" />'
                 % slug, "og url")
    h = set_canonical(h, "https://dtbrief.com/learn/%s.html" % slug)
    og_image = "https://dtbrief.com/assets/og/%s.jpg" % slug
    h = set_share_image(h, og_image)
    # Person author schema (Dec 12, 2026): every field is this
    # lesson's own — headline/dates/description/image must never be
    # inherited stale from the post shell.
    schema = {"@context": "https://schema.org", "@type": "Article",
              "headline": html_mod.unescape(lesson["title"]),
              "description": html_mod.unescape(lesson["meta_description"]),
              "datePublished": lesson["date"],
              "dateModified": lesson["date"],
              "author": AUTHOR, "publisher": PUBLISHER,
              "image": og_image,
              "mainEntityOfPage":
                  "https://dtbrief.com/learn/%s.html" % slug}
    h = sub_once(h, r'\{"@context":"https://schema\.org".*?\}\n    </script>',
                 json.dumps(schema, ensure_ascii=False,
                            separators=(",", ":")).replace("\\", "\\\\")
                 + "\n    </script>",
                 "json-ld")
    h = sub_once(h, r'<title>[^<]*</title>',
                 '<title>%s &mdash; Learning Center &mdash; Daily Tech Briefing</title>'
                 % lesson["title_short"], "title")
    h = sub_once(h, r'<div class="sr-mast-date">.*?</div>',
                 '<div class="sr-mast-date">'
                 '<strong>Learning Center</strong>'
                 '<span>One technology, explained in plain English</span>'
                 '</div>', "masthead meta")
    h = sub_once(h, r'<span class="kicker">[^<]*</span>',
                 '<span class="kicker">Learning Center &middot; Lesson %d</span>'
                 % lesson["lesson_no"], "kicker")
    h = sub_once(h, r'<h1>.*?</h1>',
                 '<h1>%s</h1>' % lesson["title"], "h1")
    h = sub_once(h, r'<p class="deck">.*?</p>',
                 '<p class="deck">%s</p>' % lesson["deck"], "deck")
    h = sub_once(h, r'<span>\d+ min read</span>',
                 '<span>%s</span>' % lesson["read_time"], "read time")
    h = sub_once(h, r'<span>[A-Z][a-z]+ \d{1,2}, \d{4}</span>',
                 '<span>%s</span>' % lesson["date_long"], "byline date")
    # Replace everything from the key-numbers block to </article> with the
    # lesson body (this also drops the listen bar, digest, episode note).
    start = h.index('<div class="keynums"')
    end = h.index('      </article>')
    h = h[:start] + lesson_body(lesson) + "\n" + newsletter_block() + "\n" + share_row(
        "https://dtbrief.com/learn/%s.html" % slug,
        lesson["title"], "Share this lesson") + "\n" + h[end:]
    # Exit-intent CES guide popup (Layer 2, Dec 17, 2026): inline, no
    # shared-asset change. Lesson pages only, not the learn index.
    import ces_guide_popup
    h, _ = ces_guide_popup.apply_to_html(h)
    # Footer: the template's old "All posts" span belonged to the pre-Nov-14
    # minimal footer; pages now inherit the shared site footer as-is (it
    # already links the Learning Center), so there is nothing to swap.
    return h


def load_registry():
    if os.path.exists(REGISTRY):
        return json.load(open(REGISTRY, encoding="utf-8"))
    return []


def save_registry(lessons):
    tmp = REGISTRY + ".tmp"
    json.dump(lessons, open(tmp, "w", encoding="utf-8"), indent=2)
    os.replace(tmp, REGISTRY)


# Lesson discovery (Dec 12, 2026, Pepe item 3): /learn/ groups lessons
# by topic. Topic lives in each lesson JSON ("topic"); the registry
# entry carries it too. A lesson with no topic lands in "More lessons"
# so a missing field never breaks the index — add "topic" to the JSON.
TOPIC_ORDER = ["AI Models", "Agents", "Chips & Infrastructure",
               "Security & Quantum", "Building with AI",
               "Robotics & New Interfaces", "AI for Science"]


def lesson_topics():
    topics = {}
    for path in glob.glob(os.path.join(LESSONS_DIR, "*.json")):
        if "DRAFT" in os.path.basename(path):
            continue
        try:
            d = json.load(open(path, encoding="utf-8"))
        except Exception:
            continue
        if d.get("topic"):
            topics[d["slug"]] = d["topic"]
    return topics


def build_index(registry):
    """Learning Center index v2 (Dec 28, 2026): transplant of the
    Pepe-approved learn-organized preview — today's lesson, Start here
    foundations, search + topic chips, topic cards basic-to-advanced
    with See all, glossary term chips, Francisco's paths at the bottom.
    Daily builds keep this design; new lessons append to their topic."""
    with open(newest_post_template(), encoding="utf-8") as f:
        h = f.read()
    h = fix_learn_nav(h)
    h = re.sub(r"[ ]*<!-- podcast-schema -->.*?<!-- /podcast-schema -->\n?", "", h, flags=re.S)
    h = re.sub(r"[ ]*<!-- breadcrumbs -->.*?<!-- /breadcrumbs -->\n?", "", h, flags=re.S)
    h = re.sub(r"[ ]*<!-- seo-go-deeper -->.*?<!-- /seo-go-deeper -->\n?", "", h, flags=re.S)
    h = re.sub(r"[ ]*<!-- today-lesson -->.*?<!-- /today-lesson -->\n?", "", h, flags=re.S)
    # Fresh asset token, never fetched pre-deploy (cache trap rule).
    h = h.replace("/assets/v3.css?v=20261222-2", "/assets/v3.css?v=20261228-5")
    h = h.replace("/assets/v3.js?v=20261222-2", "/assets/v3.js?v=20261228-5")
    latest = registry[0]
    h = sub_once(h, r'    </style>', EXTRA_CSS + INDEX_CSS + '    </style>', "idx extra css")
    h = sub_once(h, r'<meta name="description" content="[^"]*" />',
                 '<meta name="description" content="Learning Center &mdash; '
                 'one technology from the Daily Tech Briefing, explained in '
                 'plain English. A new lesson every weekday." />', "idx meta")
    h = sub_once(h, r'<meta property="og:title" content="[^"]*" />',
                 '<meta property="og:title" content="Learning Center '
                 '&mdash; Daily Tech Briefing" />', "idx og title")
    h = sub_once(h, r'<meta property="og:description" content="[^"]*" />',
                 '<meta property="og:description" content="One technology '
                 'from the daily briefing, explained in plain English. A '
                 'new lesson every weekday." />', "idx og desc")
    h = sub_once(h, r'<meta property="og:url" content="[^"]*" />',
                 '<meta property="og:url" content="https://dtbrief.com/learn/" />', "idx og url")
    h = set_canonical(h, "https://dtbrief.com/learn/")
    h = set_share_image(h, GENERIC_OG)
    h = sub_once(h, r'\{"@context":"https://schema\.org".*?\}\n    </script>',
                 '{"@context":"https://schema.org","@type":"WebPage",'
                 '"name":"Learning Center","url":"https://dtbrief.com/learn/"}\n    </script>', "idx json-ld")
    h = sub_once(h, r'<title>[^<]*</title>',
                 '<title>Learning Center &mdash; Daily Tech Briefing</title>', "idx title")
    h = sub_once(h, r'<div class="sr-mast-date">.*?</div>',
                 '<div class="sr-mast-date"><strong>Learning Center</strong>'
                 '<span>One technology, explained in plain English</span></div>', "idx masthead meta")

    by_slug = {e["slug"]: e for e in registry}
    topics_map = lesson_topics()
    groups = {}
    for e in registry:
        topic = e.get("topic") or topics_map.get(e["slug"]) or "More lessons"
        topic = TOPIC_MERGE.get(topic, topic)
        groups.setdefault(topic, []).append(e)
    for topic in groups:
        groups[topic].sort(key=lambda e: (LESSON_RANK.get(e["slug"], 99), e["date"]))
    ordered = [t for t in TOPIC_ORDER if t in groups]
    ordered += sorted(t for t in groups if t not in TOPIC_ORDER and t != "More lessons")
    if "More lessons" in groups:
        ordered.append("More lessons")

    from datetime import date as _date
    latest_d = _date.fromisoformat(latest["date"])

    def is_new(e):
        return (latest_d - _date.fromisoformat(e["date"])).days <= 6

    gloss_path = os.path.join(BASE, "glossary", "index.html")
    gloss_ids = set()
    if os.path.exists(gloss_path):
        gloss_ids = set(re.findall(r'id="(term-[^"]+)"',
                                   open(gloss_path, encoding="utf-8").read()))

    def term_chip(t):
        slug = "term-" + re.sub(r"[^a-z0-9]+", "-", t["term"].lower()).strip("-")
        href = "../glossary/#" + slug if slug in gloss_ids else "../glossary/"
        return '<a href="%s">%s</a>' % (href, t["term"])

    def thumb_html(e, badge=""):
        hero = e.get("hero") or {}
        if not hero.get("src"):
            return '<span class="lc-thumb">%s</span>' % badge
        alt = html_mod.escape(hero.get("index_alt", hero.get("alt", "")), quote=True)
        return ('<span class="lc-thumb"><img src="%s" alt="%s" width="96" '
                'height="72" loading="lazy" decoding="async" />%s</span>'
                % (hero["src"], alt, badge))

    def lesson_li(e, rank, extra):
        title = DISPLAY_TITLE.get(e["slug"], e["title"])
        search = html_mod.escape((title + " " + e["deck_short"] + " " +
                                  " ".join(t["term"] for t in e.get("terms", []))).lower(), quote=True)
        new = '<span class="lc-new">New</span>' if is_new(e) else ""
        terms = ""
        if e.get("terms"):
            terms = ('<div class="lc-terms">' +
                     "".join(term_chip(t) for t in e["terms"]) + '</div>')
        part = ""
        if e["slug"] == "2026-11-24-formal-verification-explained":
            part = ' &middot; <a href="2026-12-24-formal-verification-explained.html">Part 2: Checking code</a>'
        if e["slug"] == "2026-12-24-formal-verification-explained":
            part = ' &middot; <a href="2026-11-24-formal-verification-explained.html">Part 1: Checking proofs</a>'
        return ('<li class="lc-lesson%s" data-search="%s">%s'
                '<div class="lc-lesson-body">'
                '<a class="lc-title" href="%s.html">%s</a>%s'
                '<span class="lc-date">%s &middot; %s%s</span>%s</div></li>'
                % (" lc-extra lc-hidden" if extra else "", search,
                   thumb_html(e, '<span class="rank">%d</span>' % rank),
                   e["slug"], title, new, e["date_long"], e["read_time"],
                   part, terms))

    a = ['      <article>',
         '        <div class="dateline-row"><span class="kicker">Learning Center</span></div>',
         '        <h1>Learning Center</h1>',
         '        <p class="lc-how"><strong>How it works:</strong> one lesson '
         'every weekday, in plain English, about 4 minutes &mdash; what it is, '
         'how it works, and why it matters. New here? Start with the five '
         'foundations below.</p>']
    # Today's lesson
    a += ['        <section class="lc-today" aria-label="Today&rsquo;s lesson">']
    hero = latest.get("hero")
    if hero:
        alt = html_mod.escape(hero.get("index_alt", hero.get("alt", "")), quote=True)
        a.append('          <a class="lc-today-img" href="%s.html">'
                 '<img src="%s" alt="%s" width="800" height="600" '
                 'fetchpriority="high" /></a>' % (latest["slug"], hero["src"], alt))
    a += ['          <div class="lc-today-body">',
          '          <span class="lc-label">Today&rsquo;s lesson &middot; %s &middot; %s</span>'
          % (latest["date_long"], latest["read_time"]),
          '          <h2><a href="%s.html">%s</a></h2>' % (latest["slug"], latest["title"]),
          '          <p>%s</p>' % latest["deck_short"],
          '          <a class="lc-btn" href="%s.html">Read today&rsquo;s lesson &rarr;</a>' % latest["slug"],
          '          </div>',
          '        </section>']
    # Start here
    a += ['        <h2 class="lc-sec">Start here</h2>',
          '        <p class="lc-sub">Five foundation lessons, in order. '
          'Finish these and the rest of the Learning Center opens up.</p>',
          '        <div class="lc-start">']
    for i, (slug, name, why) in enumerate(START_HERE, 1):
        if slug in by_slug:
            a.append('          <a class="lc-step" href="%s.html">%s'
                     '<span class="lc-step-body"><strong>%s</strong>'
                     '<span>%s</span></span></a>'
                     % (slug, thumb_html(by_slug[slug],
                                         '<span class="n">%d</span>' % i),
                        name, why))
    a.append('        </div>')
    # Filter bar
    a += ['        <div class="lc-filterbar">',
          '          <input class="lc-search" id="lc-search" type="search" '
          'placeholder="Search %d lessons&hellip;" aria-label="Search lessons">' % len(registry),
          '          <div class="lc-chips" role="group" aria-label="Filter by topic">',
          '            <button class="lc-chip" data-topic="all" aria-pressed="true">All &middot; %d</button>' % len(registry)]
    for topic in ordered:
        a.append('            <button class="lc-chip" data-topic="%s" aria-pressed="false">%s &middot; %d</button>'
                 % (topic, topic, len(groups[topic])))
    a += ['          </div>',
          '          <p class="lc-count" id="lc-count">%d lessons shown</p>' % len(registry),
          '        </div>',
          '        <div class="lc-topics" id="lc-topics">']
    for topic in ordered:
        lessons = groups[topic]
        tid = re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")
        a += ['          <section class="lc-topic" data-topic="%s" aria-labelledby="topic-%s">' % (topic, tid),
              '            <h3 id="topic-%s">%s</h3>' % (tid, topic),
              '            <span class="lc-tcount">%d lessons &middot; basic to advanced</span>' % len(lessons),
              '            <ol class="lc-lessons">']
        for i, e in enumerate(lessons, 1):
            a.append('              ' + lesson_li(e, i, extra=i > 3))
        a.append('            </ol>')
        if len(lessons) > 3:
            a.append('            <button class="lc-seeall" type="button">See all %d lessons</button>' % len(lessons))
        a.append('          </section>')
    a += ['        </div>',
          '        <p class="lc-empty lc-hidden" id="lc-empty">No lessons match. '
          'Try a different search.</p>']
    # Learning paths, Francisco's, near the bottom
    a += ['        <h2 class="lc-sec">Learning paths</h2>',
          '        <p class="lc-sub">Francisco&rsquo;s own paths, learning in public.</p>',
          '        <div class="lc-paths">',
          '          <section class="lc-path"><span class="lc-label">Francisco&rsquo;s path</span>',
          '            <h3><a href="../paths/">Learning Agentic AI, in Public</a></h3>',
          '            <p>His 16-week path to cloud consultant in agentic AI &mdash; '
          'the plan, the study guide, the videos, and his progress. Free resources only.</p>',
          '            <a class="lc-btn" href="../paths/">Follow the path &rarr;</a></section>',
          '          <section class="lc-path"><span class="lc-label">Francisco&rsquo;s path</span>',
          '            <h3><a href="python-ai/">Python for AI</a></h3>',
          '            <p>Learning Python for AI in public, lesson by lesson, '
          'with real code and real output.</p>',
          '            <a class="lc-btn" href="python-ai/">Start Python &rarr;</a></section>',
          '        </div>',
          '        <div class="source-card" style="margin-top:34px">',
          '          <div class="sc-label">New here?</div>',
          '          <p>The Learning Center is the classroom next to the newsroom. '
          'The <a href="../index.html">Daily Tech Briefing</a> tells you what '
          'happened today; this is where you learn the technology behind it. '
          'Key terms link to the <a href="../glossary/">Glossary</a>.</p>',
          '        </div>',
          '        ' + newsletter_block(),
          '      </article>',
          '''<script>
(function(){
  var q=document.getElementById('lc-search'),count=document.getElementById('lc-count'),
      empty=document.getElementById('lc-empty'),topic='all';
  function apply(){
    var needle=(q.value||'').trim().toLowerCase(),shown=0;
    document.querySelectorAll('.lc-topic').forEach(function(card){
      var topicOk=(topic==='all'||card.dataset.topic===topic),cardShown=0;
      card.querySelectorAll('.lc-lesson').forEach(function(li){
        var ok=topicOk&&(!needle||li.dataset.search.indexOf(needle)>-1);
        if(ok&&needle){li.classList.remove('lc-hidden');}
        else if(ok&&li.classList.contains('lc-extra')&&!card.dataset.open){li.classList.add('lc-hidden');}
        else{li.classList.toggle('lc-hidden',!ok);}
        if(ok){cardShown++;shown++;}
      });
      card.classList.toggle('lc-hidden',cardShown===0);
    });
    count.textContent=shown+' lessons shown';
    empty.classList.toggle('lc-hidden',shown>0);
  }
  q.addEventListener('input',apply);
  document.querySelectorAll('.lc-chip').forEach(function(chip){
    chip.addEventListener('click',function(){
      topic=chip.dataset.topic;
      document.querySelectorAll('.lc-chip').forEach(function(c){c.setAttribute('aria-pressed',c===chip?'true':'false');});
      apply();
    });
  });
  document.querySelectorAll('.lc-seeall').forEach(function(btn){
    btn.addEventListener('click',function(){
      var card=btn.closest('.lc-topic');card.dataset.open='1';
      card.querySelectorAll('.lc-extra').forEach(function(li){li.classList.remove('lc-hidden');});
      btn.remove();
    });
  });
})();
</script>''']
    h = sub_once(h, r'      <article>.*?</article>', "\n".join(a), "idx article")
    return h


def regen_sitemap_feed():
    """Regenerate sitemap.xml + feed.xml (Dec 12, 2026 fix).

    The daily run regenerates both in step 9, before the day's lesson is
    built in step 10 — so the newest lesson was always missing from the
    sitemap and feed until the next day. Regenerating here, right after
    the lesson lands, closes the gap at the source. The step-10 push
    should include sitemap.xml and feed.xml."""
    here = os.path.dirname(os.path.abspath(__file__))
    for script in ("build-glossary.py", "build-sitemap.py",
                   "build-feed.py", "build-news-sitemap.py"):
        subprocess.run([sys.executable, os.path.join(here, script)],
                       check=True)


def _add_byline(path):
    """Visible byline + author box (Pepe approved Dec 12, 2026).

    Delegates to tools/add-byline.py so the markup lives in one place.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "add_byline", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   "add-byline.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    print("byline: %s" % mod.process(path))


def _add_related(path):
    """'Keep learning' related-lessons block (Dec 12, 2026).

    Delegates to tools/add-related-lessons.py so the markup and the
    same-topic-first selection live in one place.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "add_related_lessons",
        os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "add-related-lessons.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    print("related: %s" % mod.process(path))


def _add_seo_links(path):
    """SEO pilot (Dec 27, 2026): 'Where this appears in the news'
    module via tools/seo-internal-links.py lesson mode."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "seo_internal_links",
        os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "seo-internal-links.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    print("seo-links: %s" % mod.lesson_mode(path))


def _add_breadcrumbs(path):
    """BreadcrumbList JSON-LD (Pepe approved Dec 12, 2026).

    Delegates to tools/add-breadcrumbs.py so the markup lives in one
    place.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "add_breadcrumbs",
        os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "add-breadcrumbs.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    print("breadcrumbs: %s" % mod.process(path))


def main():
    if len(sys.argv) == 2 and sys.argv[1] == "--reindex":
        registry = load_registry()
        assert registry, "registry is empty"
        html = build_index(registry)
        with open(os.path.join(LEARN_DIR, "index.html"), "w",
                  encoding="utf-8") as f:
            f.write(html)
        print("rebuilt learn/index.html from %d lessons" % len(registry))
        regen_sitemap_feed()
        return 0
    if len(sys.argv) != 2:
        print("usage: build-lesson.py <lesson-json> | --reindex",
              file=sys.stderr)
        return 2
    lesson = json.load(open(sys.argv[1], encoding="utf-8"))
    os.makedirs(LEARN_DIR, exist_ok=True)
    html = build_lesson(lesson)
    out = os.path.join(LEARN_DIR, lesson["slug"] + ".html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    _add_byline(out)
    _add_related(out)
    _add_breadcrumbs(out)
    registry = load_registry()
    entry = {"date": lesson["date"], "date_long": lesson["date_long"],
             "slug": lesson["slug"], "title": lesson["title"],
             "deck_short": lesson["deck_short"],
             "read_time": lesson["read_time"], "hero": lesson.get("hero"),
             "topic": lesson.get("topic"),
             # Key terms ride in the registry so build-glossary.py can
             # merge every lesson's terms into the Glossary (Pepe,
             # Dec 21, 2026). Store = tools/lessons.json "terms" field.
             "terms": lesson.get("terms") or []}
    registry = [e for e in registry if e["slug"] != lesson["slug"]]
    registry.insert(0, entry)
    registry.sort(key=lambda e: e["date"], reverse=True)
    save_registry(registry)
    _add_seo_links(out)
    idx = build_index(registry)
    with open(os.path.join(LEARN_DIR, "index.html"), "w",
              encoding="utf-8") as f:
        f.write(idx)
    print("built learn/%s.html (%d chars); index rebuilt from %d lessons"
          % (lesson["slug"], len(html), len(registry)))
    regen_sitemap_feed()
    return 0


if __name__ == "__main__":
    sys.exit(main())
