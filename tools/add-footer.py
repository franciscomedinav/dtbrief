#!/usr/bin/env python3
"""Inject the shared site footer into every dtbrief.com page (Nov 14, 2026).

Replaces the old minimal <footer> block where one exists, otherwise inserts
the footer immediately before </body>. Idempotent: files already carrying
the <!-- site-footer --> marker are skipped. Relative links get the correct
prefix for the file's depth (root: "", one level down: "../").

Run after adding a page; include changed files in the push.
Pass --refresh to replace the footer block in pages that already carry one
(e.g. after editing the template above)."""
import glob, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MARKER = "<!-- site-footer -->"

MARK_SVG = """<svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M7 4.8v14.4c0 .9 1 1.5 1.8 1L20 13a1.25 1.25 0 0 0 0-2L8.8 3.9C8 3.4 7 4 7 4.8Z" fill="#0A0F1E"/></svg>"""

STYLE = """<style>
  /* Signal Room footer (v3 fidelity pass, Dec 4, 2026): theme-following,
     tile + wordmark, mono micro-labels; colors from the --sr-* variables
     in /assets/v3.css (dark values as fallbacks). */
  footer.site-footer { border-top: 1px solid var(--sr-line, rgba(0, 194, 255, .22)); background: transparent; color: var(--sr-air, #EDF1F8); margin-top: 56px; }
  .site-footer-inner { max-width: 1080px; margin: 0 auto; padding: 34px 24px 30px; }
  .site-footer-top { display: flex; gap: 26px; flex-wrap: wrap; align-items: flex-start; }
  .site-footer-brand { display: flex; gap: 13px; align-items: center; text-decoration: none; color: inherit; }
  .site-footer-tile { width: 40px; height: 40px; border-radius: 9px; background: var(--sr-signal, #00C2FF); display: flex; align-items: center; justify-content: center; flex: none; }
  .site-footer-tile svg { display: block; }
  .site-footer-name { font-family: "Sora", sans-serif; font-weight: 800; font-size: 21px; line-height: 1; display: block; }
  .site-footer-name span { color: var(--sr-signal, #00C2FF); }
  .site-footer-tag { font-family: "IBM Plex Mono", monospace; font-size: 11.5px; color: var(--sr-air-faint, #6E7B99); display: block; margin-top: 5px; letter-spacing: .04em; }
  .site-footer-links { display: flex; gap: 18px; flex-wrap: wrap; margin-left: auto; }
  .site-footer-links a { color: var(--sr-air-dim, #A9B4CC); text-decoration: none; font-size: 14px; padding: 8px 2px; display: inline-flex; align-items: center; }
  .site-footer-links a:hover { color: var(--sr-signal, #00C2FF); }
  .site-footer-cols { display: grid; grid-template-columns: repeat(4, 1fr); gap: 30px; margin-top: 32px; }
  @media (max-width: 860px) { .site-footer-cols { grid-template-columns: 1fr 1fr; } }
  .site-footer h4 { font-family: "IBM Plex Mono", monospace; font-size: 11px; font-weight: 600; letter-spacing: 0.14em; text-transform: uppercase; color: var(--sr-air-faint, #6E7B99); margin: 0 0 13px; }
  .site-footer-cols a { display: block; color: var(--sr-air-dim, #A9B4CC); text-decoration: none; font-size: 14.5px; line-height: 1.5; margin-bottom: 9px; }
  .site-footer-cols a:hover { color: var(--sr-signal, #00C2FF); }
  .site-footer-bottom { border-top: 1px solid var(--sr-line-soft, rgba(237, 241, 248, .09)); margin-top: 30px; padding-top: 18px; display: flex; justify-content: space-between; align-items: center; gap: 10px 18px; flex-wrap: wrap; font-family: "IBM Plex Mono", monospace; font-size: 12px; color: var(--sr-air-faint, #6E7B99); }
  .site-footer-social a.social-btn { display: inline-flex; align-items: center; gap: 8px; padding: 7px 13px; border: 1px solid var(--sr-line, rgba(0, 194, 255, .22)); border-radius: 999px; color: var(--sr-air-dim, #A9B4CC); font-size: 13px; font-weight: 600; line-height: 1.2; text-decoration: none; font-family: "IBM Plex Sans", system-ui, sans-serif; }
  .site-footer-social a.social-btn:hover { border-color: var(--sr-signal, #00C2FF); color: var(--sr-signal, #00C2FF); }
  .site-footer-social a.social-btn svg { width: 14px; height: 14px; fill: currentColor; flex: none; }
</style>"""

X_SVG = """<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231 5.451-6.231Zm-1.161 17.52h1.833L7.084 4.126H5.117l11.966 15.644Z"/></svg>"""


def footer_html(prefix):
    p = prefix
    return f"""{MARKER}
{STYLE}
    <footer class="site-footer">
      <div class="site-footer-inner">
        <div class="site-footer-top">
          <a class="site-footer-brand" href="{p}index.html" aria-label="Daily Tech Briefing home">
            <span class="site-footer-tile" aria-hidden="true">{MARK_SVG}</span>
            <span>
              <span class="site-footer-name">DT<span>Brief</span></span>
              <span class="site-footer-tag">Your daily dose of tech news &mdash; signal, not noise.</span>
            </span>
          </a>
          <nav class="site-footer-links" aria-label="Footer">
            <a href="{p}index.html">Briefing</a>
            <a href="{p}learn/">Learning Center</a>
            <a href="{p}newsroom/">Newsroom</a>
            <a href="{p}from-the-source/">From the Source</a>
            <a href="{p}events/">Events</a>
            <a href="{p}glossary/">Glossary</a>
            <a href="{p}archive.html">Archive</a>
            <a href="mailto:info@dtbrief.com">info@dtbrief.com</a>
          </nav>
        </div>
        <div class="site-footer-cols">
          <div>
            <h4>Sections</h4>
            <a href="{p}sections/ai.html">AI</a>
            <a href="{p}sections/chips.html">Chips &amp; Hardware</a>
            <a href="{p}sections/big-tech.html">Big Tech</a>
            <a href="{p}sections/business.html">Business &amp; Markets</a>
            <a href="{p}sections/security.html">Security &amp; Privacy</a>
          </div>
          <div>
            <h4>Site</h4>
            <a href="{p}archive.html">Archive</a>
            <a href="{p}breaking/">Breaking News archive</a>
            <a href="{p}learn/">Learning Center</a>
            <a href="{p}glossary/">Glossary</a>
            <a href="{p}paths/">Learning Paths</a>
            <a href="{p}standards.html">How we pick stories</a>
          </div>
          <div>
            <h4>Listen</h4>
            <a href="https://open.spotify.com/show/2ssu27PcFaDaeQkVqPz9ls" target="_blank" rel="noopener">Spotify</a>
            <a href="https://podcasts.apple.com/us/podcast/daily-tech-briefing/id6822945922" target="_blank" rel="noopener">Apple Podcasts</a>
          </div>
          <div>
            <h4>More</h4>
            <a href="{p}advertise.html">Advertise</a>
            <a href="{p}contact.html">Contact</a>
            <a href="{p}privacy.html">Privacy Policy</a>
            <a href="{p}terms.html">Terms of Use</a>
          </div>
        </div>
        <div class="site-footer-bottom">
          <span>&copy; 2026 DTBrief &middot; Daily Tech Briefing</span>
          <span>AI-assisted and human-directed.</span>
          <span class="site-footer-social">
            <a class="social-btn" href="https://x.com/dtbrief" target="_blank" rel="noopener" aria-label="Follow Daily Tech Briefing on X (@dtbrief)">{X_SVG}<span>@dtbrief</span></a>
            <a class="social-btn" href="https://whatsapp.com/channel/0029VbEElQg59PwPjHt18P2r" target="_blank" rel="noopener" aria-label="Follow Daily Tech Briefing on WhatsApp"><span>WhatsApp</span></a>
          </span>
        </div>
      </div>
    </footer>
<!-- /site-footer -->"""


OLD_FOOTER = re.compile(r'<footer>\s*<div class="footer-inner">.*?</div>\s*</footer>', re.S)
BLOCK_RE = re.compile(r'<!-- site-footer -->.*?<!-- /site-footer -->', re.S)

targets = []
for pat in ["*.html", "breaking/index.html", "posts/*.html", "learn/*.html", "sections/*.html",
            "glossary/index.html", "paths/index.html", "paths/*/index.html", "press/index.html",
            "takes/*.html", "events/*.html",
            "from-the-source/index.html", "newsroom/index.html", "subscribe/index.html",
            "plans/*.html"]:
    targets.extend(glob.glob(os.path.join(ROOT, pat)))
targets = sorted(set(t for t in targets if os.path.basename(t) != "404.html"))

changed, skipped = [], []
for path in targets:
    rel = os.path.relpath(path, ROOT)
    depth = len(rel.split(os.sep)) - 1
    prefix = "../" * depth
    text = open(path, encoding="utf-8").read()
    block = footer_html(prefix)
    if MARKER in text:
        if "--refresh" in sys.argv:
            new_text = BLOCK_RE.sub(lambda _: block, text, count=1)
            if new_text != text:
                open(path, "w", encoding="utf-8").write(new_text)
                changed.append(f"{rel} (refreshed, prefix '{prefix}')")
            else:
                skipped.append(rel)
        else:
            skipped.append(rel)
        continue
    if OLD_FOOTER.search(text):
        text = OLD_FOOTER.sub(lambda _: block, text, count=1)
        how = "replaced"
    elif "</body>" in text:
        text = text.replace("</body>", "    " + block + "\n</body>", 1)
        how = "inserted"
    else:
        print("WARN no </body>:", rel)
        continue
    open(path, "w", encoding="utf-8").write(text)
    changed.append(f"{rel} ({how}, prefix '{prefix}')")

print("changed:", len(changed))
for c in changed:
    print("  ", c)
print("skipped (already had footer):", len(skipped), skipped)
