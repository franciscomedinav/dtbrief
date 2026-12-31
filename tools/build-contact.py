#!/usr/bin/env python3
"""Contact page (approved Dec 30, 2026, live same day): Standards layout
shell taken verbatim from standards.html. Form first, five message types
(News tip / Correction / Lesson idea / Business / Other), optional page
link for corrections, privacy note by the form, editor@dtbrief.com with
[Tip]/[Correction]/[Business] subject labels, Advertise + Press cards.
No business address (none yet). Idempotent."""
import pathlib, re

ROOT = pathlib.Path.home() / "workspace/dtbrief-blog"
OUT = ROOT / "contact.html"
s = (ROOT / "standards.html").read_text()

s = s.replace("<title>Standards — Daily Tech Briefing</title>",
              "<title>Contact — Daily Tech Briefing</title>")
s = s.replace('content="Standards — Daily Tech Briefing"',
              'content="Contact — Daily Tech Briefing"')
s = s.replace('<meta property="og:url" content="https://dtbrief.com/standards.html" />',
              '<meta property="og:url" content="https://dtbrief.com/contact.html" />')
s = s.replace('<link rel="canonical" href="https://dtbrief.com/standards.html" />',
              '<link rel="canonical" href="https://dtbrief.com/contact.html" />')
desc = ("Contact the Daily Tech Briefing: news tips, corrections, lesson "
        "ideas and business — the form reaches the editor.")
s = re.sub(r'(<meta name="description" content=")[^"]*(")',
           lambda m: m.group(1) + desc + m.group(2), s)
s = re.sub(r'(<meta property="og:description" content=")[^"]*(")',
           lambda m: m.group(1) + desc + m.group(2), s)

CONTENT = """<!-- contact-content -->
<div class="std">
  <div class="std-head">
    <p class="std-brandline">Daily Tech Briefing <span class="dot">&#9679;</span> dtbrief.com</p>
    <h1>Contact</h1>
    <p class="std-lede">Tips and corrections reach the editor. If a reply is needed, expect it within a couple of weekdays.</p>
    <p class="std-updated">Francisco Medina, Editor &middot; Haddonfield, New Jersey</p>
  </div>

  <nav class="std-jump" aria-label="Contact sections">
    <a href="#suggest">Send a message</a><a href="#email">Email</a><a href="#advertise-press">Advertise &amp; Press</a>
  </nav>

  <section id="suggest">
    <div class="std-sec-head"><span class="std-sec-num">01</span><h2>Send a message</h2></div>
    <p>What should we cover, explain, or fix? Send it here &mdash; the editor reads every message. Name and email are optional; leave an email only if you want a reply.</p>
    <style>
      .suggest-form { background: var(--panel); border: 1px solid var(--line-soft); border-radius: 18px; padding: 24px; margin: 24px 0 8px; }
      .suggest-form label { display: block; font-family: "IBM Plex Mono", monospace; font-size: 12px; font-weight: 600; letter-spacing: .1em; text-transform: uppercase; color: var(--ink-faint); margin: 0 0 7px; }
      .suggest-form select, .suggest-form textarea, .suggest-form input[type="text"], .suggest-form input[type="email"], .suggest-form input[type="url"] { width: 100%; font-family: "IBM Plex Sans", system-ui, sans-serif; font-size: 16px; padding: 12px 14px; border: 1px solid var(--line-soft); border-radius: 10px; background: var(--paper); color: var(--ink); margin: 0 0 16px; box-sizing: border-box; }
      .suggest-form textarea { min-height: 130px; resize: vertical; line-height: 1.55; }
      .suggest-form select:focus, .suggest-form textarea:focus, .suggest-form input:focus { outline: 2px solid var(--accent); outline-offset: 1px; }
      .suggest-row { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
      @media (max-width: 620px) { .suggest-row { grid-template-columns: 1fr; gap: 0; } }
      .suggest-btn { background: var(--accent); color: #0A0F1E; border: none; border-radius: 999px; padding: 13px 28px; font-family: "IBM Plex Sans", system-ui, sans-serif; font-size: 16px; font-weight: 700; cursor: pointer; }
      .suggest-btn:disabled { opacity: .55; cursor: wait; }
      .suggest-msg { font-size: 15.5px; margin: 14px 0 0; display: none; }
      .suggest-msg.ok { display: block; color: var(--accent); }
      .suggest-msg.err { display: block; color: #FF5A3C; }
      .suggest-hp { position: absolute; left: -9999px; width: 1px; height: 1px; opacity: 0; }
      .suggest-privacy { font-size: 14px; margin: 14px 0 0; }
    </style>
    <form class="suggest-form" id="suggest-form" novalidate>
      <label for="sg-type">Type</label>
      <select id="sg-type" name="type">
        <option value="tip">News tip</option>
        <option value="correction">Correction</option>
        <option value="lesson">Lesson idea</option>
        <option value="business">Business</option>
        <option value="other">Other</option>
      </select>
      <label for="sg-message">Your message</label>
      <textarea id="sg-message" name="message" maxlength="2000" required placeholder="One clear idea is plenty. A link helps."></textarea>
      <label for="sg-page-link">Page link (optional, for corrections)</label>
      <input type="url" id="sg-page-link" name="page_link" maxlength="500" placeholder="https://dtbrief.com/&hellip;">
      <div class="suggest-row">
        <div>
          <label for="sg-name">Name (optional)</label>
          <input type="text" id="sg-name" name="name" maxlength="100" autocomplete="name">
        </div>
        <div>
          <label for="sg-email">Email (optional, for a reply)</label>
          <input type="email" id="sg-email" name="email" autocomplete="email" placeholder="you@example.com">
        </div>
      </div>
      <input type="text" name="honeypot" class="suggest-hp" tabindex="-1" autocomplete="off" aria-hidden="true">
      <button type="submit" class="suggest-btn" id="sg-btn">Send message</button>
      <p class="suggest-privacy"><a href="privacy.html">See how we handle your details</a>.</p>
      <p class="suggest-msg" id="sg-msg" role="status" aria-live="polite"></p>
    </form>
    <script>
    (function () {
      var form = document.getElementById('suggest-form');
      if (!form) return;
      var btn = document.getElementById('sg-btn');
      var msg = document.getElementById('sg-msg');
      form.addEventListener('submit', function (e) {
        e.preventDefault();
        var message = document.getElementById('sg-message').value.trim();
        msg.className = 'suggest-msg';
        if (!message) {
          msg.textContent = 'Please write your message first.';
          msg.className = 'suggest-msg err';
          return;
        }
        btn.disabled = true;
        btn.textContent = 'Sending\\u2026';
        fetch('https://dtbrief-newsletter.dtbrief.workers.dev/suggest', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            type: document.getElementById('sg-type').value,
            message: message,
            page_link: document.getElementById('sg-page-link').value.trim(),
            name: document.getElementById('sg-name').value.trim(),
            email: document.getElementById('sg-email').value.trim(),
            page: location.pathname,
            honeypot: form.querySelector('[name="honeypot"]').value
          })
        }).then(function (r) { return r.json().catch(function () { return {}; }); })
          .then(function (d) {
            if (d && d.ok) {
              form.reset();
              msg.textContent = 'Got it \\u2014 thank you. The editor reads every message.';
              msg.className = 'suggest-msg ok';
            } else {
              msg.textContent = (d && d.error) ? d.error : 'Something went wrong. Please email editor@dtbrief.com instead.';
              msg.className = 'suggest-msg err';
            }
          }).catch(function () {
            msg.textContent = 'Could not send right now. Please email editor@dtbrief.com instead.';
            msg.className = 'suggest-msg err';
          }).finally(function () {
            btn.disabled = false;
            btn.textContent = 'Send message';
          });
      });
    })();
    </script>
  </section>

  <section id="email">
    <div class="std-sec-head"><span class="std-sec-num">02</span><h2>Email</h2></div>
    <p>Prefer email? Write to <a href="mailto:editor@dtbrief.com">editor@dtbrief.com</a> and put the route in your subject line:</p>
    <ul class="std-rules">
      <li><strong>[Tip]</strong> &mdash; something we should cover. Send the link and one line about why it matters. We read every tip, though we can&rsquo;t reply to all of them or promise coverage.</li>
      <li><strong>[Correction]</strong> &mdash; something we got wrong. Include the page link; we check the claim against the original source, fix the page in place, and add a note saying what changed.</li>
      <li><strong>[Business]</strong> &mdash; sponsorships, partnerships and everything else business.</li>
    </ul>
    <p class="std-model">This is a small, human-directed newsroom with AI help, not a call center. If a reply is needed, expect it within a couple of weekdays.</p>
  </section>

  <section id="advertise-press">
    <div class="std-sec-head"><span class="std-sec-num">03</span><h2>Advertise &amp; Press</h2></div>
    <div class="std-split">
      <div class="std-card">
        <h3>Advertise</h3>
        <p>Founding sponsor spots across the newsletter, podcast, site and Learning Center &mdash; honest numbers, always labeled.</p>
        <p style="margin-top:14px"><a class="std-btn" href="advertise.html">Sponsor the Briefing</a></p>
      </div>
      <div class="std-card">
        <h3>Press &amp; Media</h3>
        <p>Boilerplate, downloads, and how DTBrief is made &mdash; press releases and embargoed news welcome, written Q&amp;A preferred.</p>
        <p style="margin-top:14px"><a class="std-btn" href="press/">Press page</a></p>
      </div>
    </div>
  </section>

  <div class="std-foot"><span><span class="nm">Contact</span> &middot; Daily Tech Briefing</span><span>editor@dtbrief.com</span></div>
</div>
<!-- /contact-content -->"""

s = re.sub(r"<!-- standards-content -->.*?<!-- /standards-content -->",
           lambda m: CONTENT, s, flags=re.S)

s = s.replace("Melody and Ted discuss the week.",
              "Melody and Ted (both AI voices) discuss the week.")
s = s.replace("</article>\n    </div>\n\n    <!-- site-footer -->",
              "</article>\n\n    <!-- site-footer -->", 1)

OUT.write_text(s)
print("contact.html", len(s))
