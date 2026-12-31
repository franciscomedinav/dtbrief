#!/usr/bin/env python3
"""Advertise page (approved preview Dec 30, 2026, live same day): Standards
layout shell taken verbatim from standards.html; advertise content expressed
with the same .std classes. Idempotent: rebuilds advertise.html from
standards.html deterministically. No preview banner/notes, no public rates."""
import pathlib, re

ROOT = pathlib.Path.home() / "workspace/dtbrief-blog"
OUT = ROOT / "advertise.html"
s = (ROOT / "standards.html").read_text()

# --- head: Advertise title/meta/canonical ---
s = s.replace("<title>Standards — Daily Tech Briefing</title>",
              "<title>Advertise — Daily Tech Briefing</title>")
s = s.replace('content="Standards — Daily Tech Briefing"',
              'content="Advertise — Daily Tech Briefing"')
s = s.replace('<meta property="og:url" content="https://dtbrief.com/standards.html" />',
              '<meta property="og:url" content="https://dtbrief.com/advertise.html" />')
s = s.replace('<link rel="canonical" href="https://dtbrief.com/standards.html" />',
              '<link rel="canonical" href="https://dtbrief.com/advertise.html" />')
desc = ("Sponsor the Daily Tech Briefing: reach professionals, students and "
        "small-business owners who want tech news in plain English. Honest "
        "founding-stage numbers, labeled placements, no say in coverage.")
s = re.sub(r'(<meta name="description" content=")[^"]*(")',
           lambda m: m.group(1) + desc + m.group(2), s)
s = re.sub(r'(<meta property="og:description" content=")[^"]*(")',
           lambda m: m.group(1) + desc + m.group(2), s)

# --- advertise CSS appended to the Standards .std stylesheet ---
adv_css = """
/* Advertise additions Dec 30, 2026 */
.std-cta{margin:26px 0 0;display:flex;flex-wrap:wrap;gap:14px;align-items:center}
.std-cta .std-btn{margin-top:0}
.std-cta .std-sub{margin:0}
.adv-stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:16px;margin-top:24px}
.adv-stat{background:var(--panel);border:1px solid var(--line-soft);border-radius:18px;padding:22px 22px 18px}
.adv-stat .big{font-size:clamp(26px,3.4vw,34px);font-weight:800;letter-spacing:-0.02em;color:var(--ink);line-height:1.1}
.adv-stat .lbl{font-size:13px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:var(--red);margin:0 0 8px}
.adv-stat p{font-size:15px;margin:8px 0 0;color:var(--ink-2)}
"""
s = s.replace("</style>", adv_css + "</style>", 1)

CONTENT = """<!-- advertise-content -->
<div class="std">
  <div class="std-head">
    <p class="std-brandline">Daily Tech Briefing <span class="dot">&#9679;</span> dtbrief.com</p>
    <h1>Sponsor the Daily Tech Briefing</h1>
    <p class="std-lede">Reach professionals, students and small-business owners who want tech news in plain English.</p>
    <p class="std-updated">Numbers as of <time datetime="2026-12-30">December 2026</time> &middot; Edited by Francisco Medina</p>
    <p class="std-cta"><a class="std-btn" href="mailto:editor@dtbrief.com">Email us about sponsorship</a><span class="std-sub">editor@dtbrief.com</span></p>
  </div>

  <div class="std-summary" aria-label="Sponsorship in four lines">
    <ol>
      <li><span class="n">01</span><span>One labeled slot, where readers already are.</span></li>
      <li><span class="n">02</span><span>Real numbers, published below.</span></li>
      <li><span class="n">03</span><span>Founding pilot, priced for our size.</span></li>
      <li><span class="n">04</span><span>Sponsors never buy coverage.</span></li>
    </ol>
  </div>

  <nav class="std-jump" aria-label="On this page">
    <a href="#where">Where you appear</a><a href="#numbers">The numbers</a><a href="#founding">Founding sponsors</a><a href="#rule">Our rule</a><a href="#how">How it works</a>
  </nav>

  <section id="where">
    <div class="std-sec-head"><span class="std-sec-num">&sect;1</span><h2>Where you appear</h2></div>
    <p>DTBrief is a weekday tech-news property with four parts that reinforce each other: this site, a morning podcast, an email newsletter, and the Learning Center &mdash; a daily plain-English explainer on one technology from the day&rsquo;s news. Every placement is labeled as sponsorship, plainly, where the reader sees it.</p>
    <div class="std-split">
      <div class="std-card"><h3>Newsletter</h3><p>One labeled slot in the weekday email &mdash; the 8&ndash;10 stories that matter, in plain English, in inboxes by 7 AM.</p></div>
      <div class="std-card"><h3>Podcast</h3><p>One sponsor read in the daily episode, about 11 minutes, on Spotify, Apple Podcasts and Amazon Music.</p></div>
      <div class="std-card"><h3>Site</h3><p>One labeled placement beside the briefing on dtbrief.com, updated every weekday morning.</p></div>
      <div class="std-card"><h3>Learning Center</h3><p>One labeled sponsor on a week of lessons &mdash; offered as a founding add-on while the library builds.</p></div>
    </div>
  </section>

  <section id="numbers">
    <div class="std-sec-head"><span class="std-sec-num">&sect;2</span><h2>The numbers, as of December 2026</h2></div>
    <p>We are small, early, and priced accordingly. These are our real numbers &mdash; we don&rsquo;t publish inflated figures, and we&rsquo;d rather you know exactly what you&rsquo;re buying.</p>
    <div class="adv-stats">
      <div class="adv-stat"><p class="lbl">Site</p><div class="big">&gt;1,400</div><p>visits in December, and &gt;3,000 page views.</p></div>
      <div class="adv-stat"><p class="lbl">Newsletter</p><div class="big">3</div><p>active subscribers on the founding list; our first outside subscriber joined December 23.</p></div>
      <div class="adv-stat"><p class="lbl">Podcast</p><div class="big">4&ndash;8</div><p>plays per episode; 358 plays all time as of December 12.</p></div>
      <div class="adv-stat"><p class="lbl">YouTube</p><div class="big">79</div><p>lesson videos published; 9 subscribers on the Learning Center channel.</p></div>
      <div class="adv-stat"><p class="lbl">Social</p><div class="big">7 + 2</div><p>followers on Instagram and Facebook as of December 29.</p></div>
    </div>
    <p class="std-model"><strong>Why publish numbers this small?</strong> Because a founding sponsor is buying early position at an early price &mdash; and because honesty about audience size is the same honesty we apply to the news.</p>
  </section>

  <section id="founding">
    <div class="std-sec-head"><span class="std-sec-num">&sect;3</span><h2>Founding sponsors</h2></div>
    <p>A limited number of founding spots are open. Start with a short pilot across the newsletter, podcast and site, see the results report, and decide from real data. Rates are shared by email &mdash; tell us your goal and we&rsquo;ll send numbers and a rate.</p>
    <p class="std-pull">Founding sponsors lock their rate: it stays fixed for six months.</p>
  </section>

  <section id="rule">
    <div class="std-sec-head"><span class="std-sec-num">&sect;4</span><h2>Our rule</h2></div>
    <p><strong>Sponsors are always labeled and have no say in coverage.</strong> A sponsor does not approve editorial copy, choose headlines, or kill a story. That rule is written down in our <a href="https://dtbrief.com/ethics.html">Code of Ethics</a> and our <a href="https://dtbrief.com/standards.html">Standards</a> &mdash; the same pages our readers hold us to.</p>
  </section>

  <section id="how">
    <div class="std-sec-head"><span class="std-sec-num">&sect;5</span><h2>How it works</h2></div>
    <div class="std-split">
      <div class="std-card"><h3>1. Tell us your goal</h3><p>Email <a href="mailto:editor@dtbrief.com">editor@dtbrief.com</a> with what you&rsquo;re promoting and who you want to reach.</p></div>
      <div class="std-card"><h3>2. We send numbers and a rate</h3><p>Current audience numbers straight from our analytics, and a founding pilot rate to match.</p></div>
      <div class="std-card"><h3>3. You approve the wording</h3><p>Nothing runs until you&rsquo;ve seen and approved the exact sponsor copy.</p></div>
      <div class="std-card"><h3>4. You get a results report</h3><p>After the pilot: what ran, where, and what it delivered &mdash; so the next decision is based on data.</p></div>
    </div>
    <div class="std-editor">
      <div class="std-card"><h3>Francisco Medina</h3><p>DTBrief has one human editor. Sponsorship questions go to Francisco directly &mdash; no agency, no rate-card games.</p><p><strong>No noise, just signal.</strong></p></div>
      <div class="std-card"><h3>Start a pilot</h3><p>Tell us your goal and we&rsquo;ll reply with numbers and a founding rate.</p><a class="std-btn" href="mailto:editor@dtbrief.com">Email us about sponsorship</a><p><a href="/press/dtbrief-media-kit.pdf" download>Media kit (PDF)</a> &mdash; one page to forward internally.</p></div>
    </div>
  </section>

  <div class="std-foot"><span><span class="nm">Advertise</span> &middot; Daily Tech Briefing</span><span>Numbers as of December 2026</span></div>
</div>
<!-- /advertise-content -->"""

s = re.sub(r"<!-- standards-content -->.*?<!-- /standards-content -->",
           lambda m: CONTENT, s, flags=re.S)

# newsletter band: both AI voices (consistent with Standards/Ethics)
s = s.replace("Melody and Ted discuss the week.",
              "Melody and Ted (both AI voices) discuss the week.")

# drop stray </div> inherited from the Standards shell (after newsletter article)
s = s.replace("</article>\n    </div>\n\n    <!-- site-footer -->",
              "</article>\n\n    <!-- site-footer -->", 1)

OUT.write_text(s)
print("advertise.html", len(s))
