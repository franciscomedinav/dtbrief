#!/usr/bin/env python3
"""Build dtbrief.com/paths/ (two-card hub) and
dtbrief.com/paths/agentic-ai/ (16-week path).

Dec 29, 2026 (Pepe): python-paths-organized preview made live —
/paths/ is now the two-card hub (Python for AI vs 16-week Agentic
AI), the 16-week page moved to /paths/agentic-ai/ with its approved
paths-organized layout unchanged; week URLs stay /paths/week-N/.
Python page: tools/build-python-ai.py (imports PP_CSS/shell_page
here). Honest progress: Week 1 of 16, restarting January; update
PROGRESS/notes only as Pepe reports study progress.
Standalone: python3 tools/build-paths.py
"""
import glob
import html as html_mod
import json
import os
import re

BASE = os.path.expanduser("~/workspace/dtbrief-blog")
OUT_DIR = os.path.join(BASE, "paths")
GENERIC_OG = "https://dtbrief.com/assets/og-card-1200x630.png"
PROGRESS = {"week": 1, "of": 16}

PHASES = [
    ("Cloud foundations", (1, 4),
     "Understand the cloud, know the core services, secure the account, "
     "deploy something live."),
    ("GenAI fundamentals", (5, 7),
     "Understand how the models work, call them from code, and ground "
     "them in your own documents."),
    ("Agentic core", (8, 12),
     "Build agents that use tools, stay grounded, work together "
     "&mdash; and prove the skills travel between frameworks."),
    ("Production", (13, 14),
     "Make it safe, ship it, measure it, and know what each run costs."),
    ("Consultant", (15, 16),
     "Turn sixteen weeks of built things into work a client can say "
     "yes to."),
]

# (title, you'll-make) exactly as approved preview.
WEEKS = {
    1: ("Cloud Concepts",
        "an explanation of the cloud and its building blocks, without notes"),
    2: ("Core Services",
        "one clear sentence for each core service &mdash; what it is and "
        "when you&rsquo;d use it"),
    3: ("Identity, Security, Billing",
        "a safe, guarded account with a billing alert watching the spend"),
    4: ("Deploy Something",
        "a live deployed link, plus a write-up of how it got there"),
    5: ("How GenAI Works",
        "a plain-English explainer of what GenAI can and cannot do"),
    6: ("Prompting and APIs",
        "your first API calls, and a set of reusable prompting patterns"),
    7: ("Embeddings and RAG",
        "a Q&amp;A system over your own documents, answering with sources"),
    8: ("Agents Course, Units 1&ndash;2",
        "the agent fundamentals, with Project 1 underway"),
    9: ("Tool-Using Single Agent",
        "an agent that calls a tool and uses the result, documented in a "
        "GitHub README"),
    10: ("RAG Agent",
         "a grounded agent, checked against 10 test questions"),
    11: ("Multi-Agent Workflow + Tiny MCP Server",
         "an orchestrated multi-agent workflow with a human in the loop"),
    12: ("Same Agent, Second Framework",
         "the same agent rebuilt in a second framework &mdash; proof "
         "you&rsquo;re not locked to one vendor"),
    13: ("Security Audit (OWASP) + Cloud Agent Platforms",
         "audit fixes committed and an agent deployed on a cloud platform"),
    14: ("Evaluation Set + Cost Note",
         "a scored test set and a cost-per-run note you can quote"),
    15: ("Portfolio + Two Niche Demos",
         "a portfolio of the path&rsquo;s projects and two demos aimed "
         "at a niche"),
    16: ("One-Page Pilot Offer",
         "a one-page pilot offer, and a summary of the whole path"),
}
EXTRA_LINKS = {
    1: [("Video &middot; Ep. 1", "https://youtu.be/m-LMvVGS-IA")],
    5: [("AI Inference, explained",
         "../../learn/2026-12-04-ai-inference-explained.html")],
    8: [("AI Agents, explained",
         "../../learn/2026-11-10-ai-agents-explained.html")],
}

PATHS_CSS = """
      /* Learning Paths — paths-organized preview exactly (Dec 29, 2026).
         Content 1080px; preview tokens mapped to site theme toggle. */
      .wrap:has(> article.paths2-page) { max-width: 1120px; padding: 0 20px; }
      article.paths2-page { max-width: 1080px; padding: 28px 0 64px;
        --p-panel:#101830; --p-panel2:#0d1428; --p-ink:#edf1f8;
        --p-muted:#a7b2c8; --p-line:#263256; --p-signal:#00c2ff;
        --p-signal-soft:#0b2a3d; --p-volt:#ffc800; --p-volt-soft:#332a05;
        --p-coral:#ff7a5c; --p-coral-soft:#3a1a12;
        --p-shadow:0 18px 44px rgba(0,0,0,.38); --p-on-signal:#04121d;
        font-family:"IBM Plex Sans",sans-serif; font-size:16.5px;
        line-height:1.55; color:var(--p-ink); }
      :root[data-theme="light"] article.paths2-page {
        --p-panel:#ffffff; --p-panel2:#eef2f7; --p-ink:#1d1d1f;
        --p-muted:#5f6672; --p-line:#d9dee7; --p-signal:#0077b6;
        --p-signal-soft:#e3f2fb; --p-volt:#9a7400; --p-volt-soft:#fdf3d3;
        --p-coral:#d63c1e; --p-coral-soft:#fdeae5;
        --p-shadow:0 14px 38px rgba(20,30,55,.09); --p-on-signal:#ffffff; }
      .paths2-page *, .paths2-page *::before, .paths2-page *::after { box-sizing:border-box; }
      .paths2-page h1,.paths2-page h2,.paths2-page h3,.paths2-page h4 { font-family:"Sora",sans-serif; color:var(--p-ink); text-transform:none; letter-spacing:normal; }
      .paths2-page p { color:var(--p-muted); }
      .paths2-page a { color:var(--p-signal); }
      .p2-hero { display:grid; grid-template-columns:1.55fr 1fr; gap:22px; align-items:stretch; }
      .paths2-page .p2-kicker { font-family:"IBM Plex Mono",monospace; font-size:12.5px; letter-spacing:.14em; text-transform:uppercase; color:var(--p-signal); margin:0 0 10px; }
      .p2-hero h1 { font-size:clamp(34px,5.4vw,54px); font-weight:800; line-height:1.05; letter-spacing:-.02em; margin:0 0 14px; }
      .p2-hero h1 .accent { color:var(--p-signal); }
      .p2-intro { font-size:18.5px; max-width:36em; margin:0 0 22px; }
      .p2-intro strong,.p2-progress-note strong,.p2-note strong { color:var(--p-ink); font-weight:600; }
      .p2-ctas { display:flex; flex-wrap:wrap; gap:12px; margin-bottom:24px; }
      .p2-btn { display:inline-flex; align-items:center; min-height:48px; padding:12px 22px; border-radius:999px; font-family:"Sora",sans-serif; font-weight:700; font-size:15.5px; text-decoration:none; transition:transform .15s ease; }
      .p2-btn:hover { transform:translateY(-1px); }
      .p2-btn.primary { background:var(--p-signal); color:var(--p-on-signal); }
      .p2-btn.ghost { border:1.5px solid var(--p-line); color:var(--p-ink); background:var(--p-panel); }
      .p2-glance { display:grid; grid-template-columns:repeat(4,1fr); gap:10px; }
      .p2-glance div { background:var(--p-panel); border:1px solid var(--p-line); border-radius:14px; padding:13px 15px; }
      .p2-glance b { display:block; font-family:"Sora",sans-serif; font-size:19px; color:var(--p-ink); }
      .p2-glance span { display:block; font-size:13px; line-height:1.35; color:var(--p-muted); margin-top:2px; }
      .p2-progress { background:var(--p-panel); border:1px solid var(--p-line); border-radius:18px; padding:22px; box-shadow:var(--p-shadow); display:flex; flex-direction:column; }
      .p2-progress h2 { font-size:18px; margin:0 0 4px; }
      .p2-progress-sub { font-size:14.5px; margin:0 0 18px; }
      .paths2-page .p2-here { font-family:"IBM Plex Mono",monospace; font-size:12px; color:var(--p-volt); margin:0 0 6px; }
      .p2-segs { display:flex; gap:4px; margin-bottom:8px; }
      .p2-seg { height:12px; border-radius:6px; background:var(--p-panel2); border:1px solid var(--p-line); overflow:hidden; }
      .p2-seg i { display:block; height:100%; width:0; background:var(--p-signal); }
      .p2-seg.current i { width:26%; }
      .p2-seg-labels { display:flex; gap:4px; font-family:"IBM Plex Mono",monospace; font-size:11px; color:var(--p-muted); text-align:center; }
      .p2-seg-labels span b { display:block; color:var(--p-ink); font-weight:600; font-size:11.5px; }
      .p2-progress-note { font-size:14.5px; margin:16px 0 0; }
      .p2-following { margin-top:auto; padding-top:16px; }
      .p2-following div { background:var(--p-signal-soft); border-radius:12px; padding:13px 15px; font-size:14.5px; color:var(--p-muted); }
      .p2-following b { color:var(--p-ink); }
      .p2-downloads { margin-top:22px; background:var(--p-panel); border:1px solid var(--p-line); border-radius:18px; padding:6px 22px; }
      .p2-dl-row { display:flex; align-items:center; flex-wrap:wrap; gap:16px; padding:15px 0; border-bottom:1px solid var(--p-line); }
      .p2-dl-row:last-child { border-bottom:0; }
      .p2-tag { font-family:"IBM Plex Mono",monospace; font-size:11.5px; letter-spacing:.1em; text-transform:uppercase; color:var(--p-signal); background:var(--p-signal-soft); padding:4px 10px; border-radius:999px; white-space:nowrap; }
      .p2-dl-row p { flex:1; min-width:220px; margin:0; }
      .p2-dl-row p b { display:block; font-family:"Sora",sans-serif; font-weight:600; color:var(--p-ink); }
      .p2-dl-row p span { display:block; font-size:14.5px; color:var(--p-muted); }
      .p2-dl-link,.p2-week-links a,.p2-episode a { font-weight:600; text-decoration:none; }
      .p2-dl-link { display:inline-flex; align-items:center; min-height:40px; padding:6px 4px; white-space:nowrap; }
      .p2-dl-link:hover,.p2-week-links a:hover,.p2-episode a:hover { text-decoration:underline; }
      .p2-section-head { display:flex; align-items:flex-end; justify-content:space-between; flex-wrap:wrap; gap:16px; margin:44px 0 6px; }
      .p2-section-head h2 { font-size:clamp(25px,3.6vw,33px); letter-spacing:-.015em; margin:0; }
      .p2-section-head p { margin:4px 0 0; }
      .p2-expand { display:flex; gap:8px; }
      .p2-expand button { min-height:40px; padding:8px 16px; border-radius:999px; border:1.5px solid var(--p-line); background:var(--p-panel); color:var(--p-ink); font:600 14px "IBM Plex Sans",sans-serif; cursor:pointer; }
      .p2-expand button:hover { border-color:var(--p-signal); color:var(--p-signal); }
      .p2-time-note { font-size:14px; margin:10px 0 18px; }
      .p2-phase { background:var(--p-panel); border:1px solid var(--p-line); border-radius:18px; margin-bottom:14px; overflow:hidden; }
      .p2-phase[open] { box-shadow:var(--p-shadow); }
      .p2-phase summary { list-style:none; cursor:pointer; padding:20px 22px; display:grid; grid-template-columns:auto 1fr auto; gap:16px; align-items:center; min-height:44px; }
      .p2-phase summary::-webkit-details-marker { display:none; }
      .p2-phase-num { width:52px; height:52px; border-radius:15px; display:grid; place-items:center; font-family:"Sora",sans-serif; font-weight:800; font-size:22px; background:var(--p-panel2); border:1px solid var(--p-line); color:var(--p-muted); }
      .p2-phase.current .p2-phase-num { background:var(--p-volt-soft); border-color:var(--p-volt); color:var(--p-volt); }
      .p2-phase h3 { font-size:20px; line-height:1.25; margin:0; }
      .p2-goal { font-size:14.5px; margin:3px 0 0; }
      .p2-phase-meta { text-align:right; }
      .p2-phase-meta .weeks { display:block; font-family:"IBM Plex Mono",monospace; font-size:12.5px; text-transform:uppercase; color:var(--p-muted); }
      .p2-state { font-size:13px; font-weight:600; color:var(--p-muted); }
      .p2-phase.current .p2-state { color:var(--p-volt); }
      .p2-chev { display:inline-block; font-size:18px; color:var(--p-muted); transition:transform .2s ease; }
      .p2-phase[open] .p2-chev { transform:rotate(180deg); }
      .p2-weeks-list { border-top:1px solid var(--p-line); }
      .p2-week { display:grid; grid-template-columns:118px 1fr 168px; gap:18px; padding:18px 22px; border-bottom:1px solid var(--p-line); }
      .p2-week:last-child { border-bottom:0; }
      .p2-week-label { font-family:"IBM Plex Mono",monospace; font-size:13px; color:var(--p-muted); padding-top:3px; }
      .p2-week-label b { display:block; font-family:"Sora",sans-serif; font-size:16px; color:var(--p-ink); }
      .p2-week h4 { font-size:17px; line-height:1.3; margin:0 0 5px; }
      .p2-make { font-size:15px; margin:0; }
      .p2-make b { color:var(--p-ink); font-weight:600; }
      .p2-week-side { font-size:13.5px; color:var(--p-muted); }
      .p2-status { display:inline-block; font-family:"IBM Plex Mono",monospace; font-size:11.5px; font-weight:600; letter-spacing:.04em; padding:4px 10px; border-radius:999px; background:var(--p-panel2); border:1px solid var(--p-line); color:var(--p-muted); margin-bottom:7px; }
      .p2-status.now { background:var(--p-volt-soft); border-color:var(--p-volt); color:var(--p-volt); }
      .p2-time { display:block; margin-bottom:9px; }
      .p2-week-links { display:flex; flex-wrap:wrap; gap:4px 14px; }
      .p2-week-links a { display:inline-flex; align-items:center; min-height:36px; }
      .p2-bottom { display:grid; grid-template-columns:1fr 1fr; gap:22px; margin-top:44px; }
      .p2-card { background:var(--p-panel); border:1px solid var(--p-line); border-radius:18px; padding:22px; }
      .p2-card h2 { font-size:20px; margin:0 0 14px; }
      .p2-episode { display:flex; gap:15px; align-items:flex-start; }
      .p2-play { flex:none; width:52px; height:52px; border-radius:50%; background:var(--p-coral-soft); color:var(--p-coral) !important; font-size:19px; display:grid; place-items:center; text-decoration:none !important; }
      .p2-episode h3 { font-size:16.5px; margin:2px 0 3px; }
      .p2-episode p { font-size:14.5px; margin:0; }
      .p2-episode p + p { margin-top:8px; }
      .p2-note { font-size:15px; margin:0 0 12px; }
      .p2-note:last-child { margin-bottom:0; }
      @media (max-width:860px) {
        .p2-hero,.p2-bottom { grid-template-columns:1fr; }
        .p2-glance { grid-template-columns:repeat(2,1fr); }
      }
      @media (max-width:640px) {
        .wrap:has(> article.paths2-page) { padding:0 14px; }
        article.paths2-page { padding:20px 0 52px; }
        .p2-downloads { padding:2px 16px; }
        .p2-phase summary { padding:16px; gap:12px; }
        .p2-phase-num { width:44px; height:44px; font-size:19px; border-radius:12px; }
        .p2-phase h3 { font-size:17.5px; }
        .p2-phase-meta .weeks { display:none; }
        .p2-week { grid-template-columns:1fr; gap:8px; padding:16px; }
        .p2-week-label b { display:inline; font-size:14px; margin-right:8px; }
        .p2-week-side { display:flex; flex-wrap:wrap; align-items:center; gap:6px 14px; }
        .p2-status,.p2-time { margin-bottom:0; }
      }
      @media (prefers-reduced-motion:reduce) {
        .p2-btn,.p2-chev { transition:none; }
      }
"""

PATHS_JS = """<script>(function(){function setAll(open){document.querySelectorAll('.p2-phase').forEach(function(d){d.open=open;});}var e=document.getElementById('p2-expand-all'),c=document.getElementById('p2-collapse-all');if(e)e.addEventListener('click',function(){setAll(true);});if(c)c.addEventListener('click',function(){setAll(false);});})();</script>"""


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


def phase_of(week):
    for i, (_, (lo, hi), _) in enumerate(PHASES, 1):
        if lo <= week <= hi:
            return i
    raise ValueError(week)


def article_html():
    cur_phase = phase_of(PROGRESS["week"])
    a = ['      <article class="paths2-page">',
         '        <div class="p2-hero">',
         '          <div>',
         '            <p class="p2-kicker">Learning Paths &middot; '
         'Daily Tech Briefing</p>',
         '            <h1>Learning Agentic AI, '
         '<span class="accent">in public.</span></h1>',
         '            <p class="p2-intro">I&rsquo;m '
         '<strong>Francisco Medina</strong>, editor of the Daily Tech '
         'Briefing. This is my 16-week path from cloud foundations to '
         'working as a <strong>cloud consultant in agentic AI</strong> '
         '&mdash; every week ends with something built, not just '
         'studied.</p>',
         '            <div class="p2-ctas">'
         '<a class="p2-btn primary" href="../week-1/">'
         'Start Week 1 &rarr;</a>'
         '<a class="p2-btn ghost" '
         'href="../../plans/agentic-ai-cloud-consultant.pdf">'
         'Download the plan</a></div>',
         '            <div class="p2-glance">']
    for b, s in [("16 weeks", "Five phases, week by week"),
                 ("1&ndash;1.5 hrs/day", "About 7&ndash;10 hours a week"),
                 ("Free", "Plan, lessons and videos"),
                 ("AWS first", "Cloud before agents")]:
        a.append('              <div><b>%s</b><span>%s</span></div>' % (b, s))
    a += ['            </div>',
          '          </div>',
          '          <aside class="p2-progress" '
          'aria-label="Francisco\'s progress">',
          '            <h2>Where I am</h2>',
          '            <p class="p2-progress-sub">Francisco&rsquo;s '
          'progress on this path &mdash; updated as I report it.</p>',
          '            <p class="p2-here">&#9660; WEEK %d OF %d '
          '&middot; RESTARTING IN JANUARY</p>'
          % (PROGRESS["week"], PROGRESS["of"]),
          '            <div class="p2-segs" role="img" '
          'aria-label="Progress bar: at Week %d of %d, in Phase %d of 5. '
          'No weeks marked done yet.">'
          % (PROGRESS["week"], PROGRESS["of"], cur_phase)]
    for i, (_, (lo, hi), _) in enumerate(PHASES, 1):
        a.append('              <span class="p2-seg%s" '
                 'style="flex:%d"><i></i></span>'
                 % (" current" if i == cur_phase else "", hi - lo + 1))
    a.append('            </div>')
    a.append('            <div class="p2-seg-labels">')
    for i, (_, (lo, hi), _) in enumerate(PHASES, 1):
        a.append('              <span style="flex:%d"><b>Ph. %d</b>'
                 'Wks %d&ndash;%d</span>' % (hi - lo + 1, i, lo, hi))
    a += ['            </div>',
          '            <p class="p2-progress-note"><strong>Honest '
          'status:</strong> Episode 1 went out November 19, and '
          'I&rsquo;m still at Week 1. January is a preparation month '
          '&mdash; I restart Week 1 then. No weeks are marked done '
          'yet.</p>',
          '            <div class="p2-following"><div><b>Following '
          'along?</b> Go at your own pace. The weeks below are the '
          'full course &mdash; they don&rsquo;t wait for my '
          'episodes.</div></div>',
          '          </aside>',
          '        </div>',
          '',
          '        <div class="p2-downloads">']
    for tag, title, sub, label, href in [
            ("PDF", "The plan",
             "The full 16-week plan &mdash; phases, weekly goals and "
             "projects.", "Download &darr;",
             "../../plans/agentic-ai-cloud-consultant.pdf"),
            ("PDF", "Study guide",
             "The companion guide for working through each week.",
             "Download &darr;",
             "../../plans/agentic-ai-cloud-consultant-study-guide.pdf"),
            ("Web", "Plan page",
             "Read the same plan in your browser, no download needed.",
             "Read &rarr;", "../../plans/agentic-ai-cloud-consultant.html")]:
        a.append('          <div class="p2-dl-row">'
                 '<span class="p2-tag">%s</span>'
                 '<p><b>%s</b><span>%s</span></p>'
                 '<a class="p2-dl-link" href="%s">%s</a></div>'
                 % (tag, title, sub, href, label))
    a += ['        </div>',
          '',
          '        <div class="p2-section-head">',
          '          <div><h2>The five phases</h2>'
          '<p>Open a phase to see what each week produces.</p></div>',
          '          <div class="p2-expand">'
          '<button type="button" id="p2-expand-all">Expand all</button>'
          '<button type="button" id="p2-collapse-all">Collapse</button>'
          '</div>',
          '        </div>',
          '        <p class="p2-time-note">Time is the plan&rsquo;s '
          'pace &mdash; about 7&ndash;10 hours a week at '
          '1&ndash;1.5 hours a day &mdash; not a measured average. '
          'Status is Francisco&rsquo;s; yours is your own.</p>']
    for i, (name, (lo, hi), goal) in enumerate(PHASES, 1):
        cur = i == cur_phase
        a += ['        <details class="p2-phase%s"%s>'
              % (" current" if cur else "", " open" if cur else ""),
              '          <summary>',
              '            <span class="p2-phase-num">%d</span>' % i,
              '            <span><h3>Phase %d &middot; %s</h3>'
              '<p class="p2-goal">%s</p></span>' % (i, name, goal),
              '            <span class="p2-phase-meta">'
              '<span class="weeks">Weeks %d&ndash;%d</span>'
              '<span class="p2-state">%s</span> '
              '<span class="p2-chev" aria-hidden="true">&#9662;</span>'
              '</span>' % (lo, hi, "You are here" if cur
                           else "Not started"),
              '          </summary>',
              '          <div class="p2-weeks-list">']
        for n in range(lo, hi + 1):
            title, make = WEEKS[n]
            now = n == PROGRESS["week"]
            links = [('Lesson plan', '../week-%d/' % n)] + \
                EXTRA_LINKS.get(n, [])
            link_html = "".join(
                '<a href="%s"%s>%s</a>'
                % (href, ' target="_blank" rel="noopener"'
                   if href.startswith("http") else "", label)
                for label, href in links)
            a += ['            <article class="p2-week">',
                  '              <div class="p2-week-label">'
                  '<b>Week %d</b>of 16</div>' % n,
                  '              <div><h4>%s</h4>'
                  '<p class="p2-make"><b>You&rsquo;ll make:</b> %s.</p>'
                  '</div>' % (title, make),
                  '              <div class="p2-week-side">'
                  '<span class="p2-status%s">%s</span>'
                  '<span class="p2-time">About 7&ndash;10 hrs '
                  '&middot; plan pace</span>'
                  '<span class="p2-week-links">%s</span></div>'
                  % (" now" if now else "",
                     "Current &middot; restarting Jan" if now
                     else "Not started", link_html),
                  '            </article>']
        a += ['          </div>', '        </details>']
    a += ['',
          '        <div class="p2-bottom">',
          '          <section class="p2-card">',
          '            <h2>Episodes</h2>',
          '            <div class="p2-episode">',
          '              <a class="p2-play" '
          'href="https://youtu.be/m-LMvVGS-IA" target="_blank" '
          'rel="noopener" aria-label="Watch Episode 1 on YouTube">'
          '&#9654;</a>',
          '              <div><h3>Episode 1 &mdash; the path '
          'begins</h3>',
          '              <p>November 19, 2026 &middot; 7:56 &middot; '
          '<a href="https://youtu.be/m-LMvVGS-IA" target="_blank" '
          'rel="noopener">Watch on YouTube &rarr;</a></p>',
          '              <p>The first episode of learning agentic AI '
          'in public. New episodes follow as the weeks get done '
          '&mdash; not before.</p></div>',
          '            </div>',
          '          </section>',
          '          <section class="p2-card">',
          '            <h2>Progress notes</h2>',
          '            <p class="p2-note"><strong>December 29, 2026 '
          '&mdash; still Week 1.</strong> The plan is published and '
          'Episode 1 is out, but the studying hasn&rsquo;t moved past '
          'Week 1 yet. I&rsquo;d rather say that plainly than let the '
          'page imply progress that hasn&rsquo;t happened.</p>',
          '            <p class="p2-note"><strong>January is '
          'preparation month.</strong> I restart Week 1 in January and '
          'build the knowledge base first; consulting work starts when '
          'I&rsquo;m actually ready, not on a date I picked for the '
          'page.</p>',
          '            <p class="p2-note">This section gets a new '
          'note each time a week is finished &mdash; with the thing '
          'that week produced linked right here.</p>',
          '          </section>',
          '        </div>',
          '        ' + PATHS_JS,
          '      </article>']
    return "\n".join(a)



PP_CSS = """
      /* Paths hub + Python for AI — python-paths-organized preview
         exactly (Pepe approved Dec 29, 2026), scoped to .pp-page
         inside the live shell. Content 1080px (wrap 1120, 20px pad),
         matching the live Learning Paths page width. */
      .wrap:has(> article.pp-page) { max-width: 1120px; padding: 0 20px; }
      article.pp-page { max-width: 1080px; margin: 0 auto; padding: 0 0 72px;
        --pp-bg:#0A0F1E; --pp-panel:#101830; --pp-panel2:#0D1428;
        --pp-line:#22305A; --pp-ink:#EDF1F8; --pp-muted:#9FB0D0;
        --pp-faint:#6E80A6; --pp-signal:#00C2FF; --pp-volt:#FFC800;
        --pp-coral:#FF5A3C; --pp-green:#2ED573; --pp-chip:#16224A;
        --pp-code:#070C1A; --pp-shadow:0 18px 50px rgba(0,0,0,.45);
        font-family:"IBM Plex Sans",system-ui,sans-serif; line-height:1.55;
        color:var(--pp-ink); }
      :root[data-theme="light"] article.pp-page {
        --pp-bg:#F5F5F7; --pp-panel:#FFFFFF; --pp-panel2:#FBFBFD;
        --pp-line:#D2D2D7; --pp-ink:#1D1D1F; --pp-muted:#515154;
        --pp-faint:#86868B; --pp-signal:#0071E3; --pp-volt:#B25E00;
        --pp-coral:#D93A22; --pp-green:#0B7A3E; --pp-chip:#EAF2FE;
        --pp-code:#1D1D1F; --pp-shadow:0 14px 40px rgba(0,0,0,.10); }
      .pp-page *, .pp-page *::before, .pp-page *::after { box-sizing:border-box; }
      .pp-page h1, .pp-page h2, .pp-page h3 { font-family:Sora,sans-serif; line-height:1.15; margin:0; color:var(--pp-ink); text-transform:none; letter-spacing:normal; }
      .pp-page a { color:var(--pp-signal); }
      .pp-page .deck, .pp-page .hero p { font-style:normal; }
      .pp-page button { font:inherit; cursor:pointer; min-height:2.25rem; }
      .pp-page .pp-credit { margin-top:52px; border-top:1px solid var(--pp-line); padding-top:22px; color:var(--pp-faint); font-size:.9rem; }
      .pp-page .pp-credit a { color:var(--pp-muted); }
      .pp-page .hero { padding:44px 0 8px;text-align:center }
      .pp-page .kicker { font-family:"IBM Plex Mono",monospace;font-size:.78rem;letter-spacing:.14em;text-transform:uppercase;color:var(--pp-signal);font-weight:600 }
      .pp-page .hero h1 { font-size:clamp(2rem,5.4vw,3.2rem);font-weight:800;margin:12px auto 14px;max-width:760px }
      .pp-page .hero p { color:var(--pp-muted);font-size:1.08rem;max-width:640px;margin:0 auto }
      .pp-page .cards { display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-top:38px }
@media(max-width:760px){
      .pp-page .cards { grid-template-columns:1fr }
}
      .pp-page .card { background:var(--pp-panel);border:1px solid var(--pp-line);border-radius:20px;padding:28px;display:flex;flex-direction:column;box-shadow:var(--pp-shadow) }
      .pp-page .card .label { font-family:"IBM Plex Mono",monospace;font-size:.74rem;letter-spacing:.12em;text-transform:uppercase;color:var(--pp-volt);font-weight:600 }
      .pp-page .card h2 { font-size:1.65rem;margin:10px 0 10px }
      .pp-page .card .who { color:var(--pp-muted);margin:0 0 18px }
      .pp-page .card .who strong { color:var(--pp-ink) }
      .pp-page .facts { display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:0 0 18px }
      .pp-page .fact { background:var(--pp-panel2);border:1px solid var(--pp-line);border-radius:12px;padding:11px 13px }
      .pp-page .fact b { display:block;font-family:Sora,sans-serif;font-size:1.02rem }
      .pp-page .fact span { color:var(--pp-faint);font-size:.8rem }
      .pp-page .status { border-top:1px dashed var(--pp-line);padding-top:14px;color:var(--pp-muted);font-size:.93rem;margin-bottom:20px }
      .pp-page .status b { color:var(--pp-ink) }
      .pp-page .dot { display:inline-block;width:9px;height:9px;border-radius:50%;background:var(--pp-green);margin-right:7px }
      .pp-page .dot.soon { background:var(--pp-volt) }
      .pp-page .cta { margin-top:auto;display:inline-flex;align-items:center;justify-content:center;gap:8px;background:var(--pp-signal);color:#04121C;font-weight:700;text-decoration:none;border:0;border-radius:12px;padding:13px 20px;font-size:1rem }
      :root[data-theme="light"] .pp-page .cta { color:#fff }
      .pp-page .cta:hover { filter:brightness(1.08) }
      .pp-page .pacenote { margin-top:26px;background:var(--pp-panel);border:1px solid var(--pp-line);border-radius:16px;padding:20px 24px;color:var(--pp-muted) }
      .pp-page .pacenote b { color:var(--pp-ink) }
      .pp-page .pyhero { padding:44px 0 6px }
      .pp-page .pyhero h1 { font-size:clamp(2rem,5.4vw,3.1rem);font-weight:800;margin:12px 0 14px;max-width:820px }
      .pp-page .deck { color:var(--pp-muted);font-size:1.12rem;max-width:680px;margin:0 }
      .pp-page .chips { display:flex;gap:8px;flex-wrap:wrap;margin-top:20px }
      .pp-page .chip { background:var(--pp-chip);border:1px solid var(--pp-line);color:var(--pp-ink);border-radius:999px;padding:6px 13px;font-size:.85rem;font-weight:500 }
      .pp-page .chip.jan { border-color:var(--pp-volt);color:var(--pp-volt);font-weight:600 }
      .pp-page .finish { margin-top:24px;border:1px solid var(--pp-volt);border-radius:16px;padding:18px 22px;background:color-mix(in srgb,var(--pp-volt) 8%,var(--pp-panel)) }
      .pp-page .finish .fl { font-family:"IBM Plex Mono",monospace;font-size:.74rem;letter-spacing:.12em;text-transform:uppercase;color:var(--pp-volt);font-weight:600 }
      .pp-page .finish p { margin:6px 0 0;color:var(--pp-muted) }
      .pp-page .finish b { color:var(--pp-ink);font-family:Sora,sans-serif }
      .pp-page .glance { display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:26px }
@media(max-width:760px){
      .pp-page .glance { grid-template-columns:1fr 1fr }
}
      .pp-page .glance .fact { padding:15px }
      .pp-page .glance .fact b { font-size:1.25rem }
      .pp-page .maphead { display:flex;align-items:baseline;justify-content:space-between;gap:14px;flex-wrap:wrap;margin:40px 0 6px }
      .pp-page .maphead h2 { font-size:1.45rem }
      .pp-page .maphead p { color:var(--pp-faint);margin:0;font-size:.9rem }
      .pp-page .map { display:flex;align-items:stretch;gap:0;margin-top:16px }
      .pp-page .node { flex:1;background:none;border:0;color:var(--pp-ink);padding:0 2px;text-align:center;position:relative }
      .pp-page .node .ball { width:46px;height:46px;margin:0 auto;border-radius:50%;border:2px solid var(--pp-line);background:var(--pp-panel);display:flex;align-items:center;justify-content:center;font-family:Sora,sans-serif;font-weight:700;font-size:1.05rem;position:relative;z-index:1;transition:transform .15s }
      .pp-page .node:hover .ball { transform:scale(1.1) }
      .pp-page .node.lit .ball { background:var(--pp-signal);border-color:var(--pp-signal);color:#04121C;box-shadow:0 0 18px color-mix(in srgb,var(--pp-signal) 55%,transparent) }
      :root[data-theme="light"] .pp-page .node.lit .ball { color:#fff }
      .pp-page .node.star .ball { border-color:var(--pp-volt);color:var(--pp-volt) }
      .pp-page .node::before { content:"";position:absolute;top:23px;left:-50%;width:100%;height:2px;background:var(--pp-line) }
      .pp-page .node:first-child::before { display:none }
      .pp-page .node.lit::before { background:var(--pp-signal) }
      .pp-page .node .nlabel { display:block;margin-top:9px;font-size:.76rem;color:var(--pp-muted);line-height:1.3;padding:0 2px }
      .pp-page .node .nstat { display:block;font-family:"IBM Plex Mono",monospace;font-size:.64rem;letter-spacing:.06em;text-transform:uppercase;color:var(--pp-faint);margin-top:3px }
      .pp-page .node.lit .nstat { color:var(--pp-green) }
@media(max-width:640px){
      .pp-page .node .nlabel { display:none }
      .pp-page .node .ball { width:38px;height:38px }
      .pp-page .node::before { top:19px }
}
      .pp-page .progress { margin-top:34px;background:var(--pp-panel);border:1px solid var(--pp-line);border-radius:16px;padding:20px 24px }
      .pp-page .progress h2 { font-size:1.15rem;margin-bottom:6px }
      .pp-page .progress p { color:var(--pp-muted);margin:0 0 14px }
      .pp-page .bar { height:12px;border-radius:999px;background:var(--pp-panel2);border:1px solid var(--pp-line);overflow:hidden;display:flex }
      .pp-page .bar i { display:block;height:100%;background:var(--pp-signal) }
      .pp-page .bar i.soon { background:repeating-linear-gradient(45deg,var(--pp-line) 0 8px,transparent 8px 16px) }
      .pp-page .barlabels { display:flex;justify-content:space-between;color:var(--pp-faint);font-size:.8rem;margin-top:8px;font-family:"IBM Plex Mono",monospace }
      .pp-page .overview { margin-top:30px }
      .pp-page .overview h2 { font-size:1.25rem;margin-bottom:12px }
      .pp-page .video { position:relative;aspect-ratio:16/9;background:#000;border-radius:16px;overflow:hidden;border:1px solid var(--pp-line) }
      .pp-page .video iframe { position:absolute;inset:0;width:100%;height:100%;border:0 }
      .pp-page .phaseshead { display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap;margin:44px 0 16px }
      .pp-page .phaseshead h2 { font-size:1.45rem }
      .pp-page .expandbtns button { border:1px solid var(--pp-line);background:var(--pp-panel);color:var(--pp-muted);border-radius:999px;padding:7px 14px;font-size:.85rem;margin-left:6px }
      .pp-page details.phase { background:var(--pp-panel);border:1px solid var(--pp-line);border-radius:18px;margin-bottom:14px;overflow:hidden }
      .pp-page details.phase[open] { border-color:color-mix(in srgb,var(--pp-signal) 55%,var(--pp-line)) }
      .pp-page details.phase>summary { list-style:none;cursor:pointer;padding:20px 24px;display:flex;gap:16px;align-items:flex-start }
      .pp-page details.phase>summary::-webkit-details-marker { display:none }
      .pp-page .pnum { flex:none;width:42px;height:42px;border-radius:50%;border:2px solid var(--pp-line);display:flex;align-items:center;justify-content:center;font-family:Sora,sans-serif;font-weight:700 }
      .pp-page .phase.lit .pnum { background:var(--pp-signal);border-color:var(--pp-signal);color:#04121C }
      :root[data-theme="light"] .pp-page .phase.lit .pnum { color:#fff }
      .pp-page .phead { flex:1;min-width:0 }
      .pp-page .phead h3 { font-size:1.22rem }
      .pp-page .phead h3 .star { color:var(--pp-volt);font-size:.85rem;font-family:"IBM Plex Mono",monospace;font-weight:600;white-space:nowrap }
      .pp-page .build { margin:7px 0 0;color:var(--pp-muted) }
      .pp-page .build b { color:var(--pp-ink) }
      .pp-page .pmeta { display:flex;gap:8px;flex-wrap:wrap;margin-top:11px }
      .pp-page .pill { font-family:"IBM Plex Mono",monospace;font-size:.74rem;border:1px solid var(--pp-line);border-radius:999px;padding:4px 10px;color:var(--pp-muted) }
      .pp-page .pill.live { color:var(--pp-green);border-color:var(--pp-green) }
      .pp-page .pill.soon { color:var(--pp-volt);border-color:var(--pp-volt) }
      .pp-page .chev { flex:none;color:var(--pp-faint);font-size:1.2rem;transition:transform .2s;margin-top:8px }
      .pp-page details.phase[open] .chev { transform:rotate(180deg) }
      .pp-page .pbody { padding:4px 24px 24px 82px }
@media(max-width:640px){
      .pp-page .pbody { padding-left:24px }
      .pp-page details.phase>summary { padding:18px }
}
      .pp-page .step { margin-top:22px }
      .pp-page .step h4 { font-family:"IBM Plex Mono",monospace;font-size:.76rem;letter-spacing:.12em;text-transform:uppercase;color:var(--pp-signal);margin:0 0 9px }
      .pp-page .step h4 .n { color:var(--pp-faint) }
      .pp-page .tools { color:var(--pp-muted);margin:0 }
      .pp-page .tools b { color:var(--pp-ink);font-weight:600 }
      .pp-page .coming { color:var(--pp-faint);border:1px dashed var(--pp-line);border-radius:12px;padding:14px 16px;margin:0 }
      .pp-page .reslist { list-style:none;margin:0;padding:0 }
      .pp-page .reslist li { padding:9px 0;border-bottom:1px solid var(--pp-line);display:flex;justify-content:space-between;gap:14px;flex-wrap:wrap }
      .pp-page .reslist li:last-child { border-bottom:0 }
      .pp-page .reslist a { font-weight:500;text-decoration:none }
      .pp-page .reslist a:hover { text-decoration:underline }
      .pp-page .reslist .rt { color:var(--pp-faint);font-size:.85rem;font-family:"IBM Plex Mono",monospace;white-space:nowrap }
      .pp-page details.cmds { border:1px solid var(--pp-line);border-radius:12px;background:var(--pp-panel2) }
      .pp-page details.cmds>summary { list-style:none;cursor:pointer;padding:12px 16px;font-weight:600;font-size:.93rem;display:flex;justify-content:space-between;align-items:center }
      .pp-page details.cmds>summary::-webkit-details-marker { display:none }
      .pp-page details.cmds>summary .chev { margin:0;font-size:1rem }
      .pp-page details.cmds[open]>summary .chev { transform:rotate(180deg) }
      .pp-page .cmdblock { padding:0 16px 16px }
      .pp-page .cmdlabel { font-family:"IBM Plex Mono",monospace;font-size:.74rem;color:var(--pp-faint);margin:12px 0 6px;text-transform:uppercase;letter-spacing:.08em }
      .pp-page .codewrap { position:relative }
      .pp-page pre { background:var(--pp-code);color:#D6E4FF;border-radius:10px;padding:14px 76px 14px 16px;margin:0;font-family:"IBM Plex Mono",monospace;font-size:.86rem;line-height:1.6;white-space:pre-wrap;word-break:break-all }
      .pp-page .copybtn { position:absolute;top:8px;right:8px;border:1px solid #33477E;background:#16224A;color:#D6E4FF;border-radius:8px;padding:6px 12px;font-size:.8rem;font-weight:600;min-height:2rem }
      .pp-page .copybtn:hover { background:#1E2F63 }
      .pp-page .capstone { margin-top:40px;border:1px solid var(--pp-volt);border-radius:20px;padding:30px;background:color-mix(in srgb,var(--pp-volt) 7%,var(--pp-panel));text-align:center }
      .pp-page .capstone .fl { font-family:"IBM Plex Mono",monospace;font-size:.76rem;letter-spacing:.14em;text-transform:uppercase;color:var(--pp-volt);font-weight:600 }
      .pp-page .capstone h2 { font-size:1.9rem;margin:10px 0 }
      .pp-page .capstone p { color:var(--pp-muted);max-width:560px;margin:0 auto }
"""

ASSET_TOKEN = "20261231-10"


def hub_article_html():
    """dtbrief.com/paths/ two-card hub — python-paths-organized
    preview exactly (Pepe approved Dec 29, 2026). Card CTAs go to the
    live pages: Python ../learn/python-ai/, 16-week path agentic-ai/
    (week URLs stay /paths/week-N/)."""
    return """      <article class="pp-page">
        <div class="hero">
          <p class="kicker">Learning in public</p>
          <h1>Two paths. Pick the one that fits where you&rsquo;re headed.</h1>
          <p>I&rsquo;m Francisco Medina, editor of the Daily Tech Briefing. Both paths are free, both are built around making things &mdash; they just start from different places.</p>
        </div>
        <div class="cards">
          <article class="card">
            <p class="label">Francisco&rsquo;s path &middot; Code</p>
            <h2>Python for AI</h2>
            <p class="who"><strong>Who it&rsquo;s for:</strong> you already use or run AI tools and want the Python underneath them. Learn by building, free resources only &mdash; no tutorial collecting.</p>
            <div class="facts">
              <div class="fact"><b>7 phases</b><span>one build per phase</span></div>
              <div class="fact"><b>~6&ndash;7 weeks</b><span>total, at plan pace*</span></div>
              <div class="fact"><b>Free</b><span>resources only</span></div>
              <div class="fact"><b>Finish line</b><span>&ldquo;Ask DTBrief&rdquo; capstone</span></div>
            </div>
            <p class="status"><span class="dot"></span><b>Where I am:</b> Phases 1&ndash;2 have lessons live. Phases 3&ndash;7 coming as I learn each phase.</p>
            <a class="cta" href="../learn/python-ai/">Start Python &rarr;</a>
          </article>
          <article class="card">
            <p class="label">Francisco&rsquo;s path &middot; Cloud</p>
            <h2>Learning Agentic AI, in Public</h2>
            <p class="who"><strong>Who it&rsquo;s for:</strong> you want to work as a cloud consultant in agentic AI. Cloud foundations first &mdash; AWS first &mdash; and every week ends with something built.</p>
            <div class="facts">
              <div class="fact"><b>16 weeks</b><span>5 phases</span></div>
              <div class="fact"><b>1&ndash;1.5 hrs/day</b><span>about 7&ndash;10 hrs/week</span></div>
              <div class="fact"><b>Free</b><span>AWS first</span></div>
              <div class="fact"><b>Finish line</b><span>working cloud consultant</span></div>
            </div>
            <p class="status"><span class="dot soon"></span><b>Where I am:</b> Week 1 of 16 &mdash; restarting in January. January is a preparation month.</p>
            <a class="cta" href="agentic-ai/">Start Week 1 &rarr;</a>
          </article>
        </div>
        <div class="pacenote">
          <b>My progress is not your pace.</b> The status on each card is where Francisco actually is. You don&rsquo;t have to wait for the next lesson or episode &mdash; follow either path at your own speed, and the lessons will catch up.
          <br><span style="font-size:.85rem;color:var(--pp-faint)">* Python total is the sum of the seven per-phase estimates (43&ndash;50 days), not a separate promise.</span>
        </div>
      </article>"""


def shell_page(prefix, active, css, title, desc, og_title, url,
               mast_strong, mast_sub, schema, article, guards):
    """Live site shell (nav + strips + footer + analytics + theme)
    around a section article, from the newest post template.
    prefix: '../' one level deep, '../../' two levels."""
    posts = sorted(glob.glob(os.path.join(BASE, "posts",
                                          "????-??-??-*.html")))
    assert posts, "no post template found"
    with open(posts[-1], encoding="utf-8") as f:
        h = f.read()
    h = load_topnav().apply_to_html(h, prefix, active)
    h = re.sub(r"[ ]*<!-- podcast-schema -->.*?<!-- /podcast-schema -->\n?",
               "", h, flags=re.S)
    h = re.sub(r"[ ]*<!-- breadcrumbs -->.*?<!-- /breadcrumbs -->\n?",
               "", h, flags=re.S)
    h = sub_once(h, r"    </style>", css + "    </style>", "page css")
    h = sub_once(h, r'<meta name="description" content="[^"]*" />',
                 '<meta name="description" content="%s" />' % desc,
                 "meta description")
    h = sub_once(h, r'<meta property="og:title" content="[^"]*" />',
                 '<meta property="og:title" content="%s" />' % og_title,
                 "og title")
    h = sub_once(h, r'<meta property="og:description" content="[^"]*" />',
                 '<meta property="og:description" content="%s" />' % desc,
                 "og description")
    h = sub_once(h, r'<meta property="og:url" content="[^"]*" />',
                 '<meta property="og:url" content="%s" />' % url, "og url")
    if re.search(r'[ ]*<link rel="canonical" href="[^"]*" />', h):
        h = re.sub(r'[ ]*<link rel="canonical" href="[^"]*" />',
                   '    <link rel="canonical" href="%s" />' % url,
                   h, count=1)
    else:
        h = sub_once(h, r'<meta property="og:url" content="[^"]*" />',
                     '<meta property="og:url" content="%s" />\n'
                     '    <link rel="canonical" href="%s" />' % (url, url),
                     "canonical insert")
    h = sub_once(h, r'<meta property="og:image" content="[^"]*" />',
                 '<meta property="og:image" content="%s" />' % GENERIC_OG,
                 "og image")
    h = sub_once(h, r'<meta name="twitter:image" content="[^"]*" />',
                 '<meta name="twitter:image" content="%s" />' % GENERIC_OG,
                 "twitter image")
    h = sub_once(h, r"<title>[^<]*</title>",
                 "<title>%s</title>" % title, "title")
    h = sub_once(h, r'<div class="sr-mast-date">.*?</div>',
                 '<div class="sr-mast-date"><strong>%s</strong>'
                 '<span>%s</span></div>' % (mast_strong, mast_sub),
                 "masthead meta")
    h = sub_once(
        h, r'\{"@context":"https://schema\.org".*?\}\n    </script>',
        json.dumps(schema, ensure_ascii=False) + "\n    </script>",
        "json-ld")
    h = sub_once(h, r"      <article>.*?</article>", article,
                 "page article")
    if prefix == "../../":
        # Template (and its footer) sits one level deep; fix
        # depth-relative links outside the article.
        head, sep, tail = h.partition("<!-- site-footer -->")
        assert sep, "site-footer marker not found"
        tail = tail.replace('href="../', 'href="../../')
        tail = tail.replace('src="../', 'src="../../')
        h = head + sep + tail
        h = h.replace('href="../favicon.svg"', 'href="../../favicon.svg"')
    # Footer Learn column: Python for AI + 60-Second AI Atlas after
    # Learning Paths (source template: tools/add-footer.py footer_html).
    foot_old = ('<a href="%spaths/">Learning Paths</a>'
                '<a href="%sevents/">' % (prefix, prefix))
    foot_new = ('<a href="%spaths/">Learning Paths</a>'
                '<a href="%slearn/python-ai/">Python for AI</a>'
                '<a href="%satlas/">60-Second AI Atlas</a>'
                '<a href="%sevents/">' % (prefix, prefix, prefix, prefix))
    assert foot_old in h, "footer Learn column anchor not found"
    h = h.replace(foot_old, foot_new, 1)
    # Never-fetched asset token (cache-trap rule).
    h = re.sub(r"(/assets/v3\.(?:css|js)\?v=)[0-9-]+",
               r"\g<1>" + ASSET_TOKEN, h)
    for needle in guards:
        assert needle in h, "missing element: %s" % needle
    assert "Current live page" not in h
    assert "PREVIEW" not in h
    return h


def build_hub():
    desc = ("Learning Paths &mdash; Francisco Medina learning in "
            "public: Python for AI (7 phases) and the free 16-week "
            "agentic AI path to cloud consultant. Two paths, free, "
            "built around making things.")
    schema = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "Learning Paths — Two Paths, in Public",
        "url": "https://dtbrief.com/paths/",
        "description": html_mod.unescape(desc),
        "author": {"@type": "Person", "name": "Francisco Medina",
                   "jobTitle": "Editor, Daily Tech Briefing",
                   "url": "https://dtbrief.com/newsroom/"},
    }
    return shell_page(
        "../", "paths", PP_CSS,
        "Learning Paths &mdash; Two Paths, in Public &mdash; "
        "Daily Tech Briefing", desc,
        "Learning Paths &mdash; Two Paths, in Public &mdash; "
        "Daily Tech Briefing",
        "https://dtbrief.com/paths/",
        "Learning Paths", "Two paths, in public", schema,
        hub_article_html(),
        ('class="pp-page"', "Two paths. Pick the one",
         "Start Python", "Start Week 1",
         'href="../learn/python-ai/"', 'href="agentic-ai/"',
         "My progress is not your pace",
         "Phases 1&ndash;2 have lessons live",
         "Week 1 of 16 &mdash; restarting in January"))


def build_agentic():
    desc = ("Learning Agentic AI, in Public &mdash; Francisco Medina "
            "learning agentic AI in public: the free 16-week path to "
            "cloud consultant, episode by episode, with plan, study "
            "guide and progress.")
    schema = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "Learning Paths — Learning Agentic AI, in Public",
        "url": "https://dtbrief.com/paths/agentic-ai/",
        "description": html_mod.unescape(desc),
        "author": {"@type": "Person", "name": "Francisco Medina",
                   "jobTitle": "Editor, Daily Tech Briefing",
                   "url": "https://dtbrief.com/newsroom/"},
    }
    h = shell_page(
        "../../", "paths", PATHS_CSS,
        "Learning Agentic AI, in Public &mdash; Learning Paths "
        "&mdash; Daily Tech Briefing", desc,
        "Learning Agentic AI, in Public &mdash; Learning Paths "
        "&mdash; Daily Tech Briefing",
        "https://dtbrief.com/paths/agentic-ai/",
        "Learning Paths", "Learning agentic AI, in public", schema,
        article_html(),
        ('class="paths2-page"', "Start Week 1",
         "Download the plan", "Where I am", "The five phases",
         "Expand all", "You&rsquo;ll make:", "Progress notes",
         "RESTARTING IN JANUARY", 'href="../week-1/"',
         'href="../../plans/agentic-ai-cloud-consultant.pdf"'))
    assert h.count('<details class="p2-phase') == 5
    assert h.count('class="p2-week"') == 16
    assert "5</span> The five phases" not in h
    return h


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    hub = build_hub()
    with open(os.path.join(OUT_DIR, "index.html"), "w",
              encoding="utf-8") as f:
        f.write(hub)
    print("paths/index.html (hub) written: %d bytes" % len(hub))
    agentic_dir = os.path.join(OUT_DIR, "agentic-ai")
    os.makedirs(agentic_dir, exist_ok=True)
    agentic = build_agentic()
    with open(os.path.join(agentic_dir, "index.html"), "w",
              encoding="utf-8") as f:
        f.write(agentic)
    print("paths/agentic-ai/index.html written: %d bytes" % len(agentic))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
