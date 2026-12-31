#!/usr/bin/env python3
"""Terms of Use page (approved Dec 30, 2026, live same day): Standards
layout shell taken verbatim from standards.html; terms content expressed
with the same .std classes. Keeps the substance of the previous terms and
adds sponsor/affiliate labeling consistent with Ethics/Advertise.
Idempotent: rebuilds terms.html from standards.html deterministically.
No preview banner/badges."""
import pathlib, re

ROOT = pathlib.Path.home() / "workspace/dtbrief-blog"
OUT = ROOT / "terms.html"
s = (ROOT / "standards.html").read_text()

# --- head: Terms title/meta/canonical ---
s = s.replace("<title>Standards — Daily Tech Briefing</title>",
              "<title>Terms of Use — Daily Tech Briefing</title>")
s = s.replace('content="Standards — Daily Tech Briefing"',
              'content="Terms of Use — Daily Tech Briefing"')
s = s.replace('<meta property="og:url" content="https://dtbrief.com/standards.html" />',
              '<meta property="og:url" content="https://dtbrief.com/terms.html" />')
s = s.replace('<link rel="canonical" href="https://dtbrief.com/standards.html" />',
              '<link rel="canonical" href="https://dtbrief.com/terms.html" />')
desc = ("The terms for reading and listening at dtbrief.com: summaries of "
        "third-party reporting, not professional advice, sources always "
        "linked, sponsors and affiliate links labeled.")
s = re.sub(r'(<meta name="description" content=")[^"]*(")',
           lambda m: m.group(1) + desc + m.group(2), s)
s = re.sub(r'(<meta property="og:description" content=")[^"]*(")',
           lambda m: m.group(1) + desc + m.group(2), s)

CONTENT = """<!-- terms-content -->
<div class="std">
  <div class="std-head">
    <p class="std-brandline">Daily Tech Briefing <span class="dot">&#9679;</span> dtbrief.com</p>
    <h1>Terms of Use</h1>
    <p class="std-lede">Plain-English terms for a plain-English news site.</p>
    <p class="std-updated">Updated <time datetime="2026-12-30">December 30, 2026</time> &middot; Francisco Medina, Editor</p>
  </div>

  <nav class="std-jump" aria-label="Terms sections">
    <a href="#what-this-site-is">What this site is</a><a href="#summaries-and-sources">Summaries &amp; sources</a><a href="#not-professional-advice">Not professional advice</a><a href="#accuracy">Accuracy</a><a href="#trademarks">Trademarks</a><a href="#ai-assisted">AI-assisted</a><a href="#sponsors-and-affiliates">Sponsors &amp; affiliates</a><a href="#links-and-sharing">Links &amp; sharing</a>
  </nav>

  <section id="what-this-site-is">
    <div class="std-sec-head"><span class="std-sec-num">01</span><h2>What this site is</h2></div>
    <p>Daily Tech Briefing summarizes and explains the day&rsquo;s technology news in plain English, as a website, a podcast, and a newsletter. The reporting we build on belongs to the outlets that produced it.</p>
  </section>

  <section id="summaries-and-sources">
    <div class="std-sec-head"><span class="std-sec-num">02</span><h2>Summaries and sources</h2></div>
    <p>Every post links to the original reporting it is based on, and that original is the authoritative version. Our summaries, headlines, and explanations are written for this site; if our version and the original ever differ, trust the original &mdash; and tell us, so we can fix ours.</p>
  </section>

  <section id="not-professional-advice">
    <div class="std-sec-head"><span class="std-sec-num">03</span><h2>Not professional advice</h2></div>
    <p>Everything here is general information about technology and business news. It is not financial, investment, legal, medical, or any other kind of professional advice, and it should not be relied on as such. Talk to a qualified professional about decisions that matter.</p>
  </section>

  <section id="accuracy">
    <div class="std-sec-head"><span class="std-sec-num">04</span><h2>Accuracy and corrections</h2></div>
    <p>We work to be accurate, and when we get something wrong we fix it in place with a note &mdash; see the corrections route on our <a href="https://dtbrief.com/contact.html">Contact page</a> and our <a href="https://dtbrief.com/standards.html">Standards</a>. But news moves fast, and details can change after publication. We do not guarantee that every page is complete or current at the moment you read it.</p>
  </section>

  <section id="trademarks">
    <div class="std-sec-head"><span class="std-sec-num">05</span><h2>Trademarks and names</h2></div>
    <p>Company names, product names, and logos mentioned here belong to their respective owners. Mentioning them does not imply endorsement of this site, and nothing here should be read as an endorsement of any company or product by us.</p>
  </section>

  <section id="ai-assisted">
    <div class="std-sec-head"><span class="std-sec-num">06</span><h2>AI-assisted, human-directed</h2></div>
    <p>This publication is AI-assisted and human-directed: Melody and Ted, the voices you hear on the podcast, are AI voices, and software helps draft and produce the site. Editorial decisions &mdash; what to cover, what to emphasize, what to correct &mdash; are human decisions. We say so openly, here and on our <a href="https://dtbrief.com/standards.html">Standards page</a>.</p>
  </section>

  <section id="sponsors-and-affiliates">
    <div class="std-sec-head"><span class="std-sec-num">07</span><h2>Sponsors and affiliate links</h2></div>
    <p>Sponsors are labeled as sponsors, plainly, where you see them &mdash; never disguised as editorial. A sponsor has no say in our coverage: sponsors do not approve editorial copy, choose headlines, or kill a story. Affiliate links are labeled as affiliate links, and we say what we earn when you use one.</p>
    <p>The full rules are in our <a href="https://dtbrief.com/ethics.html">Editor&rsquo;s Code of Ethics</a>; how sponsorship works is on our <a href="https://dtbrief.com/advertise.html">Advertise page</a>.</p>
  </section>

  <section id="links-and-sharing">
    <div class="std-sec-head"><span class="std-sec-num">08</span><h2>Links and sharing</h2></div>
    <p>Links to third-party sites are provided as sources and for convenience. We do not control those sites and are not responsible for their content; a link is not an endorsement. You are welcome to read, listen, and share links to our pages freely &mdash; please link rather than copy whole posts.</p>
    <p class="std-model"><strong>Questions about these terms?</strong> Email <a href="mailto:editor@dtbrief.com">editor@dtbrief.com</a>.</p>
  </section>

  <div class="std-foot"><span><span class="nm">Terms of Use</span> &middot; Daily Tech Briefing</span><span>Updated: December 30, 2026</span></div>
</div>
<!-- /terms-content -->"""

s = re.sub(r"<!-- standards-content -->.*?<!-- /standards-content -->",
           lambda m: CONTENT, s, flags=re.S)

# newsletter band: both AI voices (consistent with Ethics/Standards)
s = s.replace("Melody and Ted discuss the week.",
              "Melody and Ted (both AI voices) discuss the week.")

# drop stray </div> inherited from the Standards shell (after newsletter article)
s = s.replace("</article>\n    </div>\n\n    <!-- site-footer -->",
              "</article>\n\n    <!-- site-footer -->", 1)

OUT.write_text(s)
print("terms.html", len(s))
