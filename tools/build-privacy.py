#!/usr/bin/env python3
"""Privacy Policy page (approved Dec 30, 2026, live same day): Standards
layout shell taken verbatim from standards.html; privacy content expressed
with the same .std classes. Newsletter is our own system on Cloudflare,
sent through Amazon SES, with no open/click tracking apart from the two
disclosed exceptions. Idempotent: rebuilds privacy.html from
standards.html deterministically. No preview banner/badges."""
import pathlib, re

ROOT = pathlib.Path.home() / "workspace/dtbrief-blog"
OUT = ROOT / "privacy.html"
s = (ROOT / "standards.html").read_text()

# --- head: Privacy title/meta/canonical ---
s = s.replace("<title>Standards — Daily Tech Briefing</title>",
              "<title>Privacy Policy — Daily Tech Briefing</title>")
s = s.replace('content="Standards — Daily Tech Briefing"',
              'content="Privacy Policy — Daily Tech Briefing"')
s = s.replace('<meta property="og:url" content="https://dtbrief.com/standards.html" />',
              '<meta property="og:url" content="https://dtbrief.com/privacy.html" />')
s = s.replace('<link rel="canonical" href="https://dtbrief.com/standards.html" />',
              '<link rel="canonical" href="https://dtbrief.com/privacy.html" />')
desc = ("How dtbrief.com handles data: privacy-first analytics, a newsletter "
        "run on our own system, no data sold and no ad trackers.")
s = re.sub(r'(<meta name="description" content=")[^"]*(")',
           lambda m: m.group(1) + desc + m.group(2), s)
s = re.sub(r'(<meta property="og:description" content=")[^"]*(")',
           lambda m: m.group(1) + desc + m.group(2), s)

CONTENT = """<!-- privacy-content -->
<div class="std">
  <div class="std-head">
    <p class="std-brandline">Daily Tech Briefing <span class="dot">&#9679;</span> dtbrief.com</p>
    <h1>Privacy Policy</h1>
    <p class="std-lede">The short version: we collect as little as we can, we sell nothing, and there are no ad trackers on this site.</p>
    <p class="std-updated">Updated <time datetime="2026-12-30">December 30, 2026</time> &middot; Francisco Medina, Editor</p>
  </div>

  <nav class="std-jump" aria-label="Privacy sections">
    <a href="#who-we-are">Who we are</a><a href="#analytics">Analytics</a><a href="#newsletter">Newsletter</a><a href="#messages">Messages</a><a href="#retention">Retention</a><a href="#your-choices">Your choices</a><a href="#embedded-media">Embedded media</a><a href="#what-we-never-do">What we never do</a>
  </nav>

  <section id="who-we-are">
    <div class="std-sec-head"><span class="std-sec-num">01</span><h2>Who we are</h2></div>
    <p>Daily Tech Briefing (dtbrief.com) is published by Francisco Medina in Haddonfield, New Jersey. Questions about this policy, or about your data, go to <a href="mailto:editor@dtbrief.com">editor@dtbrief.com</a>.</p>
  </section>

  <section id="analytics">
    <div class="std-sec-head"><span class="std-sec-num">02</span><h2>Analytics</h2></div>
    <p>Reading the site collects almost nothing. We use Cloudflare Web Analytics to see how many people visit and which pages they read. It is privacy-first analytics: it does not use cookies to follow you around the web and it does not build a profile of you. We get aggregate numbers &mdash; visits, popular pages, rough geography &mdash; not a list of who you are.</p>
  </section>

  <section id="newsletter">
    <div class="std-sec-head"><span class="std-sec-num">03</span><h2>The newsletter</h2></div>
    <p>If you subscribe to the email newsletter, your email address is stored in our own newsletter system on Cloudflare, and email is sent through Amazon SES. We use it only to send you the Daily Tech Briefing and related updates from this publication. Every email carries a one-click unsubscribe, and unsubscribing removes you from the list. You can subscribe at <a href="https://dtbrief.com/subscribe/">dtbrief.com/subscribe</a>.</p>
    <p><strong>We do not track whether you open our emails, and we do not track the links you click in them</strong> &mdash; with two exceptions, stated plainly:</p>
    <ul class="std-rules">
      <li><strong>Welcome-email choices.</strong> The welcome email asks you to vote for a lesson topic and offers the Atlas download. Clicking one of those links records that choice together with your subscriber email address, so we know which lesson readers picked and who asked for the download.</li>
      <li><strong>Sponsor-strip clicks on the site.</strong> When a sponsor strip appears on the website, clicks on it are counted anonymously &mdash; the sponsor slug, the page, and the time &mdash; so we can report honest totals. That count is not tied to you or your email address.</li>
    </ul>
  </section>

  <section id="messages">
    <div class="std-sec-head"><span class="std-sec-num">04</span><h2>Messages you send us</h2></div>
    <p>The suggestion form on our contact page sends us the type of message, the message itself, and &mdash; only if you choose to add them &mdash; your name and email address. To keep the form from being abused, we keep a hashed form of your IP address for rate limiting; the hash does not identify you. We use what you send only to reply to you and to consider your suggestion.</p>
  </section>

  <section id="retention">
    <div class="std-sec-head"><span class="std-sec-num">05</span><h2>Retention</h2></div>
    <p>Your newsletter email address is kept until you unsubscribe, and is deleted within 30 days after you do. Messages you send us through the suggestion form are kept for 12 months, then deleted.</p>
  </section>

  <section id="your-choices">
    <div class="std-sec-head"><span class="std-sec-num">06</span><h2>Your choices</h2></div>
    <p>You can ask to see, correct, or delete the personal information we hold about you &mdash; your newsletter address or a message you sent us. Email <a href="mailto:editor@dtbrief.com">editor@dtbrief.com</a> and we will handle it. You can also unsubscribe from the newsletter at any time with the one-click link in every email.</p>
  </section>

  <section id="embedded-media">
    <div class="std-sec-head"><span class="std-sec-num">07</span><h2>Embedded media</h2></div>
    <p>Pages on this site embed players from Spotify, Apple Podcasts, and YouTube (through youtube-nocookie) so you can listen and watch without leaving the site. Those players are served by Spotify, Apple, and Google, and when you use them they may set their own cookies and collect usage data under their own privacy policies.</p>
  </section>

  <section id="what-we-never-do">
    <div class="std-sec-head"><span class="std-sec-num">08</span><h2>What we never do</h2></div>
    <p>We do not sell personal information. We do not run third-party advertising trackers. This site itself sets no tracking cookies. If any of that ever changes, this page will be updated first, with a new date at the top.</p>
    <p class="std-model"><strong>Questions?</strong> Anything about privacy: <a href="mailto:editor@dtbrief.com">editor@dtbrief.com</a>.</p>
  </section>

  <div class="std-foot"><span><span class="nm">Privacy Policy</span> &middot; Daily Tech Briefing</span><span>Updated: December 30, 2026</span></div>
</div>
<!-- /privacy-content -->"""

s = re.sub(r"<!-- standards-content -->.*?<!-- /standards-content -->",
           lambda m: CONTENT, s, flags=re.S)

# newsletter band: both AI voices (consistent with Ethics/Standards)
s = s.replace("Melody and Ted discuss the week.",
              "Melody and Ted (both AI voices) discuss the week.")

# drop stray </div> inherited from the Standards shell (after newsletter article)
s = s.replace("</article>\n    </div>\n\n    <!-- site-footer -->",
              "</article>\n\n    <!-- site-footer -->", 1)

OUT.write_text(s)
print("privacy.html", len(s))
