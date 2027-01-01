#!/usr/bin/env python3
"""Regenerate the Shows section (dtbrief.com/shows/) from tools/shows.json
(Pepe approved Dec 13, 2026; launched Dec 18, 2026 after the first
Friday Melody & Ted discussion, Ep. 65, aired).

Two shows, one feed: the weekday Daily Tech Briefing with Melody and
the Friday discussion "The Week in Tech, Discussed" with Melody & Ted
(cover B, two speech bubbles — Pepe's pick Dec 17, 2026; the PNG is a
binary and goes to assets/shows/ via the GitHub web UI only, never
push-files). Latest-episode blocks come from tools/shows.json — update
the registry when a new daily/Friday episode lands and re-run this.
Inherits the archive.html shell like build-leaders.py; the shared
masthead/nav comes from tools/set-topnav.py (Shows nav item, active
state "shows"). Styles live in /assets/v3.css (.shows-* / .sr-shows-*).
"""
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ROOT, "tools", "shows.json")
SHELL_SRC = os.path.join(ROOT, "archive.html")
OUT_DIR = os.path.join(ROOT, "shows")
ASSET_TOKEN = "20261231-10"

BAND = """
        <div class="nl-band">
          <div class="nl-h nl-h-sm">The Daily Tech Briefing, in your inbox by 7 AM</div>
          <p class="nl-p">Weekday mornings: the 8&ndash;10 tech stories that matter, explained in plain English as a 4-minute read. Friday at noon: Melody and Ted discuss the week. Free, no spam, unsubscribe anytime.</p>
          <form class="nl-form" data-nl-form><input type="email" name="email" required placeholder="you@example.com" aria-label="Email address"><button type="submit" class="nl-btn">Subscribe</button><p class="nl-msg" role="status" aria-live="polite"></p></form>
          <div class="nl-more"><a href="/subscribe/">See what you get &rarr;</a></div>
        </div>
"""


def _load_topnav():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "set_topnav", os.path.join(ROOT, "tools", "set-topnav.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TOPNAV = _load_topnav()


def esc(s):
    return html.escape(s or "")


def shell(title, description, url):
    shell_html = open(SHELL_SRC, encoding="utf-8").read()
    marker = '    <div class="wrap">'
    assert marker in shell_html, "wrap marker not found in archive.html shell"
    top = shell_html.split(marker, 1)[0] + marker + "\n"
    swaps = [
        ("Archive \u2014 Daily Tech Briefing", title),
        ('content="Every story from every Daily Tech Briefing, newest first \u2014 each linked to the original reporting."',
         'content="%s"' % description),
        ('content="https://dtbrief.com/archive.html"',
         'content="%s"' % url),
        ('<link rel="canonical" href="https://dtbrief.com/archive.html" />',
         '<link rel="canonical" href="%s" />' % url),
        ("<strong>Archive</strong>", "<strong>Shows</strong>"),
        ("Every story, newest first", "One feed. Two voices."),
    ]
    for old, new in swaps:
        assert old in top, "shell anchor missing: %r" % old
        top = top.replace(old, new)
    top = top.replace('href="favicon.svg"', 'href="../favicon.svg"')
    # Fresh asset token: the .shows-* rules ship in v3.css with this
    # launch; a never-fetched token keeps clients off a stale cache.
    top = re.sub(r"/assets/v3\.(css|js)\?v=[^\"']+",
                 r"/assets/v3.\1?v=" + ASSET_TOKEN, top)
    top = TOPNAV.apply_to_html(top, "../", "shows")
    fmark = "    <!-- site-footer -->"
    assert fmark in shell_html, "site footer not found in archive.html shell"
    tail = fmark + shell_html.split(fmark, 1)[1]
    tail = re.sub(r'href="(?!https?:|//|#|mailto:)([^"]+)"',
                  r'href="../\1"', tail)
    tail = tail.replace('  <script src="search.js" defer></script>\n', "")
    tail = re.sub(r"/assets/v3\.(css|js)\?v=[^\"']+",
                  r"/assets/v3.\1?v=" + ASSET_TOKEN, tail)
    return top, tail


PLAYER_JS = """
<script>
(function(){var PLAY='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4.5v15l13-7.5z"/></svg>';
var PAUSE='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 4h4.5v16H6zM13.5 4H18v16h-4.5z"/></svg>';
var players=[];
function fmt(s){if(!isFinite(s)||s<0)s=0;s=Math.floor(s);var m=Math.floor(s/60),r=s%60;return m+':'+(r<10?'0':'')+r;}
document.querySelectorAll('[data-player]').forEach(function(root){
var audio=root.querySelector('audio'),playBtn=root.querySelector('.sh2-play'),seek=root.querySelector('.sh2-seek'),
elapsed=root.querySelector('.sh2-elapsed'),duration=root.querySelector('.sh2-duration'),
sampleBtn=root.querySelector('.sh2-sample'),sampleLabel=root.querySelector('.sh2-sample-label'),
sampleDot=root.querySelector('.sh2-sample-dot'),sampleStatus=root.querySelector('.sh2-sample-status'),
sampleStart=parseFloat(root.getAttribute('data-sample-start')||'0'),sampleEnd=null,seeking=false;
playBtn.innerHTML=PLAY;if(sampleDot)sampleDot.innerHTML=PLAY;
function setSampleUI(on,left){if(!sampleBtn)return;sampleDot.innerHTML=on?PAUSE:PLAY;
sampleLabel.textContent=on?'Playing sample\u2026 '+fmt(left)+' left (tap to stop)':'Hear 30 seconds';}
function endSample(msg){sampleEnd=null;setSampleUI(false);if(sampleStatus&&msg)sampleStatus.textContent=msg;}
function pauseOthers(){players.forEach(function(p){if(p!==audio&&!p.paused)p.pause();});}
playBtn.addEventListener('click',function(){if(audio.paused){pauseOthers();endSample('');
if(sampleStatus)sampleStatus.textContent='';var pr=audio.play();if(pr&&pr.catch)pr.catch(function(){});}else audio.pause();});
root.querySelectorAll('[data-skip]').forEach(function(btn){btn.addEventListener('click',function(){
var t=Math.max(0,audio.currentTime+parseFloat(btn.getAttribute('data-skip')));
if(isFinite(audio.duration))t=Math.min(t,audio.duration);audio.currentTime=t;if(sampleEnd!==null)endSample('');});});
seek.addEventListener('input',function(){seeking=true;seek.style.setProperty('--fill',(seek.value/10)+'%');
if(isFinite(audio.duration))elapsed.textContent=fmt(audio.duration*seek.value/1000);});
seek.addEventListener('change',function(){if(isFinite(audio.duration))audio.currentTime=audio.duration*seek.value/1000;
seeking=false;if(sampleEnd!==null)endSample('');});
if(sampleBtn)sampleBtn.addEventListener('click',function(){
if(sampleEnd!==null&&!audio.paused){audio.pause();endSample('Sample stopped.');return;}
pauseOthers();sampleEnd=sampleStart+30;audio.currentTime=sampleStart;
if(sampleStatus)sampleStatus.textContent='Playing a 30-second slice\u2026';setSampleUI(true,30);
var pr=audio.play();if(pr&&pr.catch)pr.catch(function(){});});
audio.addEventListener('play',function(){playBtn.innerHTML=PAUSE;});
audio.addEventListener('pause',function(){playBtn.innerHTML=PLAY;
if(sampleEnd!==null&&audio.currentTime<sampleEnd)endSample('');});
audio.addEventListener('loadedmetadata',function(){duration.textContent=fmt(audio.duration);});
audio.addEventListener('timeupdate',function(){
if(!seeking&&isFinite(audio.duration)&&audio.duration>0){var pct=audio.currentTime/audio.duration;
seek.value=Math.round(pct*1000);seek.style.setProperty('--fill',(pct*100)+'%');}
elapsed.textContent=fmt(audio.currentTime);
if(sampleEnd!==null){var left=sampleEnd-audio.currentTime;
if(left<=0){audio.pause();endSample('That was the sample. Press play above for the full discussion.');}
else setSampleUI(true,left);}});
audio.addEventListener('ended',function(){playBtn.innerHTML=PLAY;endSample('');seek.value=0;
seek.style.setProperty('--fill','0%');elapsed.textContent='0:00';});
players.push(audio);});})();
</script>
"""


def _eps_html(show, friday):
    eps = show.get("episodes") or [show["latest"]]
    head = ("Episodes so far &middot; %d" % len(eps)) if friday else "Last five episodes"
    rows = []
    for e in eps[:5]:
        rows.append(
            '        <div class="sh2-ep"><span class="sh2-ep-no">Ep. %s</span>'
            '<div class="sh2-ep-main"><a class="sh2-ep-title" href="%s">%s</a>'
            '<div class="sh2-ep-meta">%s &middot; %s</div></div></div>'
            % (e["episode"], esc(e["post_url"]), esc(e["title"]),
               esc(e["date_label"]), esc(e.get("duration", ""))))
    return ('      <div class="sh2-eps"><h3>%s</h3>\n' % head
            + "\n".join(rows)
            + '\n        <a class="sh2-all" href="/archive.html">All episodes &rarr;</a></div>\n')


def card_html(show, reg, friday=False):
    latest = show["latest"]
    cls = " sh2-friday" if friday else ""
    sched = "Fridays &middot; At noon" if friday else "Monday&ndash;Friday &middot; Mornings"
    hosts_line = "Melody &amp; Ted" if friday else "Hosted by Melody"
    meta = ("~17 MIN</span><span>MELODY &amp; TED</span><span>FRIDAYS" if friday
            else "~11 MIN</span><span>MELODY</span><span>WEEKDAYS")
    extra = ""
    if friday:
        extra = ('      <p class="sh2-ces"><strong>CES week:</strong> the Friday, '
                 'January 8 discussion is the CES edition.</p>\n')
    else:
        extra = ('      <p class="sh2-read">Prefer to read? The same briefing lands '
                 'in your inbox as a <a href="/subscribe/">4-minute read</a>.</p>\n')
    sample = ""
    if friday:
        sample = """        <button class="sh2-sample" type="button">
          <span class="sh2-sample-dot" aria-hidden="true"></span>
          <span><span class="sh2-sample-label">Hear 30 seconds</span><small>A taste of Melody and Ted disagreeing &mdash; it stops on its own.</small></span>
        </button>
        <p class="sh2-sample-status" aria-live="polite"></p>
"""
    label = "Latest discussion" if friday else "Latest episode"
    return f"""        <section class="sh2-card{cls}">
          <div class="sh2-head">
            <img class="sh2-cover" src="{esc(show['cover'])}" alt="{esc(show['cover_alt'])}" width="92" height="92" loading="lazy">
            <div>
              <p class="sh2-sched">{sched}</p>
              <h2>{esc(show['name'])}</h2>
              <p class="sh2-hosts-line">{hosts_line}</p>
            </div>
          </div>
          <p class="sh2-desc">{esc(show['description'])}</p>
          <p class="sh2-meta"><span>{meta}</span></p>
{extra}      <div class="sh2-player" data-player data-sample-start="{latest.get('sample_start', 0)}">
        <p class="sh2-latest-label">{label} &middot; Ep. {latest['episode']} &middot; {esc(latest['date_label'])}</p>
        <p class="sh2-latest-title"><a href="{esc(latest['post_url'])}">{esc(latest['title'])}</a></p>
        <audio preload="none" src="{esc(latest.get('audio_url', ''))}"></audio>
        <div class="sh2-controls">
          <button class="sh2-play" type="button" aria-label="Play latest episode"></button>
          <button class="sh2-skip" type="button" data-skip="-15" aria-label="Back 15 seconds">&minus;15</button>
          <div class="sh2-seek-wrap">
            <input class="sh2-seek" type="range" min="0" max="1000" value="0" aria-label="Seek in episode">
            <div class="sh2-times"><span class="sh2-elapsed">0:00</span><span class="sh2-duration">{esc(latest.get('duration', ''))}</span></div>
          </div>
          <button class="sh2-skip" type="button" data-skip="15" aria-label="Forward 15 seconds">+15</button>
        </div>
{sample}      </div>
      <div class="sh2-follow">
        <a href="{esc(reg['spotify_show_url'])}" target="_blank" rel="noopener">Follow on Spotify</a>
        <a href="{esc(reg['apple_url'])}" target="_blank" rel="noopener">Follow on Apple</a>
        <a href="{esc(reg['amazon_url'])}" target="_blank" rel="noopener">Follow on Amazon</a>
      </div>
      <p class="sh2-follow-note">Following gets you both shows &mdash; they share one feed.</p>
{_eps_html(show, friday)}        </section>
"""


def index_page(reg):
    title = "Shows \u2014 Daily Tech Briefing"
    desc = ("Two shows, one feed: the weekday Daily Tech Briefing with "
            "Melody, and The Week in Tech, Discussed with Melody & Ted "
            "every Friday at noon ET.")
    top, tail = shell(title, desc, "https://dtbrief.com/shows/")
    def _ep(show):
        latest = show["latest"]
        return {"@type": "PodcastEpisode", "name": latest["title"],
                "episodeNumber": latest["episode"],
                "description": latest["note"],
                "url": "https://dtbrief.com/" +
                       latest["post_url"].lstrip("/").replace("../", ""),
                "partOfSeries": {"@type": "PodcastSeries",
                                 "name": show["name"],
                                 "url": "https://dtbrief.com/shows/"}}
    schema = {"@context": "https://schema.org",
              "@type": "PodcastSeries", "name": "Daily Tech Briefing",
              "url": "https://dtbrief.com/shows/",
              "author": {"@type": "Person", "name": "Francisco Medina"},
              "hasPart": [_ep(reg["daily"]), _ep(reg["friday"])]}
    top = top.replace("</head>",
                      '    <script type="application/ld+json">'
                      + json.dumps(schema, ensure_ascii=False)
                      + "</script>\n  </head>", 1)
    parts = [top]
    parts.append("""      <article class="sh2-page">
        <div class="dateline-row">
          <span class="kicker" style="color:#0090C8;">Shows</span>
        </div>
        <h1>Briefed on weekdays. <span class="money">Argued on Fridays.</span></h1>
        <p class="deck">Two shows, one feed. A tight morning briefing Monday
        through Friday, then a Friday discussion where the week&rsquo;s biggest
        stories get taken apart. Press play right here &mdash; no app required.</p>
        <div class="sh2-pills"><span class="sh2-pill"><strong>Same feed, both shows</strong></span>
        <span class="sh2-pill">Weekdays &middot; ~11 min</span>
        <span class="sh2-pill">Fridays at noon &middot; ~17 min</span></div>
        <div class="sh2-shows">
""")
    parts.append(card_html(reg["daily"], reg))
    parts.append(card_html(reg["friday"], reg, friday=True))
    parts.append("""        </div>
        <section class="sh2-hosts">
          <h2>Meet the hosts</h2>
          <p class="sh2-sub">Plainly put: Melody and Ted are AI voices. The reporting,
          story selection, and editing are human &mdash; Francisco Medina&rsquo;s.</p>
          <div class="sh2-host-grid">
            <div class="sh2-host"><div class="sh2-bubble sh2-bubble-m" aria-hidden="true">M</div>
              <div><h3>Melody</h3><p class="sh2-role">AI anchor voice</p>
              <p>Melody carries the weekday briefing and leads the Friday discussion.
              Steady, clear, and allergic to noise &mdash; she gets you the story and
              why it matters, then moves on.</p></div></div>
            <div class="sh2-host"><div class="sh2-bubble sh2-bubble-t" aria-hidden="true">T</div>
              <div><h3>Ted</h3><p class="sh2-role">AI co-host</p>
              <p>Ted joins on Fridays to push back. Where Melody reports, Ted questions
              &mdash; the incentives, the hype, the other side. If they agree too
              quickly, he hasn&rsquo;t done his job.</p></div></div>
          </div>
          <p class="sh2-ai-note"><strong>No pretending:</strong> both hosts are AI voices,
          edited by Francisco Medina. You always know who&rsquo;s talking &mdash; and
          who&rsquo;s responsible for what they say.</p>
        </section>
        <section class="sh2-subscribe">
          <h2>Same feed, both shows</h2>
          <p>Follow once and everything arrives together: the weekday briefing each
          morning and the Friday argument at noon. Prefer email? The briefing is a
          4-minute read in your inbox.</p>
          <div class="sh2-sub-btns">
            <a class="sh2-primary" href="https://open.spotify.com/show/2ssu27PcFaDaeQkVqPz9ls" target="_blank" rel="noopener">Follow on Spotify</a>
            <a href="https://podcasts.apple.com/us/podcast/daily-tech-briefing/id6822945922" target="_blank" rel="noopener">Follow on Apple</a>
            <a href="https://music.amazon.com/podcasts/08af7052-6072-4ddc-be9c-0e9483bdd651" target="_blank" rel="noopener">Follow on Amazon</a>
            <a href="/subscribe/">Get the 4-minute email</a>
          </div>
        </section>
""")
    parts.append(BAND)
    parts.append(PLAYER_JS)
    parts.append("      </article>\n    </div>\n\n")
    parts.append(tail)
    page = "".join(parts)
    assert "cloudflareinsights" in page, "analytics beacon missing"
    assert "shows/" in page, "nav link missing"
    assert "melody-ted-cover-b.png" in page, "cover B missing"
    return page


def main():
    with open(REGISTRY, encoding="utf-8") as f:
        reg = json.load(f)
    os.makedirs(OUT_DIR, exist_ok=True)
    page = index_page(reg)
    out = os.path.join(OUT_DIR, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print("shows/index.html:", len(page), "bytes")


if __name__ == "__main__":
    main()
