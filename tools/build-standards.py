#!/usr/bin/env python3
"""Standards page (approved preview Dec 30, 2026): replace the article
content + page CSS in standards.html with the preview exactly, inside
site chrome. Idempotent via markers."""
import re, pathlib
P = pathlib.Path(__file__).resolve().parent.parent / "standards.html"
s = P.read_text()

CSS = """<style>
/* Standards preview Dec 30, 2026 — scoped .std-* */
.std{--bg:#0a0e14;--bg-raise:#101623;--panel:#121a2a;--ink:#eef2f8;--ink-2:#b7c2d4;--ink-3:#7e8ca3;--line:#22304a;--line-soft:#1a2539;--accent:#4da3ff;--accent-ink:#0a0e14;--red:#ff5147;--amber:#ffb340;--green:#3ddc84;--chip:#182238;--shadow:0 18px 50px rgba(0,0,0,.45);
font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",Roboto,Helvetica,Arial,sans-serif;font-size:17px;line-height:1.65;color:var(--ink);max-width:1080px;margin:0 auto;padding:0 24px}
:root[data-theme="light"] .std{--bg:#f5f5f7;--bg-raise:#ffffff;--panel:#ffffff;--ink:#1d1d1f;--ink-2:#424245;--ink-3:#6e6e73;--line:#d2d2d7;--line-soft:#e8e8ed;--accent:#0066cc;--accent-ink:#ffffff;--red:#d70015;--amber:#b25e00;--green:#0a7d3b;--chip:#ececf0;--shadow:0 14px 40px rgba(0,0,0,.08)}
.std *{box-sizing:border-box}
.std ::selection{background:var(--accent);color:var(--accent-ink)}
.std a{color:var(--accent);text-decoration:none}
.std a:hover{text-decoration:underline}
.std-head{padding-top:56px}
.std-brandline{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12.5px;letter-spacing:.22em;text-transform:uppercase;color:var(--ink-3);margin:0 0 14px}
.std-brandline .dot{color:var(--red)}
.std h1{font-size:clamp(44px,7vw,72px);font-weight:800;line-height:1.02;letter-spacing:-0.03em;margin:0 0 16px;color:var(--ink)}
.std-lede{font-size:clamp(18px,2.4vw,21px);color:var(--ink-2);max-width:42em;margin:0 0 14px}
.std-updated{font-size:14px;color:var(--ink-3);margin:0}
.std-updated time{color:var(--ink-2);font-weight:600}
.std-summary{margin-top:36px;border-top:2px solid var(--ink)}
.std-summary ol{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:1fr 1fr}
.std-summary li{display:flex;gap:18px;padding:22px 28px 22px 4px;border-bottom:1px solid var(--line-soft);font-size:clamp(19px,2.6vw,24px);font-weight:700;letter-spacing:-0.015em;line-height:1.3;color:var(--ink)}
.std-summary li:nth-child(odd){border-right:1px solid var(--line-soft)}
.std-summary li:nth-child(even){padding-left:28px}
.std-summary .n{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:13px;font-weight:600;color:var(--red);letter-spacing:.08em;padding-top:6px}
.std-jump{position:sticky;top:0;z-index:20;margin:28px -24px 0;padding:12px 24px;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);border-bottom:1px solid var(--line-soft);display:flex;flex-wrap:wrap;gap:8px}
.std-jump a{display:inline-flex;align-items:center;min-height:38px;padding:7px 16px;border-radius:999px;background:var(--chip);color:var(--ink);font-size:14.5px;font-weight:600}
.std-jump a:hover{background:var(--accent);color:var(--accent-ink);text-decoration:none}
.std section{padding:52px 0 6px;scroll-margin-top:76px}
.std-sec-head{display:flex;align-items:baseline;gap:16px;flex-wrap:wrap}
.std-sec-num{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:13px;font-weight:700;letter-spacing:.1em;color:var(--red)}
.std h2{font-size:clamp(28px,4vw,38px);font-weight:800;letter-spacing:-0.025em;line-height:1.12;margin:0;color:var(--ink)}
.std section p{color:var(--ink-2);max-width:46em;margin:14px 0}
.std section p strong,.std li strong{color:var(--ink)}
.std-sub{font-size:15px;color:var(--ink-3)}
.std-donts{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:24px}
.std-card{background:var(--panel);border:1px solid var(--line-soft);border-radius:18px;padding:24px 24px 20px}
.std-x{display:flex;align-items:center;justify-content:center;width:30px;height:30px;border:1.5px solid var(--red);border-radius:50%;color:var(--red);font-size:15px;font-weight:700;margin-bottom:14px}
.std-card h3{font-size:19px;letter-spacing:-0.01em;margin:0 0 8px;color:var(--ink)}
.std-card p{font-size:15.5px;margin:0}
.std-outlets{list-style:none;display:flex;flex-wrap:wrap;gap:8px;margin:20px 0 4px;padding:0}
.std-outlets li{padding:7px 14px;border:1px solid var(--line);border-radius:999px;font-size:14.5px;font-weight:600;color:var(--ink-2);background:var(--bg-raise)}
.std-rules{list-style:none;max-width:52em;margin:20px 0 0;padding:0}
.std-rules li{position:relative;padding:16px 0 16px 34px;border-top:1px solid var(--line-soft);color:var(--ink-2)}
.std-rules li::before{content:"";position:absolute;left:4px;top:27px;width:14px;height:2px;background:var(--accent)}
.std-demo{margin-top:24px;border-radius:14px;border:1px solid var(--line);box-shadow:var(--shadow);overflow:hidden}
.std-demo-bar{background:var(--red);color:#fff;padding:9px 18px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px}
.std-demo-bar .b{font-size:12.5px;font-weight:800;letter-spacing:.18em;text-transform:uppercase}
.std-demo-bar .v{font-weight:600;letter-spacing:.02em;opacity:.92;font-size:14px}
.std-demo-body{background:var(--panel);padding:18px;display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.std-demo-body .lbl{font-size:13.5px;color:var(--ink-3)}
.std-tag{font-size:12.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;padding:5px 12px;border-radius:999px;border:1px solid}
.std-tag.dev{color:var(--amber);border-color:var(--amber)}
.std-tag.upd{color:var(--accent);border-color:var(--accent)}
.std-tag.res{color:var(--green);border-color:var(--green)}
.std-pull{margin-top:28px;padding-left:22px;border-left:3px solid var(--red);font-size:clamp(20px,3vw,26px);font-weight:700;letter-spacing:-0.015em;line-height:1.35;color:var(--ink)!important;max-width:34em}
.std-split{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:24px}
.std-split .std-card{padding:24px}
.std-split h3{font-size:18px}
.std-who{font-size:13px;color:var(--ink-3);margin:0 0 6px}
.std-split ul{list-style:none;margin:0;padding:0}
.std-split li{position:relative;font-size:15.5px;color:var(--ink-2);padding:10px 0 10px 26px;border-top:1px solid var(--line-soft)}
.std-split li:first-child{border-top:none}
.std-split li::before{content:"\\2192";position:absolute;left:2px;color:var(--accent)}
.std-voices{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:16px}
.std-voice{border:1px solid var(--line);border-radius:18px;padding:22px 24px;background:var(--bg-raise);display:flex;gap:18px}
.std-wave{display:flex;align-items:center;gap:3px;height:34px;flex:none;margin-top:4px}
.std-wave i{display:block;width:3.5px;border-radius:2px;background:var(--accent)}
.std-voice h3{font-size:20px;margin:0 0 6px;color:var(--ink)}
.std-ai-badge{display:inline-block;font-size:11px;font-weight:800;letter-spacing:.12em;background:var(--accent);color:var(--accent-ink);padding:3px 8px;border-radius:999px;margin-left:8px;vertical-align:3px}
.std-voice p{font-size:15px;margin:0}
.std-model{margin-top:22px;padding:20px 24px;border-radius:18px;background:var(--chip);color:var(--ink-2);font-size:16px;max-width:none!important}
.std-model strong{color:var(--ink)}
.std-log{margin-top:28px;border-top:2px solid var(--ink)}
.std-log-entry{display:grid;grid-template-columns:170px 1fr;gap:28px;padding:24px 0;border-bottom:1px solid var(--line-soft)}
.std-log-date{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:13.5px;font-weight:700;color:var(--red);letter-spacing:.04em}
.std-log-entry h3{font-size:18.5px;letter-spacing:-0.01em;margin:0 0 8px;color:var(--ink)}
.std-log-entry p{font-size:15.5px;max-width:48em;margin:0}
.std-editor{display:grid;grid-template-columns:1.2fr 0.8fr;gap:16px;margin-top:24px}
.std-editor .std-card{padding:26px;display:flex;flex-direction:column}
.std-editor h3{font-size:20px;margin-bottom:10px}
.std-editor p{font-size:15.5px;margin:0 0 12px}
.std-btn{margin-top:auto;align-self:flex-start;display:inline-flex;align-items:center;min-height:42px;padding:9px 20px;border-radius:999px;background:var(--accent);color:var(--accent-ink)!important;font-weight:700;font-size:15px}
.std-btn:hover{opacity:.88;text-decoration:none}
.std-foot{margin-top:72px;border-top:1px solid var(--line-soft);padding:28px 0 36px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:16px;font-size:14px;color:var(--ink-3)}
.std-foot .nm{color:var(--ink-2);font-weight:700}
@media (max-width:720px){
.std{padding:0 18px}
.std-head{padding-top:40px}
.std-summary ol,.std-donts,.std-split,.std-voices,.std-editor{grid-template-columns:1fr}
.std-summary li{padding:18px 4px}
.std-summary li:nth-child(odd){border-right:none}
.std-summary li:nth-child(even){padding-left:4px}
.std-jump{margin:28px -18px 0;padding:12px 18px}
.std section{padding-top:44px}
.std-log-entry{grid-template-columns:1fr;gap:8px}
}
</style>"""

CONTENT = """<!-- standards-content -->
<div class="std">
  <div class="std-head">
    <p class="std-brandline">Daily Tech Briefing <span class="dot">&#9679;</span> dtbrief.com</p>
    <h1>Standards</h1>
    <p class="std-lede">How DTBrief picks stories, checks them, discloses its AI, and fixes its mistakes &mdash; in plain language, with the editor&rsquo;s name on it.</p>
    <p class="std-updated">Last updated: <time datetime="2026-12-30">December 30, 2026</time></p>
  </div>

  <div class="std-summary" aria-label="Standards in four lines">
    <ol>
      <li><span class="n">01</span><span>We use major sources.</span></li>
      <li><span class="n">02</span><span>We check originals when we can.</span></li>
      <li><span class="n">03</span><span>We disclose our AI.</span></li>
      <li><span class="n">04</span><span>We fix mistakes openly.</span></li>
    </ol>
  </div>

  <nav class="std-jump" aria-label="On this page">
    <a href="#sources">Sources</a><a href="#verification">Verification</a><a href="#breaking">Breaking</a><a href="#ai">AI</a><a href="#corrections">Corrections</a><a href="#independence">Independence</a>
  </nav>

  <section id="independence">
    <div class="std-sec-head"><span class="std-sec-num">&sect;1</span><h2>What we don&rsquo;t do</h2></div>
    <p class="std-sub">Independence, stated first because it is the fastest way to judge us.</p>
    <div class="std-donts">
      <div class="std-card"><span class="std-x" aria-hidden="true">&#10005;</span><h3>No pay-for-coverage</h3><p>Nobody can buy a story, a mention, or a kinder angle in the briefing. Coverage is earned by news value alone.</p></div>
      <div class="std-card"><span class="std-x" aria-hidden="true">&#10005;</span><h3>No sponsored stories dressed as news</h3><p>Sponsorships are labeled as sponsorships, plainly, where the reader sees them &mdash; never disguised as editorial.</p></div>
      <div class="std-card"><span class="std-x" aria-hidden="true">&#10005;</span><h3>No invented quotes, numbers, or links</h3><p>If we didn&rsquo;t read it in a source, it doesn&rsquo;t appear in DTBrief. Nothing is filled in to make a story sound complete.</p></div>
      <div class="std-card"><span class="std-x" aria-hidden="true">&#10005;</span><h3>No untraceable facts</h3><p>If a fact can&rsquo;t be traced to a source we can link, it doesn&rsquo;t run.</p></div>
    </div>
  </section>

  <section id="sources">
    <div class="std-sec-head"><span class="std-sec-num">&sect;2</span><h2>Where stories come from</h2></div>
    <p>Every weekday we scan the major outlets covering technology:</p>
    <ul class="std-outlets"><li>Reuters</li><li>Associated Press</li><li>TechCrunch</li><li>The Verge</li><li>Bloomberg</li><li>Ars Technica</li><li>Wired</li><li>The Information</li></ul>
    <p>A story makes the briefing when it would <strong>change what a reasonable reader thinks about where technology is heading</strong> &mdash; not because it is loud. Volume is not news value, and a story everyone is shouting about still has to earn its place.</p>
  </section>

  <section id="verification">
    <div class="std-sec-head"><span class="std-sec-num">&sect;3</span><h2>How we check</h2></div>
    <ul class="std-rules">
      <li><strong>The top story is checked against original material</strong> &mdash; the company announcement, the filing, the official statement, the interview, the bill text &mdash; not just other outlets&rsquo; summaries of it.</li>
      <li>When primary material isn&rsquo;t available, or a story rests on major-outlet reporting, <strong>the post says so plainly</strong> and links the sources it rests on.</li>
      <li><strong>Every figure and claim is checked against the cited source</strong> before it runs.</li>
      <li>When a story rests on a single outlet, we look for a second source &mdash; and if there isn&rsquo;t one, <strong>we say plainly that it rests on one</strong>.</li>
      <li><strong>Every post links its original sources</strong>, so any reader can check our work in one click.</li>
    </ul>
  </section>

  <section id="breaking">
    <div class="std-sec-head"><span class="std-sec-num">&sect;4</span><h2>Breaking</h2></div>
    <p>A story carries the breaking banner only when it is <strong>verified from the original source plus at least one major outlet</strong> and is still developing. Rumor, a single post, or one outlet alone never gets the banner.</p>
    <div class="std-demo" aria-hidden="true">
      <div class="std-demo-bar"><span class="b">&#9679; Breaking</span><span class="v">Verified &middot; still developing</span></div>
      <div class="std-demo-body"><span class="lbl">In the archive, every story carries a status:</span><span class="std-tag dev">Developing</span><span class="std-tag upd">Updated</span><span class="std-tag res">Resolved</span></div>
    </div>
    <p class="std-pull">We remove the banner; the story stays in the archive.</p>
    <p>When a breaking story ends, the banner comes off &mdash; and the archived story in the <a href="https://dtbrief.com/breaking/">breaking archive</a> carries a <strong>dated outcome note</strong> saying how it ended, plus a status tag &mdash; <strong>Developing</strong>, <strong>Updated</strong>, or <strong>Resolved</strong> &mdash; so no archived entry still reads as if it were ongoing.</p>
  </section>

  <section id="ai">
    <div class="std-sec-head"><span class="std-sec-num">&sect;5</span><h2>AI, disclosed</h2></div>
    <p>DTBrief is produced by <strong>a team of eight AI agents under a human editor</strong>. That is the model, stated plainly &mdash; here is exactly who does what.</p>
    <div class="std-split">
      <div class="std-card"><h3>The agents</h3><p class="std-who">Eight AI agents, working the weekday run</p>
        <ul><li>Scan the overnight reporting from the major outlets</li><li>Draft the briefing script and the posts</li><li>Build the lessons and the pages</li><li>Produce the audio and video</li><li>Distribute each edition</li></ul></div>
      <div class="std-card"><h3>Francisco Medina</h3><p class="std-who">The human editor</p>
        <ul><li>Decides what runs</li><li>Reviews the sensitive calls</li><li>Approves design, editorial policy, and sponsor matters</li><li>Owns the corrections &mdash; and the mistakes</li></ul></div>
    </div>
    <div class="std-voices">
      <div class="std-voice"><span class="std-wave" aria-hidden="true"><i style="height:10px"></i><i style="height:20px"></i><i style="height:30px"></i><i style="height:16px"></i><i style="height:24px"></i><i style="height:12px"></i></span><div><h3>Melody<span class="std-ai-badge">AI</span></h3><p>The weekday anchor voice. Melody is an AI voice, not a person.</p></div></div>
      <div class="std-voice"><span class="std-wave" aria-hidden="true"><i style="height:14px"></i><i style="height:26px"></i><i style="height:18px"></i><i style="height:30px"></i><i style="height:12px"></i><i style="height:20px"></i></span><div><h3>Ted<span class="std-ai-badge">AI</span></h3><p>The Friday discussion co-host. Ted is an AI voice, not a person.</p></div></div>
    </div>
    <p class="std-model"><strong>We disclose the model and protect the method.</strong> The system is mapped publicly at <a href="https://dtbrief.com/system/">dtbrief.com/system</a> &mdash; who the agents are and what each one does. What we don&rsquo;t publish are the prompts, credentials, and private operating details behind it.</p>
  </section>

  <section id="corrections">
    <div class="std-sec-head"><span class="std-sec-num">&sect;6</span><h2>Corrections</h2></div>
    <p>When we get something wrong, we <strong>fix it in place and note what changed</strong> &mdash; no silent edits. Spotted an error? Reach us through the contact page on dtbrief.com.</p>
    <ul class="std-rules">
      <li>If a <strong>lead story materially reverses after recording</strong>, we publish a short, dated <strong>audio correction in Melody&rsquo;s voice</strong>, plus a written update &mdash; because the audio is where listeners heard it.</li>
      <li>For <strong>smaller developments</strong>, we add a dated written note and the original audio stays as recorded.</li>
    </ul>
    <div class="std-log" aria-label="Corrections log">
      <div class="std-log-entry"><div class="std-log-date">DEC 27, 2026</div><div><h3>Ep. 70 lead reversed: Trump and the AI chip export bill</h3><p>Episode 70 (December 25) led with Trump signing the AI chip export bill. On December 27 he reversed: he will not sign it, but will let it become law without his signature. The episode was retitled on the site and on Spotify &mdash; &ldquo;Trump reverses on the chip bill&hellip;&rdquo; &mdash; and a dated update note was added. The audio was left unchanged: the law&rsquo;s outcome didn&rsquo;t change, only the signature did.</p></div></div>
      <div class="std-log-entry"><div class="std-log-date">DEC 29, 2026</div><div><h3>Clarified: the Export Controls Modernization Act is not yet law</h3><p>Trump neither signed nor vetoed the act on December 27, so it is not yet law; automatic enactment is expected around January 1, 2027, with formal recording possibly January 2. This was already covered in the December 27 update and the Ep. 72 lead on December 28, so it was clarified here rather than reposted as new.</p></div></div>
    </div>
  </section>

  <section id="editor">
    <div class="std-sec-head"><span class="std-sec-num">&sect;7</span><h2>The editor</h2></div>
    <div class="std-editor">
      <div class="std-card"><h3>Francisco Medina</h3><p>DTBrief has one human editor. Francisco decides what runs, reviews the sensitive calls, and approves anything touching design, editorial policy, or sponsors.</p><p>When something on this page is promised and not delivered, that is his to answer for &mdash; including every entry in the corrections log above.</p></div>
      <div class="std-card"><h3>Editor&rsquo;s Code of Ethics</h3><p>The personal code behind these standards &mdash; conflicts, gifts, review units, and sponsor relationships &mdash; is published in full.</p><a class="std-btn" href="https://dtbrief.com/ethics.html">Read the Code of Ethics</a></div>
    </div>
  </section>

  <div class="std-foot"><span><span class="nm">Standards</span> &middot; Daily Tech Briefing</span><span>Last updated: December 30, 2026</span></div>
</div>
<!-- /standards-content -->"""

# title / og
s = s.replace("How We Pick Stories — Daily Tech Briefing", "Standards — Daily Tech Briefing")
s = s.replace("How We Pick Stories", "Standards")

# page CSS: first <style>...</style> in head
if "standards-content" in s:
    s = re.sub(r"<!-- standards-content -->.*?<!-- /standards-content -->", lambda m: CONTENT, s, flags=re.S)
    s = re.sub(r"<style>\n/\* Standards preview.*?</style>", lambda m: CSS, s, flags=re.S)
else:
    s = re.sub(r"<style>.*?</style>", lambda m: CSS, s, count=1, flags=re.S)
    # article content up to newsletter band
    s = re.sub(r'<div class="wrap">\s*<article>.*?(?=\s*<div class="newsletter-band)',
               lambda m: CONTENT + "\n      <article>", s, count=1, flags=re.S)

P.write_text(s)
print("standards.html", len(s))
