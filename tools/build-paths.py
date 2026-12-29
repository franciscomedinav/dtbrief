#!/usr/bin/env python3
"""Build dtbrief.com/paths/ — Learning Paths.

Layout/elements exactly as Pepe approved in the paths-organized preview
(Dec 29, 2026), inside the live site shell (nav, CES/breaking strips,
footer): 1080px content, hero + progress card, downloads, five
collapsible phases (Phase 1 open), week rows with "You'll make",
Episodes | Progress notes. Honest progress: Week 1 of 16, restarting
January; update PROGRESS/notes only as Pepe reports study progress.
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
         "../learn/2026-12-04-ai-inference-explained.html")],
    8: [("AI Agents, explained",
         "../learn/2026-11-10-ai-agents-explained.html")],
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
         '<a class="p2-btn primary" href="week-1/">'
         'Start Week 1 &rarr;</a>'
         '<a class="p2-btn ghost" '
         'href="../plans/agentic-ai-cloud-consultant.pdf">'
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
             "../plans/agentic-ai-cloud-consultant.pdf"),
            ("PDF", "Study guide",
             "The companion guide for working through each week.",
             "Download &darr;",
             "../plans/agentic-ai-cloud-consultant-study-guide.pdf"),
            ("Web", "Plan page",
             "Read the same plan in your browser, no download needed.",
             "Read &rarr;", "../plans/agentic-ai-cloud-consultant.html")]:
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
            links = [('Lesson plan', 'week-%d/' % n)] + \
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


def build_paths():
    posts = sorted(glob.glob(os.path.join(BASE, "posts",
                                          "????-??-??-*.html")))
    assert posts, "no post template found"
    with open(posts[-1], encoding="utf-8") as f:
        h = f.read()
    h = load_topnav().apply_to_html(h, "../", "paths")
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
                 "in Public &mdash; Daily Tech Briefing</title>", "title")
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
    h = sub_once(h, r"      <article>.*?</article>",
                 article_html(), "paths article")
    # Guards: exact preview elements, no stale glitch/self-link.
    for needle in ('class="paths2-page"', "Start Week 1",
                   "Download the plan", "Where I am", "The five phases",
                   "Expand all", "You&rsquo;ll make:", "Progress notes",
                   "RESTARTING IN JANUARY"):
        assert needle in h, "missing preview element: %s" % needle
    assert h.count('<details class="p2-phase') == 5
    assert h.count('class="p2-week"') == 16
    assert "5</span> The five phases" not in h
    assert "Current live page" not in h
    return h


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    page = build_paths()
    out = os.path.join(OUT_DIR, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print("paths/index.html written: %d bytes" % len(page))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
