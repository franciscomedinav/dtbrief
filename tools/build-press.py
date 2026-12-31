#!/usr/bin/env python3
"""Press & Media page (approved preview Dec 30, 2026, live same day):
Standards layout shell taken verbatim from standards.html; press content
expressed with the same .std classes. AI disclosed up front. Press contact
editor@dtbrief.com (Pepe, Dec 30). Idempotent: rebuilds press/index.html
from standards.html deterministically. No preview banner/notes."""
import pathlib, re

ROOT = pathlib.Path.home() / "workspace/dtbrief-blog"
OUT = ROOT / "press" / "index.html"
s = (ROOT / "standards.html").read_text()

# --- head: Press title/meta/canonical ---
s = s.replace("<title>Standards — Daily Tech Briefing</title>",
              "<title>Press &amp; Media — Daily Tech Briefing</title>")
s = s.replace('content="Standards — Daily Tech Briefing"',
              'content="Press &amp; Media — Daily Tech Briefing"')
s = s.replace('<meta property="og:url" content="https://dtbrief.com/standards.html" />',
              '<meta property="og:url" content="https://dtbrief.com/press/" />')
s = s.replace('<link rel="canonical" href="https://dtbrief.com/standards.html" />',
              '<link rel="canonical" href="https://dtbrief.com/press/" />')
desc = ("Press &amp; media kit for the Daily Tech Briefing (DTBrief): an "
        "AI-assisted, human-edited tech news publication from Haddonfield, "
        "New Jersey, explaining the day&rsquo;s technology stories in plain English.")
s = re.sub(r'(<meta name="description" content=")[^"]*(")',
           lambda m: m.group(1) + desc + m.group(2), s)
s = re.sub(r'(<meta property="og:description" content=")[^"]*(")',
           lambda m: m.group(1) + desc + m.group(2), s)

# --- press CSS appended to the Standards .std stylesheet ---
press_css = """
/* Press additions Dec 30, 2026 */
.std-cta{margin:26px 0 0;display:flex;flex-wrap:wrap;gap:14px;align-items:center}
.std-cta .std-btn{margin-top:0}
.std-cta .std-sub{margin:0}
.press-dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px;margin-top:24px}
.press-dl .std-card img{width:100%;height:auto;border-radius:10px;display:block;margin-bottom:14px;background:var(--bg-raise)}
.press-dl .std-card p{font-size:15px}
.press-boiler{margin-top:20px}
.press-copy{margin-top:14px;cursor:pointer;font:inherit}
.press-copy-msg{font-size:14px;color:var(--ink-2);margin-left:10px}
"""
s = s.replace("</style>", press_css + "</style>", 1)

CONTENT = """<!-- press-content -->
<div class="std">
  <div class="std-head">
    <p class="std-brandline">Daily Tech Briefing <span class="dot">&#9679;</span> dtbrief.com</p>
    <h1>Press &amp; Media</h1>
    <p class="std-lede">Daily Tech Briefing (DTBrief) explains tech news in plain English from Haddonfield, New Jersey.</p>
    <p class="std-updated">Updated <time datetime="2026-12-30">December 30, 2026</time> &middot; Francisco Medina, Editor</p>
    <p class="std-cta"><a class="std-btn" href="mailto:editor@dtbrief.com">Email the editor</a><span class="std-sub">editor@dtbrief.com &middot; <a href="https://www.linkedin.com/in/francisco-medina-42778320" target="_blank" rel="noopener">LinkedIn</a></span></p>
  </div>

  <div class="std-summary" aria-label="DTBrief in four lines">
    <ol>
      <li><span class="n">01</span><span>Weekday briefing: web, email and podcast.</span></li>
      <li><span class="n">02</span><span>74 episodes since October 2026.</span></li>
      <li><span class="n">03</span><span>AI agents build it; a human editor decides.</span></li>
      <li><span class="n">04</span><span>Embargoes are honored. Always.</span></li>
    </ol>
  </div>

  <nav class="std-jump" aria-label="Press kit sections">
    <a href="#at-a-glance">At a glance</a><a href="#how-its-made">How it&rsquo;s made</a><a href="#the-editor">The editor</a><a href="#events">Events &amp; accreditation</a><a href="#boilerplate">Boilerplate</a><a href="#downloads">Downloads</a>
  </nav>

  <section id="at-a-glance">
    <div class="std-sec-head"><span class="std-sec-num">01</span><h2>At a glance</h2></div>
    <p>Weekday briefing on the web, by email and as a podcast &mdash; 74 episodes since October 2026. A Friday discussion, a weekly Editor&rsquo;s Take and daily plain-English lessons in the Learning Center.</p>
    <p>Coverage: AI, chips, big tech, business and security &mdash; the 8&ndash;10 stories that matter each weekday, explained for people who don&rsquo;t live in tech.</p>
  </section>

  <section id="how-its-made">
    <div class="std-sec-head"><span class="std-sec-num">02</span><h2>How it&rsquo;s made</h2></div>
    <p class="std-pull">AI agents research, draft and build. A human editor decides what runs and approves it.</p>
    <p>We say that up front because it&rsquo;s the model: the machine gathers, drafts, builds and distributes; Francisco Medina decides, verifies and answers for the work. The full rules are in our <a href="https://dtbrief.com/ethics.html">Code of Ethics</a> and <a href="https://dtbrief.com/standards.html">Standards</a>.</p>
  </section>

  <section id="the-editor">
    <div class="std-sec-head"><span class="std-sec-num">03</span><h2>The editor</h2></div>
    <p>Francisco Medina founded DTBrief and edits it from Haddonfield, New Jersey. A systems analyst by training, he is the publication&rsquo;s one human editor: he decides what runs, reviews the sensitive calls, and owns the corrections.</p>
    <p>Press and media inquiries: <a href="mailto:editor@dtbrief.com">editor@dtbrief.com</a> &middot; <a href="https://www.linkedin.com/in/francisco-medina-42778320" target="_blank" rel="noopener">LinkedIn</a></p>
  </section>

  <section id="events">
    <div class="std-sec-head"><span class="std-sec-num">04</span><h2>Events &amp; accreditation</h2></div>
    <p>We cover major tech events and welcome press releases and embargoed news. DTBrief is credentialed media for CES 2027, covering online January 4&ndash;9, 2027. Written Q&amp;A is welcome; we don&rsquo;t do interviews during show weeks.</p>
    <p class="std-model"><strong>Embargoes are trust</strong> &mdash; Rule 1 of our <a href="https://dtbrief.com/ethics.html#rule-1">Code of Ethics</a>: when a company or PR contact shares information under embargo, we publish nothing before the agreed lift &mdash; no hints, no &ldquo;coming soon,&rdquo; no leaks through social posts.</p>
  </section>

  <section id="boilerplate">
    <div class="std-sec-head"><span class="std-sec-num">05</span><h2>Boilerplate</h2></div>
    <p>For event programs, speaker bios and media listings:</p>
    <p class="std-model press-boiler" id="press-boilerplate"><em>DTBrief is an AI-assisted, human-edited tech news publication from Haddonfield, New Jersey, explaining the day&rsquo;s technology stories in plain English.</em></p>
    <p><button type="button" class="std-btn press-copy" id="press-copy-btn">Copy boilerplate</button><span class="press-copy-msg" id="press-copy-msg" role="status" aria-live="polite"></span></p>
    <script>
    document.getElementById('press-copy-btn').addEventListener('click', function () {
      var text = document.getElementById('press-boilerplate').innerText.trim();
      var msg = document.getElementById('press-copy-msg');
      function done(ok) { msg.textContent = ok ? 'Copied.' : 'Copy failed — select the text above.'; }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(false); });
      } else { done(false); }
    });
    </script>
  </section>

  <section id="downloads">
    <div class="std-sec-head"><span class="std-sec-num">06</span><h2>Downloads</h2></div>
    <p>Media kit, logo, editor photo and podcast cover art, free for editorial use with credit to Daily Tech Briefing.</p>
    <div class="press-dl">
      <div class="std-card"><h3>Media kit</h3><p>One page: audience, honest numbers, placements, founding pilot. PDF.</p><a class="std-btn" href="/press/dtbrief-media-kit.pdf" download>Media kit (PDF)</a></div>
      <div class="std-card"><img src="/assets/logo-512.png" alt="Daily Tech Briefing logo" width="512" height="512" loading="lazy"><h3>Logo</h3><p>PNG, 512&times;512.</p><a class="std-btn" href="/assets/logo-512.png" download>Download logo</a></div>
      <div class="std-card"><img src="/assets/francisco-medina.jpg" alt="Francisco Medina, editor of the Daily Tech Briefing" width="256" height="256" loading="lazy"><h3>Editor photo</h3><p>Francisco Medina. JPG, 256&times;256.</p><a class="std-btn" href="/assets/francisco-medina.jpg" download>Download photo</a></div>
      <div class="std-card"><img src="/assets/shows/melody-ted-cover-b.png" alt="Daily Tech Briefing podcast cover art — Melody and Ted" width="3000" height="3000" loading="lazy"><h3>Cover art</h3><p>Podcast cover. PNG, 3000&times;3000.</p><a class="std-btn" href="/assets/shows/melody-ted-cover-b.png" download>Download cover art</a></div>
    </div>
    <div class="std-editor">
      <div class="std-card"><h3>Code of Ethics</h3><p>Embargoes, sources, corrections, sponsors &mdash; the eight rules the editor answers for.</p><a class="std-btn" href="https://dtbrief.com/ethics.html">Read the Code of Ethics</a></div>
      <div class="std-card"><h3>Standards</h3><p>How the principles work day to day &mdash; sourcing, verification, AI disclosure, corrections log.</p><a class="std-btn" href="https://dtbrief.com/standards.html">Read the Standards</a></div>
    </div>
  </section>

  <div class="std-foot"><span><span class="nm">Press &amp; Media</span> &middot; Daily Tech Briefing</span><span>Updated: December 30, 2026</span></div>
</div>
<!-- /press-content -->"""

s = re.sub(r"<!-- standards-content -->.*?<!-- /standards-content -->",
           lambda m: CONTENT, s, flags=re.S)

# newsletter band: both AI voices (consistent with Ethics/Standards)
s = s.replace("Melody and Ted discuss the week.",
              "Melody and Ted (both AI voices) discuss the week.")

# drop stray </div> inherited from the Standards shell (after newsletter article)
s = s.replace("</article>\n    </div>\n\n    <!-- site-footer -->",
              "</article>\n\n    <!-- site-footer -->", 1)

# page lives in press/: make shell-relative links root-relative
s = re.sub(r'(href|src)="(?!https?:|#|/|mailto:|data:|\')([^"]+)"',
           lambda m: f'{m.group(1)}="/{m.group(2)}"', s)

OUT.write_text(s)
print("press/index.html", len(s))
