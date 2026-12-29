#!/usr/bin/env python3
"""Atlas offer page (atlas-organized preview, Pepe approved Dec 29, 2026).

Rewrites the <article> of atlas/index.html with the approved preview layout
(headline + who-it's-for + cover/sample-page preview beside the signup form,
ten ideas with why-it-matters lines in reading order — AI agents first —
three steps, second signup) inside the live site shell (nav, strips,
footer, theme toggle, real data-nl-form wiring via v3.js). Preview-only
elements (badge, mock Learning Center strip, visual-only forms) are not
carried over; the Learning Center card lives on learn/index.html via
build-lesson.py. Idempotent: safe to re-run.
"""
import pathlib, re

BLOG = pathlib.Path.home() / "workspace/dtbrief-blog"
PAGE = BLOG / "atlas/index.html"

CSS = """<style id="atlas-organized-css">
/* atlas-organized preview layout (Dec 29, 2026), scoped to .atlas-page;
   colors follow the site theme via --sr-* variables. */
.wrap:has(> article.atlas-page) { max-width: 1120px; padding: 0 20px; }
article.atlas-page {
  --ap-panel: var(--sr-panel, #101830);
  --ap-ink: var(--sr-air, #EDF1F8);
  --ap-muted: var(--sr-air-dim, #A9B4CC);
  --ap-line: var(--sr-line-soft, rgba(237,241,248,.13));
  --ap-blue: #0066cc; --ap-cyan: #00b7eb; --ap-yellow: #ffc400;
  --ap-red: #ff5a3c; --ap-teal: #009e7e; --ap-purple: #7b61ff;
  --ap-field: var(--sr-ink, #0A0F1E);
  --ap-shadow: 0 18px 44px rgba(0,0,0,.45);
  max-width: none; margin: 0 auto; padding: 0 0 8px; color: var(--ap-ink);
  font-family: "IBM Plex Sans", system-ui, sans-serif; line-height: 1.55;
}
:root[data-theme="light"] article.atlas-page { --ap-shadow: 0 18px 44px rgba(10,25,60,.16); }
.atlas-page h1, .atlas-page h2, .atlas-page h3 { font-family: Sora, system-ui, sans-serif; line-height: 1.08; margin: 0; }
.atlas-page .hero { display: grid; gap: 28px; padding: 36px 0 44px; grid-template-areas: "head" "preview" "form"; }
@media (min-width: 860px) {
  .atlas-page .hero { grid-template-columns: 1fr 1.05fr; grid-template-areas: "head preview" "form preview"; align-items: start; padding: 52px 0 56px; }
  .atlas-page .hero-form { align-self: end; }
}
.atlas-page .hero-head { grid-area: head; } .atlas-page .hero-preview { grid-area: preview; } .atlas-page .hero-form { grid-area: form; }
.atlas-page .kicker { font-family: "IBM Plex Mono", monospace; font-size: 12px; letter-spacing: .22em; text-transform: uppercase; color: var(--sr-signal, #00C2FF); font-weight: 600; margin: 0 0 14px; }
.atlas-page h1 { font-size: clamp(38px, 6vw, 60px); font-weight: 800; }
.atlas-page h1 .atlas { color: var(--sr-signal, #00C2FF); }
.atlas-page .lede { font-size: 19px; margin: 18px 0 0; max-width: 34em; font-style: normal; color: var(--ap-ink); }
.atlas-page .lede strong { font-weight: 600; }
.atlas-page .who { margin: 16px 0 0; padding: 14px 16px; background: var(--ap-panel); border: 1px solid var(--ap-line); border-radius: 14px; font-size: 16px; }
.atlas-page .who b { font-family: Sora, sans-serif; }
.atlas-page .stats { display: flex; gap: 22px; flex-wrap: wrap; margin-top: 20px; }
.atlas-page .stats div b { font-family: Sora, sans-serif; font-size: 24px; display: block; line-height: 1; }
.atlas-page .stats div span { font-size: 13px; color: var(--ap-muted); }
.atlas-page .pages { display: grid; grid-template-columns: 1.25fr 1fr 1fr; gap: 12px; align-items: end; }
.atlas-page .page-btn { border: 0; background: none; padding: 0; cursor: pointer; text-align: left; color: inherit; font: inherit; }
.atlas-page .page-btn img { width: 100%; height: auto; display: block; border-radius: 10px; border: 1px solid var(--ap-line); box-shadow: var(--ap-shadow); background: #fff; }
.atlas-page .page-btn:hover img, .atlas-page .page-btn:focus-visible img { outline: 3px solid var(--ap-cyan); outline-offset: 2px; }
.atlas-page .cap { font-size: 12.5px; color: var(--ap-muted); margin-top: 8px; line-height: 1.4; display: block; }
.atlas-page .cap b { color: var(--ap-ink); font-family: "IBM Plex Mono", monospace; font-size: 11px; letter-spacing: .08em; text-transform: uppercase; display: block; }
.atlas-page .preview-note { font-size: 13.5px; color: var(--ap-muted); margin: 14px 0 0; }
@media (max-width: 560px) {
  .atlas-page .pages { grid-template-columns: 1fr 1fr; }
  .atlas-page .pages .page-btn:first-child { grid-column: 1 / -1; max-width: 340px; margin: 0 auto; width: 100%; }
}
.atlas-page .signup { background: var(--ap-panel); border: 1px solid var(--ap-line); border-radius: 18px; padding: 20px; box-shadow: var(--ap-shadow); }
.atlas-page .signup h2 { font-size: 21px; margin-bottom: 6px; text-transform: none; letter-spacing: normal; }
.atlas-page .signup p { margin: 0 0 14px; color: var(--ap-muted); font-size: 15px; }
.atlas-page .signup label { font-size: 13px; font-weight: 600; display: block; margin-bottom: 6px; }
.atlas-page .fieldrow { display: flex; gap: 10px; flex-wrap: wrap; }
.atlas-page .fieldrow input { flex: 1 1 220px; min-height: 52px; border: 1.5px solid var(--ap-line); border-radius: 12px; padding: 0 14px; font: inherit; font-size: 16px; background: var(--ap-field); color: var(--ap-ink); }
.atlas-page .fieldrow input:focus { outline: 3px solid var(--ap-cyan); outline-offset: 1px; border-color: transparent; }
.atlas-page .fieldrow button { min-height: 52px; border: 0; border-radius: 12px; padding: 0 22px; background: var(--ap-blue); color: #fff; font: inherit; font-weight: 600; font-size: 16px; cursor: pointer; }
.atlas-page .fieldrow button:hover { background: #0052a3; }
.atlas-page .fine { font-size: 13px; color: var(--ap-muted); margin: 12px 0 0; }
.atlas-page .signup .nl-msg { font-size: 14.5px; margin: 12px 0 0; color: var(--ap-ink); }
.atlas-page .signup .nl-msg:empty { display: none; }
.atlas-page section.block { padding: 40px 0; border-top: 1px solid var(--ap-line); margin-bottom: 0; }
.atlas-page section.block h2 { font-size: clamp(26px, 4vw, 36px); font-weight: 800; text-transform: none; letter-spacing: normal; display: block; }
.atlas-page .section-lede { color: var(--ap-muted); font-size: 17px; margin: 12px 0 26px; max-width: 44em; }
.atlas-page .ideas { list-style: none; margin: 0; padding: 0; display: grid; gap: 12px; }
@media (min-width: 760px) { .atlas-page .ideas { grid-template-columns: 1fr 1fr; } }
.atlas-page .idea { display: flex; gap: 14px; background: var(--ap-panel); border: 1px solid var(--ap-line); border-radius: 16px; padding: 16px 18px; align-items: flex-start; }
.atlas-page .num { flex: none; width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center; font-family: "IBM Plex Mono", monospace; font-weight: 600; color: #fff; font-size: 15px; }
.atlas-page .idea h3 { font-size: 17px; margin-bottom: 4px; }
.atlas-page .idea p { margin: 0; color: var(--ap-muted); font-size: 15px; }
.atlas-page .idea .first { font-family: "IBM Plex Mono", monospace; font-size: 10.5px; letter-spacing: .12em; text-transform: uppercase; color: var(--ap-teal); font-weight: 600; }
.atlas-page .updates { margin: 22px 0 0; font-size: 16px; background: var(--ap-panel); border: 1px solid var(--ap-line); border-radius: 14px; padding: 16px 18px; }
.atlas-page .updates b { font-family: Sora, sans-serif; }
.atlas-page .steps { display: grid; gap: 12px; }
@media (min-width: 760px) { .atlas-page .steps { grid-template-columns: repeat(3, 1fr); } }
.atlas-page .step { background: var(--ap-panel); border: 1px solid var(--ap-line); border-radius: 16px; padding: 20px; }
.atlas-page .step .n { font-family: "IBM Plex Mono", monospace; font-weight: 600; font-size: 12px; letter-spacing: .18em; text-transform: uppercase; color: var(--sr-signal, #00C2FF); }
.atlas-page .step h3 { font-size: 18px; margin: 8px 0; }
.atlas-page .step p { margin: 0; color: var(--ap-muted); font-size: 15px; }
.atlas-page dialog { border: 0; border-radius: 16px; padding: 14px; max-width: min(620px, 94vw); background: var(--ap-panel); color: var(--ap-ink); }
.atlas-page dialog::backdrop { background: rgba(5,10,25,.72); }
.atlas-page dialog img { width: 100%; height: auto; display: block; border-radius: 10px; }
.atlas-page dialog .close { margin-top: 12px; min-height: 44px; width: 100%; border: 0; border-radius: 10px; background: var(--ap-blue); color: #fff; font: inherit; font-weight: 600; cursor: pointer; }
.atlas-page dialog p { margin: 10px 2px 0; font-size: 14px; color: var(--ap-muted); }
@media (prefers-reduced-motion: no-preference) {
  .atlas-page .page-btn img { transition: transform .18s ease; }
  .atlas-page .page-btn:hover img { transform: translateY(-4px); }
}
</style>"""

FORM = """<form class="signup" data-nl-form data-source="atlas">
        <h2>{title}</h2>
        <p>{text}</p>
        <label for="{fid}">Email address</label>
        <div class="fieldrow">
          <input id="{fid}" name="email" type="email" autocomplete="email" placeholder="you@example.com" required>
          <button type="submit">Get the free Atlas</button>
        </div>
        <p class="fine">Free. No spam. Unsubscribe anytime.</p>
        <p class="nl-msg" role="status" aria-live="polite"></p>
      </form>"""

ARTICLE = """<article class="atlas-page">
  <div class="hero">
    <div class="hero-head">
      <p class="kicker">Free for subscribers</p>
      <h1>The 60-Second <span class="atlas">AI Atlas</span></h1>
      <p class="lede"><strong>Ten ideas, one diagram each, 60 seconds apiece.</strong> One concept, one diagram, one takeaway per page — condensed from Daily Tech Briefing lessons, with the full lesson linked.</p>
      <p class="who"><b>Who it's for:</b> people who follow AI news but want the ideas behind it — no engineering degree, one minute a page.</p>
      <div class="stats" aria-label="Atlas at a glance">
        <div><b>10</b><span>ideas</span></div>
        <div><b>1</b><span>diagram each</span></div>
        <div><b>60s</b><span>a page</span></div>
      </div>
    </div>
    <div class="hero-preview">
      <div class="pages">
        <button class="page-btn" type="button" data-full="assets/cover.svg" data-cap="The cover of the current edition — AI agents opens the book, then basic to specialized.">
          <img src="assets/cover.svg" alt="Cover of The 60-Second AI Atlas, Daily Tech Briefing" width="850" height="1100">
          <span class="cap"><b>Cover</b>Tap to enlarge</span>
        </button>
        <button class="page-btn" type="button" data-full="assets/agents.svg" data-cap="Sample page 1: AI agents — goal, plan, tools, observe. The best first lesson.">
          <img src="assets/agents.svg" alt="Sample Atlas page: AI agents, with a four-step loop diagram and a takeaway box" width="850" height="1100" loading="lazy">
          <span class="cap"><b>Page 1 · AI agents</b>The best first lesson</span>
        </button>
        <button class="page-btn" type="button" data-full="assets/vision.svg" data-cap="Sample page 2: How AI sees — a camera frame cut into patches an encoder reads all at once.">
          <img src="assets/vision.svg" alt="Sample Atlas page: How AI sees, with a vision-encoder diagram and a takeaway box" width="850" height="1100" loading="lazy">
          <span class="cap"><b>Page 2 · How AI sees</b>Vision encoders</span>
        </button>
      </div>
      <p class="preview-note">Real pages from the Atlas PDF — tap any page to read it full size. AI agents first, then basic to specialized.</p>
    </div>
    <div class="hero-form">
      """ + FORM.format(fid="atlas-email-1", title="Get the free Atlas",
        text="Subscribe to the briefing and the Atlas PDF arrives in your welcome email.") + """
    </div>
  </div>
  <section class="block" aria-labelledby="inside">
    <h2 id="inside">What's inside</h2>
    <p class="section-lede">Ten pages, in the order to read them — starting with the idea behind half the AI headlines, ending with the one you need before quantum headlines make sense.</p>
    <ol class="ideas">
      <li class="idea"><span class="num" style="background:var(--ap-teal)">1</span><div><span class="first">Start here · best first lesson</span><h3>AI agents</h3><p>Software that doesn't just answer, it acts — the idea behind half the AI headlines.</p></div></li>
      <li class="idea"><span class="num" style="background:var(--ap-cyan)">2</span><div><h3>How AI sees</h3><p>Vision encoders: how a photo becomes numbers a car or camera can act on.</p></div></li>
      <li class="idea"><span class="num" style="background:var(--ap-red)">3</span><div><h3>Diffusion vs autoregressive</h3><p>The two ways AI creates — images by refining noise, text one word at a time.</p></div></li>
      <li class="idea"><span class="num" style="background:#d99e00">4</span><div><h3>Mixture of Experts</h3><p>Giant models that only wake the specialists they need, so answers stay fast and cheap.</p></div></li>
      <li class="idea"><span class="num" style="background:var(--ap-purple)">5</span><div><h3>On-device models</h3><p>AI running on your phone itself — private, instant, works with no signal.</p></div></li>
      <li class="idea"><span class="num" style="background:var(--ap-blue)">6</span><div><h3>Custom AI chips</h3><p>Why every big lab now designs its own silicon instead of only buying Nvidia's.</p></div></li>
      <li class="idea"><span class="num" style="background:#0052a3">7</span><div><h3>Neoclouds</h3><p>The new GPU landlords renting AI computing power by the hour.</p></div></li>
      <li class="idea"><span class="num" style="background:var(--ap-teal)">8</span><div><h3>eBPF — how AI runs</h3><p>The kernel trick that lets AI watch and secure the machines it runs on.</p></div></li>
      <li class="idea"><span class="num" style="background:var(--ap-red)">9</span><div><h3>AI scientists</h3><p>AI that proposes experiments, not just summaries — research at machine speed.</p></div></li>
      <li class="idea"><span class="num" style="background:#d99e00">10</span><div><h3>Quantum in one qubit</h3><p>The one idea you need before quantum headlines make sense.</p></div></li>
    </ol>
    <p class="updates"><b>It grows — and you grow with it.</b> When a new page replaces an old one, subscribers get the new edition link in the briefing, so you always have the current Atlas.</p>
  </section>
  <section class="block" aria-labelledby="how">
    <h2 id="how">How it works</h2>
    <p class="section-lede">Three steps, then one briefing each weekday morning.</p>
    <div class="steps">
      <div class="step"><span class="n">Step 1</span><h3>Enter your email</h3><p>Use either form on this page. That's the whole signup — free, no card.</p></div>
      <div class="step"><span class="n">Step 2</span><h3>Confirm, get the Atlas</h3><p>Confirm your email and the welcome email brings your Atlas PDF — plus the CES guide through January 9.</p></div>
      <div class="step"><span class="n">Step 3</span><h3>The briefing habit</h3><p>Your next briefing arrives the next weekday morning by 7 AM ET. The Atlas is the sample; the briefing is the habit.</p></div>
    </div>
  </section>
  <section class="block" aria-labelledby="again">
    """ + FORM.format(fid="atlas-email-2", title="Start with page 1: AI agents",
        text="Ten ideas, one diagram each, 60 seconds apiece — free with the weekday briefing.").replace(
        '<h2>', '<h2 id="again">') + """
  </section>
  <dialog id="atlas-lightbox" aria-label="Atlas page preview">
    <img id="atlas-lightbox-img" src="assets/cover.svg" alt="Enlarged Atlas page">
    <p id="atlas-lightbox-cap"></p>
    <button class="close" type="button" id="atlas-lightbox-close">Close</button>
  </dialog>
  <script>
  (function(){
    var dlg=document.getElementById('atlas-lightbox'),
        img=document.getElementById('atlas-lightbox-img'),
        cap=document.getElementById('atlas-lightbox-cap');
    document.querySelectorAll('.atlas-page .page-btn').forEach(function(btn){
      btn.addEventListener('click',function(){
        img.src=btn.getAttribute('data-full');
        img.alt=btn.querySelector('img').alt;
        cap.textContent=btn.getAttribute('data-cap');
        if(dlg.showModal) dlg.showModal();
      });
    });
    document.getElementById('atlas-lightbox-close').addEventListener('click',function(){dlg.close();});
    dlg.addEventListener('click',function(e){ if(e.target===dlg) dlg.close(); });
  })();
  </script>
</article>"""


def main():
    s = PAGE.read_text()
    if 'id="atlas-organized-css"' in s:
        s = re.sub(r'<style id="atlas-organized-css">.*?</style>', CSS, s, flags=re.S)
    else:
        assert "</head>" in s
        s = s.replace("</head>", CSS + "\n  </head>", 1)
    s2, n = re.subn(r'<article[^>]*>.*?</article>', lambda m: ARTICLE, s, count=1, flags=re.S)
    assert n == 1, "article not found"
    # guards: preview elements present, real forms wired, no preview-only bits
    for needle in ["Who it's for", "assets/cover.svg", "assets/agents.svg",
                   "assets/vision.svg", "Page 1 · AI agents",
                   "next weekday morning", "new edition link in the briefing",
                   'data-nl-form data-source="atlas"']:
        assert needle in s2, needle
    assert s2.count('data-nl-form data-source="atlas"') == 2
    assert s2.count('type="email"') == 2
    assert "Preview only" not in s2 and "Tomorrow at 7 AM" not in s2
    PAGE.write_text(s2)
    print("atlas page rebuilt:", len(s2), "bytes")


if __name__ == "__main__":
    main()
