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

Tightened template (Pepe approved Dec 29, 2026, preview
lesson-template-tightened): lessons dated 2026-12-30 or later (or with
"template": "tightened-v2") render the 12-part layout exactly as
previewed -- short title + one-line promise, byline, In short (3),
hero + Watch instead, What it is (analogy), How it works (4-step cards
+ one example), How it differs (side-by-side), The honest part
(numbers-only stats), dated "In the news when we wrote this" box,
glossary-linked Key terms, Check yourself (2), linked Sources, Next
lesson card, then author / subscribe / share. New JSON fields:
promise, in_short[3], watch_url, analogy, example, compare[3]
({who,label,text,agent}), stats[3] ({fig,lbl}, numbers only),
newsbox {paras} (or the old "Why now" section is moved into the box),
check_yourself[2] ({q,a}), next {slug,title,deck,lesson_no}.
Missing fields fall back to the old fields so a lesson still builds.
Lessons dated before 2026-12-30 keep the old layout byte-for-byte;
past lessons are NOT rebuilt under the new template (Pepe, Dec 29).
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


# Tightened lesson template CSS (Dec 29, 2026): verbatim values from the
# approved preview lesson-template-tightened, colors via --sr-* tokens.
TEMPLATE_V2_CSS = """
      article.lt-page { max-width: 760px; font-size: 18px; line-height: 1.65; }
      .lt-page h1 { font-size: clamp(34px, 7vw, 54px); line-height: 1.08; margin: 14px 0 12px; }
      .lt-page .deck { font-size: 21px; font-style: normal; color: var(--sr-air-dim, #A7B3CC); margin: 0 0 18px; }
      .lt-kicker { font-family: "IBM Plex Mono", monospace; font-size: 12px; letter-spacing: .14em; text-transform: uppercase; color: var(--sr-signal, #00C2FF); margin: 0; }
      .lt-byline { font-family: "IBM Plex Mono", monospace; font-size: 13px; color: var(--sr-air-dim, #A7B3CC); display: flex; gap: 10px; flex-wrap: wrap; margin: 0; }
      .lt-page h2 { font-family: "Sora", sans-serif; font-size: clamp(24px, 4.5vw, 32px); line-height: 1.2; margin: 44px 0 14px; text-transform: none; letter-spacing: normal; display: block; }
      .lt-page section { margin-bottom: 0; }
      .lt-inshort { background: var(--sr-panel, #101830); border: 1px solid var(--sr-line, #24315E); border-left: 4px solid var(--sr-signal, #00C2FF); border-radius: 16px; padding: 20px 24px; margin: 28px 0; }
      .lt-inshort h2 { margin: 0 0 10px; font-size: 20px; }
      .lt-inshort ul { margin: 0; padding-left: 22px; }
      .lt-inshort li { margin: 8px 0; }
      .lt-page figure { margin: 28px 0; }
      .lt-page figure img { width: 100%; height: auto; border-radius: 18px; display: block; }
      .lt-page figcaption { font-size: 14px; color: var(--sr-air-dim, #A7B3CC); margin-top: 10px; }
      .lt-watch { display: inline-block; margin-top: 12px; color: var(--sr-signal, #00C2FF); font-weight: 600; text-decoration: none; }
      .lt-loop { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 20px 0; }
      .lt-step { background: var(--sr-panel, #101830); border: 1px solid var(--sr-line, #24315E); border-radius: 16px; padding: 18px 14px; position: relative; }
      .lt-step .n { font-family: "IBM Plex Mono", monospace; color: var(--sr-volt-text, #FFC800); font-size: 13px; }
      .lt-step h3 { font-family: "Sora", sans-serif; margin: 6px 0 8px; font-size: 19px; }
      .lt-step p { margin: 0; font-size: 15px; color: var(--sr-air-dim, #A7B3CC); }
      .lt-loopback { text-align: center; font-family: "IBM Plex Mono", monospace; font-size: 13px; color: var(--sr-signal, #00C2FF); margin: 4px 0 18px; }
      .lt-example, .lt-newsbox { background: var(--sr-panel, #101830); border: 1px solid var(--sr-line, #24315E); border-radius: 16px; padding: 20px 24px; margin: 20px 0; }
      .lt-compare { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin: 20px 0; }
      .lt-compare.lt-cols-2 { grid-template-columns: repeat(2, 1fr); }
      .lt-col { background: var(--sr-panel, #101830); border: 1px solid var(--sr-line, #24315E); border-radius: 16px; padding: 18px; }
      .lt-col.agent { border-color: var(--sr-signal, #00C2FF); box-shadow: 0 0 0 1px var(--sr-signal, #00C2FF); }
      .lt-col h3 { font-family: "Sora", sans-serif; margin: 0 0 10px; font-size: 19px; }
      .lt-col p { font-size: 15px; color: var(--sr-air-dim, #A7B3CC); margin: 0; }
      .lt-col .who { font-family: "IBM Plex Mono", monospace; font-size: 12px; text-transform: uppercase; letter-spacing: .1em; color: var(--sr-volt-text, #FFC800); margin: 0 0 6px; }
      .lt-stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin: 20px 0; }
      .lt-stat { background: var(--sr-panel2, #141E3D); border: 1px solid var(--sr-line, #24315E); border-radius: 16px; padding: 18px; text-align: center; }
      .lt-stat b { font-family: "Sora", sans-serif; font-size: 34px; color: var(--sr-coral, #FF5A3C); display: block; line-height: 1.1; }
      .lt-stat span { font-size: 13px; color: var(--sr-air-dim, #A7B3CC); }
      .lt-newsbox { border-left: 4px solid var(--sr-volt, #FFC800); }
      .lt-newsbox h2 { margin-top: 0; }
      .lt-terms { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 16px 0; }
      .lt-term { background: var(--sr-panel, #101830); border: 1px solid var(--sr-line, #24315E); border-radius: 14px; padding: 16px; }
      .lt-term a { font-family: "Sora", sans-serif; font-weight: 700; text-decoration: none; color: var(--sr-signal, #00C2FF); }
      .lt-term p { margin: 6px 0 0; font-size: 15px; color: var(--sr-air-dim, #A7B3CC); }
      .lt-q { background: var(--sr-panel, #101830); border: 1px solid var(--sr-line, #24315E); border-radius: 16px; padding: 20px 24px; margin: 14px 0; }
      .lt-q button, .lt-share-btn { font: inherit; cursor: pointer; border: 1px solid var(--sr-line, #24315E); background: var(--sr-panel, #101830); color: var(--sr-air, #EDF1F8); border-radius: 999px; padding: 8px 16px; font-size: 14px; min-height: 44px; }
      .lt-q button:hover, .lt-share-btn:hover { border-color: var(--sr-signal, #00C2FF); }
      .lt-answer { display: none; margin-top: 14px; padding-top: 14px; border-top: 1px solid var(--sr-line, #24315E); color: var(--sr-air-dim, #A7B3CC); }
      .lt-answer.open { display: block; }
      .lt-sources li { margin: 10px 0; }
      .lt-next { display: block; background: var(--sr-panel, #101830); border: 1px solid var(--sr-signal, #00C2FF); border-radius: 18px; padding: 24px; text-decoration: none; color: var(--sr-air, #EDF1F8); margin: 20px 0; }
      .lt-next b { font-family: "Sora", sans-serif; font-size: 24px; display: block; margin: 6px 0; }
      .lt-footer { border-top: 1px solid var(--sr-line, #24315E); margin-top: 44px; padding-top: 24px; display: grid; gap: 18px; }
      .lt-footer p { margin: 6px 0 0; }
      @media (max-width: 640px) {
        .lt-loop, .lt-compare, .lt-stats { grid-template-columns: 1fr; }
        .lt-terms { grid-template-columns: 1fr; }
        article.lt-page { font-size: 17px; }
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
      /* Atlas card (atlas-organized preview, Dec 29, 2026) */
      .lc-atlas { background: #0A0F1E; color: #fff; border: 1px solid var(--sr-line, rgba(0,194,255,.22)); border-radius: 20px; padding: 26px; display: grid; gap: 18px; margin-top: 34px; }
      @media (min-width: 760px) { .lc-atlas { grid-template-columns: auto 1fr auto; align-items: center; } }
      .lc-atlas img { width: 104px; height: auto; border-radius: 8px; display: block; }
      .lc-atlas h3 { font-family: "Sora", sans-serif; font-size: 21px; margin: 0 0 6px; color: #fff; text-transform: none; letter-spacing: normal; }
      .lc-atlas p { margin: 0; color: #c4d2ea; font-size: 15px; line-height: 1.55; max-width: 36em; }
      .lc-atlas .where { font-family: "IBM Plex Mono", monospace; font-size: 11px; letter-spacing: .16em; text-transform: uppercase; color: #ffc400; margin: 0 0 8px; }
      .lc-atlas a.btn { display: inline-block; min-height: 48px; line-height: 48px; padding: 0 20px; border-radius: 12px; background: #ffc400; color: #141414; font-weight: 600; text-decoration: none; text-align: center; }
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
        '<div class="nl-h">Get all 10 diagrams as one PDF</div>'
        '<p class="nl-p">The free <em>60-Second AI Atlas</em>: ten ideas behind modern AI, one diagram per page, condensed from our daily lessons. It arrives with your welcome email, plus the briefing weekday mornings by 7 AM ET. Free, no spam, unsubscribe anytime.</p>'
        '<form class="nl-form" data-nl-form data-source="atlas"><input type="email" name="email" required placeholder="you@example.com" aria-label="Email address"><button type="submit" class="nl-btn">Get the free Atlas</button><p class="nl-msg" role="status" aria-live="polite"></p></form>'
        '<div class="nl-more"><a href="/atlas/">See what\'s inside &rarr;</a></div>'
        '</div>')


# ---- Tightened template v2 (Dec 29, 2026) -------------------------------
TEMPLATE_V2_FROM = "2026-12-30"


def is_template_v2(lesson):
    return (lesson.get("template") == "tightened-v2"
            or lesson.get("date", "") >= TEMPLATE_V2_FROM)


def _p(text):
    text = text.strip()
    return text if text.startswith("<p") else "<p>%s</p>" % text


def _paras(sec):
    return [_p(x) for x in sec.get("paras", [])]


def _section_by(lesson, *needles):
    for sec in lesson.get("sections", []):
        title = sec.get("title", "").lower()
        if any(n in title for n in needles):
            return sec
    return None


def _glossary_ids():
    path = os.path.join(BASE, "glossary", "index.html")
    if not os.path.exists(path):
        return set()
    return set(re.findall(r'id="([^"]+)"',
                          open(path, encoding="utf-8").read()))


def _term_href(term, gloss_ids):
    slug = re.sub(r"[^a-z0-9]+", "-", term.lower()).strip("-")
    for cand in (slug, "term-" + slug):
        if cand in gloss_ids:
            return "../glossary/#" + cand
    return "../glossary/"


def next_card_html(nxt):
    """Next-lesson card (preview footer order: next first). Marker-wrapped
    so tomorrow's build can point yesterday's card at the new lesson."""
    if nxt and nxt.get("slug"):
        href = "%s.html" % nxt["slug"]
        kicker = "Next lesson"
        if nxt.get("lesson_no"):
            kicker += " &middot; Lesson %d" % nxt["lesson_no"]
        title = nxt.get("title_short") or nxt.get("title", "")
        deck = nxt.get("deck_short") or nxt.get("promise") or nxt.get("deck", "")
    else:
        href, kicker = "index.html", "Next lesson"
        title = "A new lesson every weekday"
        deck = ("Tomorrow&rsquo;s lesson lands here. Until then, browse "
                "the Learning Center.")
    return ('<!-- lt-next -->\n'
            '        <a class="lt-next" href="%s">\n'
            '          <span class="lt-kicker">%s</span>\n'
            '          <b>%s &rarr;</b>\n'
            '          <span>%s</span>\n'
            '        </a>\n'
            '        <!-- /lt-next -->' % (href, kicker, title, deck))


def lesson_body_v2(lesson):
    """12-part tightened layout, exact preview structure. Content comes
    from the new JSON fields, falling back to the old section schema:
    s1 What it is / s2 How it works / s3 How it differs / s4 Why now
    (moved into the dated news box) / s5 The honest part."""
    parts = []
    in_short = lesson.get("in_short") or [k["lbl"] for k in
                                          lesson.get("key_ideas", [])][:3]
    if in_short:
        parts.append('        <section class="lt-inshort" aria-label="In short">')
        parts.append('          <h2>In short</h2>')
        parts.append('          <ul>')
        for item in in_short[:3]:
            parts.append('            <li>%s</li>' % item)
        parts.append('          </ul>')
        parts.append('        </section>')
    if lesson.get("hero"):
        fig = lesson["hero"]
        parts.append('        <figure>')
        parts.append('          <img src="%s" alt="%s" width="2048" '
                     'height="1152" />' % (fig["src"], fig["alt"]))
        parts.append('          <figcaption>%s</figcaption>' % fig["caption"])
        if lesson.get("watch_url"):
            parts.append('          <a class="lt-watch" href="%s" '
                         'target="_blank" rel="noopener">&#9654; Watch '
                         'instead &mdash; the video version of this '
                         'lesson</a>' % lesson["watch_url"])
        else:
            # add-lesson-embeds.py swaps this placeholder for the Watch
            # instead link once the lesson video is public.
            parts.append('          <!-- lt-watch -->')
        parts.append('        </figure>')
    what = _section_by(lesson, "what it is")
    how = _section_by(lesson, "how it works")
    differs = _section_by(lesson, "how it differs", "differs")
    why = _section_by(lesson, "why")
    honest = _section_by(lesson, "honest")
    used = {id(x) for x in (what, how, differs, why, honest) if x}
    if what:
        parts.append('        <h2>What it is</h2>')
        parts.extend("        " + x for x in _paras(what))
        if lesson.get("analogy"):
            parts.append("        " + _p(lesson["analogy"]))
    if how:
        parts.append('        <h2>How it works</h2>')
        paras = _paras(how)
        loop = how.get("loop")
        loop_after = how.get("loop_after", 0)
        for i, para in enumerate(paras):
            if loop and i == loop_after + 1:
                break
            parts.append("        " + para)
        if loop:
            steps = loop["steps"]
            parts.append('        <div class="lt-loop" aria-label="The '
                         'steps">')
            for j, step in enumerate(steps, 1):
                parts.append('          <div class="lt-step"><span '
                             'class="n">%02d</span><h3>%s</h3><p>%s</p>'
                             '</div>' % (j, step["t"], step["d"]))
            parts.append('        </div>')
            parts.append('        <p class="lt-loopback">&#8635; then '
                         'repeat &mdash; until the goal is met, or it hits '
                         'a limit and asks a human</p>')
            for para in paras[loop_after + 1:]:
                parts.append("        " + para)
        if lesson.get("example"):
            parts.append('        <div class="lt-example">')
            parts.append('          <p class="lt-kicker">One concrete '
                         'example</p>')
            parts.append("          " + _p(lesson["example"]))
            parts.append('        </div>')
    if differs:
        parts.append('        <h2>How it differs</h2>')
        compare = lesson.get("compare") or differs.get("vs") or []
        if compare:
            cls = "lt-compare" + (" lt-cols-2" if len(compare) == 2 else "")
            parts.append('        <div class="%s">' % cls)
            for card in compare:
                ccls = "lt-col agent" if card.get("agent") else "lt-col"
                who = ('<p class="who">%s</p>' % card["who"]
                       if card.get("who") else "")
                parts.append('          <div class="%s">%s<h3>%s</h3>'
                             '<p>%s</p></div>'
                             % (ccls, who, card["label"], card["text"]))
            parts.append('        </div>')
        parts.extend("        " + x for x in _paras(differs))
        if differs.get("pull"):
            parts.append("        " + _p("<strong>%s</strong>"
                                         % differs["pull"]))
    if honest:
        parts.append('        <h2>The honest part</h2>')
        stats = lesson.get("stats")
        if not stats:
            # Numbers only: keep key ideas whose figure is a number.
            stats = [k for k in lesson.get("key_ideas", [])
                     if re.search(r"\d", k.get("fig", ""))
                     and len(k["fig"]) <= 12][:3]
        if stats:
            parts.append('        <div class="lt-stats">')
            for st in stats[:3]:
                parts.append('          <div class="lt-stat"><b>%s</b>'
                             '<span>%s</span></div>'
                             % (st["fig"], st["lbl"]))
            parts.append('        </div>')
        parts.extend("        " + x for x in _paras(honest))
    # Any section the template did not claim keeps its place before the
    # news box, under its own title -- nothing is silently dropped.
    for sec in lesson.get("sections", []):
        if id(sec) not in used:
            parts.append('        <h2>%s</h2>' % sec["title"])
            parts.extend("        " + x for x in _paras(sec))
    news_paras = []
    if lesson.get("newsbox"):
        news_paras = [_p(x) for x in lesson["newsbox"].get("paras", [])]
    elif why:
        news_paras = _paras(why)
    b = lesson.get("briefing") or {}
    parts.append('        <aside class="lt-newsbox" aria-label="In the '
                 'news when we wrote this">')
    parts.append('          <p class="lt-kicker">Dated context &mdash; '
                 '%s</p>' % lesson["date_long"])
    parts.append('          <h2>In the news when we wrote this</h2>')
    parts.append('          <p><em>This box is frozen at publication. '
                 'The lesson above is written to stay true; the news '
                 'below is what was happening that week.</em></p>')
    parts.extend("          " + x for x in news_paras)
    if b.get("url"):
        parts.append('          <p><a href="%s">Read the briefing from '
                     'that day &mdash; Episode %d: %s</a></p>'
                     % (b["url"], b["episode"], b["label"]))
    parts.append('        </aside>')
    if lesson.get("terms"):
        gloss_ids = _glossary_ids()
        parts.append('        <h2>Key terms</h2>')
        parts.append('        <div class="lt-terms">')
        for t in lesson["terms"]:
            parts.append('          <div class="lt-term"><a href="%s">%s'
                         '</a><p>%s</p></div>'
                         % (_term_href(t["term"], gloss_ids), t["term"],
                            t["def"]))
        parts.append('        </div>')
    if lesson.get("check_yourself"):
        parts.append('        <h2>Check yourself</h2>')
        for i, qa in enumerate(lesson["check_yourself"][:2], 1):
            parts.append('        <div class="lt-q">')
            parts.append('          <p><strong>%d.</strong> %s</p>'
                         % (i, qa["q"]))
            parts.append('          <button type="button" class="lt-reveal"'
                         ' aria-expanded="false">Reveal answer</button>')
            parts.append('          <div class="lt-answer">%s</div>'
                         % qa["a"])
            parts.append('        </div>')
    parts.append('        <h2>Sources</h2>')
    sources = lesson.get("sources")
    parts.append('        <ul class="lt-sources">')
    if isinstance(sources, list):
        for src in sources:
            note = (" &mdash; %s" % src["note"]) if src.get("note") else ""
            if src.get("url"):
                parts.append('          <li><a href="%s" target="_blank" '
                             'rel="noopener">%s</a>%s</li>'
                             % (src["url"], src["label"], note))
            else:
                parts.append('          <li>%s%s</li>'
                             % (src["label"], note))
    elif sources:
        parts.append('          <li>%s</li>' % sources)
    parts.append('        </ul>')
    parts.append(next_card_html(lesson.get("next")))
    parts.append('        <footer class="lt-footer">')
    parts.append('          <div><p class="lt-kicker">Author</p>'
                 '<p><strong>Francisco Medina</strong> &mdash; editor of '
                 'the Daily Tech Briefing. No noise, just signal.</p></div>')
    parts.append('          <div><p class="lt-kicker">Subscribe</p>'
                 '<p>One briefing, every weekday morning. '
                 '<a href="../subscribe/">Get it at dtbrief.com</a></p>'
                 '</div>')
    parts.append('          <div><p class="lt-kicker">Share</p>'
                 '<button type="button" class="lt-share-btn" '
                 'id="lt-share">Share this lesson</button> '
                 '<span id="lt-share-msg" role="status"></span></div>')
    parts.append('        </footer>')
    parts.append("""        <script>
(function(){
  document.querySelectorAll('.lt-reveal').forEach(function(b){
    b.addEventListener('click',function(){
      var a=b.nextElementSibling,o=a.classList.toggle('open');
      b.setAttribute('aria-expanded',o);
      b.textContent=o?'Hide answer':'Reveal answer';
    });
  });
  var sb=document.getElementById('lt-share');
  if(sb){sb.addEventListener('click',async function(){
    var d={title:document.title,url:location.href};
    try{
      if(navigator.share){await navigator.share(d);}
      else{await navigator.clipboard.writeText(location.href);
        document.getElementById('lt-share-msg').textContent='Link copied.';}
    }catch(e){}
  });}
})();
        </script>""")
    return "\n".join(parts)


def update_previous_next(lesson, registry):
    """Point the previous v2 lesson's Next card at this lesson."""
    older = [e for e in registry if e["date"] < lesson["date"]]
    if not older:
        return None
    prev = max(older, key=lambda e: e["date"])
    if prev["date"] < TEMPLATE_V2_FROM:
        return None  # past lessons stay unchanged
    path = os.path.join(LEARN_DIR, prev["slug"] + ".html")
    if not os.path.exists(path):
        return None
    h = open(path, encoding="utf-8").read()
    card = next_card_html({"slug": lesson["slug"],
                           "title_short": lesson.get("title_short"),
                           "title": lesson["title"],
                           "deck_short": lesson.get("deck_short"),
                           "lesson_no": lesson.get("lesson_no")})
    new, n = re.subn(r"<!-- lt-next -->.*?<!-- /lt-next -->",
                     lambda _: card, h, count=1, flags=re.S)
    if n == 1 and new != h:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)
        return prev["slug"]
    return None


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
    v2 = is_template_v2(lesson)
    h = sub_once(h, r'    </style>',
                 EXTRA_CSS + (TEMPLATE_V2_CSS if v2 else "")
                 + '    </style>', "extra css")
    if v2:
        h = sub_once(h, r'<article>', '<article class="lt-page">',
                     "lt article class")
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
              "headline": html_mod.unescape(lesson.get("seo_h1") or lesson["title"]),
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
    # Question-form search title (Dec 31, 2026 SEO pass): seo_title is the
    # complete <title> incl. brand; seo_h1 is the on-page question H1.
    # Display title/title_short (index, related, cards) stay unchanged.
    if lesson.get("seo_title"):
        h = sub_once(h, r'<title>[^<]*</title>',
                     '<title>%s</title>' % lesson["seo_title"], "title")
    else:
        h = sub_once(h, r'<title>[^<]*</title>',
                     '<title>%s &mdash; Learning Center &mdash; Daily Tech Briefing</title>'
                     % lesson["title_short"], "title")
    h = sub_once(h, r'<div class="sr-mast-date">.*?</div>',
                 '<div class="sr-mast-date">'
                 '<strong>Learning Center</strong>'
                 '<span>One technology, explained in plain English</span>'
                 '</div>', "masthead meta")
    if v2:
        kicker = "Lesson %d" % lesson["lesson_no"]
        if lesson.get("topic"):
            kicker += " &middot; %s" % lesson["topic"]
        h = sub_once(h, r'<span class="kicker">[^<]*</span>',
                     '<span class="kicker">%s</span>' % kicker, "kicker")
        # Short title (under 10 words) + one-line promise, as previewed.
        h = sub_once(h, r'<h1>.*?</h1>',
                     '<h1>%s</h1>' % (lesson.get("seo_h1")
                                      or lesson.get("title_short")
                                      or lesson["title"]), "h1")
        h = sub_once(h, r'<p class="deck">.*?</p>',
                     '<p class="deck">%s</p>'
                     % (lesson.get("promise") or lesson.get("deck_short")
                        or lesson["deck"]), "deck")
        h = sub_once(
            h, r'<!-- byline -->.*?<!-- /byline -->',
            '<!-- byline -->\n        <p class="lt-byline">'
            '<span>By Francisco Medina</span><span>&middot;</span>'
            '<span>%s</span><span>&middot;</span><span>%s</span></p>\n'
            '        <!-- /byline -->'
            % (lesson["date_long"], lesson["read_time"]), "lt byline")
    else:
        h = sub_once(h, r'<span class="kicker">[^<]*</span>',
                     '<span class="kicker">Learning Center &middot; '
                     'Lesson %d</span>' % lesson["lesson_no"], "kicker")
        h = sub_once(h, r'<h1>.*?</h1>',
                     '<h1>%s</h1>' % (lesson.get("seo_h1")
                                      or lesson["title"]), "h1")
        h = sub_once(h, r'<p class="deck">.*?</p>',
                     '<p class="deck">%s</p>' % lesson["deck"], "deck")
    if not v2:
        h = sub_once(h, r'<span>\d+ min read</span>',
                     '<span>%s</span>' % lesson["read_time"], "read time")
        h = sub_once(h, r'<span>[A-Z][a-z]+ \d{1,2}, \d{4}</span>',
                     '<span>%s</span>' % lesson["date_long"], "byline date")
    # Replace everything from the key-numbers block to </article> with the
    # lesson body (this also drops the listen bar, digest, episode note).
    start = h.index('<div class="keynums"')
    end = h.index('      </article>')
    if v2:
        # Exact preview footer (next / author / subscribe / share) is
        # inside lesson_body_v2 -- no newsletter band or share row.
        h = h[:start] + lesson_body_v2(lesson) + "\n" + h[end:]
    else:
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
    h = re.sub(r"(/assets/v3\.(?:css|js)\?v=)[0-9-]+", r"\g<1>20261231-11", h)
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
    # Atlas card for beginners (atlas-organized preview, Dec 29, 2026)
    a += ['        <section class="lc-atlas" aria-labelledby="lc-atlas-h">',
          '          <img src="../atlas/assets/cover.svg" alt="Cover of The 60-Second AI Atlas" width="104" height="135" loading="lazy">',
          '          <div><p class="where">Free for subscribers</p>',
          '          <h3 id="lc-atlas-h">New to AI? Start with the Atlas.</h3>',
          '          <p>Ten one-page diagrams, 60 seconds apiece, free with the weekday briefing &mdash; the ideas behind the headlines, before the full lessons.</p></div>',
          '          <a class="btn" href="../atlas/">Get the free Atlas</a>',
          '        </section>']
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
          '            <h3><a href="../paths/agentic-ai/">Learning Agentic AI, in Public</a></h3>',
          '            <p>His 16-week path to cloud consultant in agentic AI &mdash; '
          'the plan, the study guide, the videos, and his progress. Free resources only.</p>',
          '            <a class="lc-btn" href="../paths/agentic-ai/">Follow the path &rarr;</a></section>',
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
    if is_template_v2(lesson):
        # Preview order ends next/author/subscribe/share -- the author
        # box, Keep learning and SEO module would break it.
        print("template: tightened-v2 (new lessons only)")
    else:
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
    if is_template_v2(lesson):
        prev = update_previous_next(lesson, registry)
        if prev:
            print("next-card: %s now points here" % prev)
    else:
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
