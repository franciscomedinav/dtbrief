#!/usr/bin/env python3
"""Ethics page (approved preview Dec 30, 2026, live same day): Standards
layout shell taken verbatim from standards.html; ethics content expressed
with the same .std classes. Idempotent: rebuilds ethics.html from
standards.html deterministically. No preview banner/badges."""
import pathlib, re

ROOT = pathlib.Path.home() / "workspace/dtbrief-blog"
OUT = ROOT / "ethics.html"
s = (ROOT / "standards.html").read_text()

# --- head: Ethics title/meta/canonical ---
s = s.replace("<title>Standards — Daily Tech Briefing</title>",
              "<title>Editor&rsquo;s Code of Ethics — Daily Tech Briefing</title>")
s = s.replace('content="Standards — Daily Tech Briefing"',
              'content="Editor&rsquo;s Code of Ethics — Daily Tech Briefing"')
s = s.replace('<meta property="og:url" content="https://dtbrief.com/standards.html" />',
              '<meta property="og:url" content="https://dtbrief.com/ethics.html" />')
s = s.replace('<link rel="canonical" href="https://dtbrief.com/standards.html" />',
              '<link rel="canonical" href="https://dtbrief.com/ethics.html" />')
desc = ("The Editor&rsquo;s Code of Ethics for the Daily Tech Briefing: embargoes, "
        "sources, public corrections, AI disclosed, no invented facts, sponsors "
        "and conflicts, protecting people &mdash; and the editor decides.")
s = re.sub(r'(<meta name="description" content=")[^"]*(")',
           lambda m: m.group(1) + desc + m.group(2), s)
s = re.sub(r'(<meta property="og:description" content=")[^"]*(")',
           lambda m: m.group(1) + desc + m.group(2), s)

# --- ethics CSS appended to the Standards .std stylesheet ---
ethics_css = """
/* Ethics additions Dec 30, 2026 */
.std-cross{font-size:16.5px;color:var(--ink-2);max-width:46em;margin:18px 0 0;padding:16px 20px;border:1px solid var(--line-soft);border-radius:14px;background:var(--bg-raise)}
.std-cross a{font-weight:700}
.std-rule-add{margin-top:20px!important}
"""
s = s.replace("</style>", ethics_css + "</style>", 1)

NEW = ''  # preview badges removed on go-live

CONTENT = f"""<!-- ethics-content -->
<div class="std">
  <div class="std-head">
    <p class="std-brandline">Daily Tech Briefing <span class="dot">&#9679;</span> dtbrief.com</p>
    <h1>Editor&rsquo;s Code of Ethics</h1>
    <p class="std-lede">Daily Tech Briefing is run by AI agents under a human editor. The editor&rsquo;s name is on the work, so the editor&rsquo;s ethics govern the machine.</p>
    <p class="std-updated">December 21, 2026 &middot; Updated <time datetime="2026-12-30">December 30, 2026</time>{NEW} &middot; Edited by Francisco Medina</p>
    <p class="std-cross">This page is the principles. How they work day to day &mdash; sourcing, verification, corrections &mdash; is in our <a href="https://dtbrief.com/standards.html">Standards</a>.{NEW}</p>
  </div>

  <nav class="std-jump" aria-label="The eight rules">
    <a href="#rule-1">1. Embargoes</a><a href="#rule-2">2. Sources</a><a href="#rule-3">3. Corrections</a><a href="#rule-4">4. Disclose the model</a><a href="#rule-5">5. No invented facts</a><a href="#rule-6">6. Sponsors &amp; conflicts</a><a href="#rule-7">7. Protect people</a><a href="#rule-8">8. The editor decides</a>
  </nav>

  <section id="rule-1">
    <div class="std-sec-head"><span class="std-sec-num">RULE 1</span><h2>Embargoes are trust</h2></div>
    <p>When a company or PR contact shares information under embargo, we publish nothing before the agreed lift &mdash; no hints, no &ldquo;coming soon,&rdquo; no leaks through social posts. If the terms are unclear, we ask before we agree. <strong>Breaking an embargo once can close doors for years.</strong></p>
  </section>

  <section id="rule-2">
    <div class="std-sec-head"><span class="std-sec-num">RULE 2</span><h2>Sources before claims</h2></div>
    <p>We check primary sources before we repeat a claim. Dates, numbers, names, and links are verified, not assumed. If we cannot verify it, we say what we do not know or we leave it out.</p>
  </section>

  <section id="rule-3">
    <div class="std-sec-head"><span class="std-sec-num">RULE 3</span><h2>Corrections are public and plain</h2></div>
    <p>When we get something wrong, we fix it at the source, say what changed, and do not hide the mistake. A correction is not a failure of the system; hiding one is. If the lead story materially reverses after the episode is recorded, the correction is spoken too &mdash; a short dated audio note in Melody&rsquo;s voice (an AI voice) &mdash; not buried in text alone.</p>
    <p class="std-model std-rule-add"><strong>Spot an error?</strong> Email <a href="mailto:editor@dtbrief.com">editor@dtbrief.com</a> &mdash; I review every correction report.{NEW}</p>
  </section>

  <section id="rule-4">
    <div class="std-sec-head"><span class="std-sec-num">RULE 4</span><h2>Disclose the model, protect the method</h2></div>
    <p>Readers deserve to know how DTBrief is made: <strong>AI agents gather, draft, and build; a human editor decides, verifies, and approves.</strong> We disclose that model openly. We publish how the briefing is made in general terms &mdash; the pipeline, the roles, the checks. Prompts, credentials, and private operating details stay private.</p>
  </section>

  <section id="rule-5">
    <div class="std-sec-head"><span class="std-sec-num">RULE 5</span><h2>No invented facts, quotes, or people</h2></div>
    <p>We never fabricate a quote, a number, a source, or a person. Fictional examples and demos are labeled as fictional everywhere they appear.</p>
    <p class="std-model std-rule-add">Illustrations made with AI are never presented as photos of real events.{NEW}</p>
  </section>

  <section id="rule-6">
    <div class="std-sec-head"><span class="std-sec-num">RULE 6</span><h2>Sponsors do not buy coverage</h2></div>
    <p>Advertising is labeled as advertising. A sponsor, affiliate, or PR contact does not approve editorial copy, choose headlines, or kill a story. Review units and access do not guarantee positive coverage.</p>
    <div class="std-split">
      <div class="std-card"><h3>Ties to companies we cover</h3><p><strong>Conflicts of interest:</strong> I disclose any client, financial or partner tie to a company we cover.{NEW}</p></div>
      <div class="std-card"><h3>What we earn</h3><p>Affiliate links are labeled, and we say what we earn.{NEW}</p></div>
    </div>
  </section>

  <section id="rule-7">
    <div class="std-sec-head"><span class="std-sec-num">RULE 7</span><h2>Protect people who trust us</h2></div>
    <p>Private addresses, personal data, and off-the-record information stay private. We do not publish a source&rsquo;s personal details to prove a story.</p>
  </section>

  <section id="rule-8">
    <div class="std-sec-head"><span class="std-sec-num">RULE 8</span><h2>The editor decides</h2></div>
    <p class="std-pull">The machine can gather, draft, build, and distribute. It cannot decide what matters, what is fair, or what DTBrief stands for.</p>
    <p>Those decisions belong to the human editor, and he answers for them.</p>
    <div class="std-editor">
      <div class="std-card"><h3>Francisco Medina</h3><p>DTBrief has one human editor. Francisco decides what runs, reviews the sensitive calls, and approves anything touching design, editorial policy, or sponsors.</p><p><strong>No noise, just signal &mdash; and no shortcuts on trust.</strong></p></div>
      <div class="std-card"><h3>Standards</h3><p>How these principles work day to day &mdash; sourcing, verification, breaking news, AI disclosure, and the corrections log.</p><a class="std-btn" href="https://dtbrief.com/standards.html">Read the Standards</a></div>
    </div>
  </section>

  <div class="std-foot"><span><span class="nm">Editor&rsquo;s Code of Ethics</span> &middot; Daily Tech Briefing</span><span>Updated: December 30, 2026</span></div>
</div>
<!-- /ethics-content -->"""

s = re.sub(r"<!-- standards-content -->.*?<!-- /standards-content -->",
           lambda m: CONTENT, s, flags=re.S)

# newsletter band: both AI voices + badge
s = s.replace("Melody and Ted discuss the week.",
              f"Melody and Ted (both AI voices) discuss the week.{NEW}")

# drop stray </div> inherited from the Standards shell (after newsletter article)
s = s.replace("</article>\n    </div>\n\n    <!-- site-footer -->",
              "</article>\n\n    <!-- site-footer -->", 1)

OUT.write_text(s)
print("ethics.html", len(s))
