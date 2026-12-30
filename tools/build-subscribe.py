#!/usr/bin/env python3
"""Build /subscribe/ (Dec 12, 2026, Pepe item 2).

The dedicated subscribe page the newsletter band's "See what you get"
link points to. Rendered from the newest daily-post shell (same
approach as build-lesson.py's index) so masthead/nav/footer stay in
sync. Recent headlines are pulled from the newest posts at build
time; re-run to refresh the sample.

Usage: python3 tools/build-subscribe.py
"""
import glob
import html as html_mod
import json
import os
import re
import sys

BASE = os.path.expanduser("~/workspace/dtbrief-blog")
BEEHIIV = "/subscribe/"
MONTHS = ["January", "February", "March", "April", "May", "June",
          "July", "August", "September", "October", "November",
          "December"]


def sub_once(html, pattern, repl, name):
    new, n = re.subn(pattern, lambda _: repl, html, count=1, flags=re.S)
    assert n == 1, "anchor not found exactly once: %s" % name
    return new


def recent_headlines(n=5):
    posts = sorted(glob.glob(os.path.join(BASE, "posts",
                                          "????-??-??-*.html")),
                   reverse=True)
    out = []
    for p in posts[:n]:
        h = open(p, encoding="utf-8").read()
        m = re.search(r"<h1>(.*?)</h1>", h, re.S)
        title = re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else ""
        d = os.path.basename(p)[:10]
        y, mo, da = d.split("-")
        date_long = "%s %d, %s" % (MONTHS[int(mo) - 1], int(da), y)
        out.append((os.path.basename(p), title, date_long))
    return out


def latest_edition():
    """Newest briefing post: date, story headlines (lead + digest),
    story count, and that day's lesson title — for the email preview
    card. Falls back gracefully if the digest markup changes."""
    import datetime
    posts = sorted(glob.glob(os.path.join(BASE, "posts",
                                          "????-??-??-*.html")))
    p = posts[-1]
    h = open(p, encoding="utf-8").read()
    d = os.path.basename(p)[:10]
    y, mo, da = (int(x) for x in d.split("-"))
    date_long = "%s, %s %d, %d" % (
        datetime.date(y, mo, da).strftime("%A"), MONTHS[mo - 1], da, y)
    m = re.search(r"<h1>(.*?)</h1>", h, re.S)
    lead = re.sub(r"<[^>]+>", "", m.group(1)).strip().rstrip(".") if m else ""
    digest = []
    i = h.find('id="s4"')
    if i >= 0:
        seg = h[i:]
        j = seg.find('id="s5"')
        if j >= 0:
            seg = seg[:j]
        for mm in re.finditer(r"<strong>(.*?)</strong>", seg, re.S):
            t = re.sub(r"<[^>]+>", "", mm.group(1)).strip()
            if t:
                digest.append(t)
    headlines = ([lead] if lead else []) + digest
    count = len(headlines)
    lesson = ""
    lp = sorted(glob.glob(os.path.join(BASE, "learn", d + "-*.html")))
    if lp:
        lh = open(lp[-1], encoding="utf-8").read()
        lm = re.search(r"<h1>(.*?)</h1>", lh, re.S)
        if lm:
            lesson = re.sub(r"<[^>]+>", "", lm.group(1)).strip()
    return date_long, headlines[:5], count, lesson


def article_html():
    items = "\n".join(
        '            <li>\n'
        '              <span class="w-label">%s</span>\n'
        '              <span><a href="../posts/%s"><strong>%s</strong></a></span>\n'
        '            </li>' % (date_long, fname, title)
        for fname, title, date_long in recent_headlines())
    ed_date, headlines, story_count, lesson = latest_edition()
    email_rows = "\n".join(
        '              <li><span class="em-num">%d</span>'
        '<span>%s</span></li>' % (i + 1, h)
        for i, h in enumerate(headlines))
    more = story_count - len(headlines)
    foot_bits = []
    if more > 0:
        foot_bits.append("+ %d more %s, markets" %
                         (more, "story" if more == 1 else "stories"))
    else:
        foot_bits.append("Plus markets")
    if lesson:
        foot_bits.append("today&rsquo;s lesson: %s" % lesson)
    email_foot = ", and ".join(foot_bits) + "."
    return """      <article class="sub-hero">
        <style>
          .sub-hero h1{font-size:clamp(34px,6vw,54px);line-height:1.05;margin:14px 0 12px}
          .sub-hero .deck{font-size:19px;line-height:1.55}
          .sub-includes{font-family:'IBM Plex Mono',monospace;font-size:13px;letter-spacing:.04em;margin-top:14px}
          .sub-includes b{color:var(--sr-signal,#00C2FF)}
          .sched{display:grid;gap:10px;margin:18px 0}
          .sched-row{display:flex;gap:16px;align-items:baseline;border:1px solid var(--sr-line,rgba(0,194,255,.22));border-radius:12px;padding:14px 16px}
          .sched-when{font-family:'IBM Plex Mono',monospace;font-size:12px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--sr-signal,#00C2FF);min-width:150px}
          @media(max-width:620px){.sched-row{flex-direction:column;gap:4px}}
          .peek{display:grid;grid-template-columns:1.2fr .8fr;gap:18px;margin:18px 0}
          @media(max-width:760px){.peek{grid-template-columns:1fr}}
          .em-card{background:#fff;color:#0b1220;border-radius:14px;overflow:hidden;border:1px solid var(--sr-line,rgba(0,194,255,.22))}
          .em-head{background:#0b1220;color:#fff;padding:16px 18px;font-family:Helvetica,Arial,sans-serif}
          .em-head .logo{font-size:22px;font-weight:800} .em-head .logo span{color:#22d3ee}
          .em-head .tag{font-size:12px;color:#cbd5e1;padding-top:4px}
          .em-body{padding:16px 18px;font-family:Helvetica,Arial,sans-serif}
          .em-body h3{margin:0 0 4px;font-size:17px} .em-body .em-date{font-size:12px;color:#64748b;margin-bottom:12px}
          .em-body ul{list-style:none;margin:0;padding:0;display:grid;gap:10px}
          .em-body li{display:flex;gap:10px;font-size:14px;line-height:1.4}
          .em-num{font-weight:800;color:#0891b2}
          .em-foot{font-size:12px;color:#64748b;margin-top:14px}
          .atlas-card{text-align:center}
          .atlas-card img{width:100%%;max-width:300px;border-radius:10px;border:1px solid var(--sr-line,rgba(0,194,255,.22))}
          .peek-cap{font-family:'IBM Plex Mono',monospace;font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;opacity:.75;margin-top:10px}
          .ces-note{border:1px dashed var(--sr-signal,#00C2FF);border-radius:12px;padding:12px 16px;margin:14px 0;font-size:14.5px}
        </style>
        <div class="dateline-row">
          <span class="kicker">Subscribe</span>
        </div>

        <h1>Tech news you can read in 4 minutes</h1>

        <p class="deck">The 8&ndash;10 stories that matter, in plain English, every weekday by 7 AM.</p>

        <div class="sub-cta">
          <form class="nl-form" data-nl-form><input type="email" name="email" required placeholder="you@example.com" aria-label="Email address"><button type="submit" class="nl-btn">Subscribe free</button><p class="nl-msg" role="status" aria-live="polite"></p></form>
          <p class="sub-includes">Includes the free <b>60-Second AI Atlas</b> (PDF, in your welcome email).</p>
          <p class="sub-fine">One email each weekday morning. Confirm your email to start. No spam, no selling your address, unsubscribe in one click.</p>
        </div>

        <div class="ces-note" data-ces-guide><strong>Until January 9:</strong> your welcome email also carries the free CES 2027 guide.</div>

        <section aria-labelledby="sched">
          <h2 id="sched"><span class="num">1</span> What arrives, and when</h2>
          <div class="sched">
            <div class="sched-row"><span class="sched-when">Weekdays &middot; 7 AM</span><span><strong>The briefing email.</strong> The 8&ndash;10 overnight stories that matter &mdash; AI, chips, big tech, security &mdash; about 4 minutes to read, plus that day&rsquo;s lesson explained from zero.</span></div>
            <div class="sched-row"><span class="sched-when">Fridays &middot; noon</span><span><strong>The week in tech, discussed.</strong> Melody and Ted, our AI hosts, argue over the week&rsquo;s biggest stories in a Friday podcast episode.</span></div>
            <div class="sched-row"><span class="sched-when">Mondays &middot; 9 AM</span><span><strong>Editor&rsquo;s Take.</strong> One argument a week, in my own name, on the site and LinkedIn.</span></div>
          </div>
        </section>

        <section aria-labelledby="peek">
          <h2 id="peek"><span class="num">2</span> See it before you subscribe</h2>
          <div class="peek">
            <div>
              <div class="em-card">
                <div class="em-head"><div class="logo">DT<span>Brief</span></div><div class="tag">Signal, not noise &middot; dtbrief.com</div></div>
                <div class="em-body">
                  <h3>Today&rsquo;s briefing</h3>
                  <div class="em-date">%s &middot; %d stories &middot; ~4 min read</div>
                  <ul>
%s
                  </ul>
                  <p class="em-foot">%s</p>
                </div>
              </div>
              <p class="peek-cap">The weekday email &mdash; actual latest headlines</p>
            </div>
            <div class="atlas-card">
              <img src="../atlas/assets/cover.svg" alt="The 60-Second AI Atlas cover">
              <p class="peek-cap">Free with signup &mdash; 10 diagrams, one per page</p>
            </div>
          </div>
        </section>

        <section aria-labelledby="recent">
          <h2 id="recent"><span class="num">3</span> Recent editions</h2>
          <ul class="watch">
%s
          </ul>
        </section>

        <section aria-labelledby="who">
          <h2 id="who"><span class="num">4</span> Who writes it</h2>
          <div class="sub-author">
            <img class="sub-author-photo" src="/assets/francisco-medina.jpg" alt="Francisco Medina" width="96" height="96" />
            <div>
              <div class="sub-author-name">Francisco Medina</div>
              <p>I build this publication with AI every morning and put my name on every story. The agents research and draft; I decide what runs and sign off on every edition. <a href="../newsroom/">More about the editor and the newsroom &rarr;</a></p>
            </div>
          </div>
        </section>

        <div class="sub-cta">
          <form class="nl-form" data-nl-form><input type="email" name="email" required placeholder="you@example.com" aria-label="Email address"><button type="submit" class="nl-btn">Subscribe free</button><p class="nl-msg" role="status" aria-live="polite"></p></form>
          <p class="sub-fine">Free forever for the daily briefing. Unsubscribe anytime.</p>
        </div>
        <script>
        /* CES guide note date-gate: removes itself after Jan 9, 2027 (ET),
           same mechanism as the sitewide CES strip. */
        (function(){try{var d=new Intl.DateTimeFormat('en-CA',{timeZone:'America/New_York',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
        if(d>'2027-01-09'){document.querySelectorAll('[data-ces-guide]').forEach(function(el){el.remove();});}}catch(e){}})();
        </script>
      </article>""" % (ed_date, story_count, email_rows, email_foot, items)

def main():
    posts = sorted(glob.glob(os.path.join(BASE, "posts",
                                          "????-??-??-*.html")))
    assert posts, "no post template found"
    h = open(posts[-1], encoding="utf-8").read()

    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "set_topnav", os.path.join(BASE, "tools", "set-topnav.py"))
    topnav = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(topnav)
    h = topnav.apply_to_html(h, "../", "")

    desc = ("Tech news you can read in 4 minutes: the 8-10 stories that "
            "matter, in plain English, every weekday by 7 AM. Includes "
            "the free 60-Second AI Atlas. Free, no spam, unsubscribe "
            "anytime.")
    h = sub_once(h, r'<meta name="description" content="[^"]*" />',
                 '<meta name="description" content="%s" />' % desc,
                 "meta description")
    h = sub_once(h, r'<meta property="og:title" content="[^"]*" />',
                 '<meta property="og:title" content="Subscribe '
                 '&mdash; Daily Tech Briefing" />', "og title")
    h = sub_once(h, r'<meta property="og:description" content="[^"]*" />',
                 '<meta property="og:description" content="%s" />' % desc,
                 "og description")
    h = sub_once(h, r'<meta property="og:url" content="[^"]*" />',
                 '<meta property="og:url" '
                 'content="https://dtbrief.com/subscribe/" />', "og url")
    h = sub_once(h, r'<meta property="og:type" content="[^"]*" />',
                 '<meta property="og:type" content="website" />',
                 "og type")
    h = sub_once(h, r'<link rel="canonical" href="[^"]*" />',
                 '<link rel="canonical" '
                 'href="https://dtbrief.com/subscribe/" />', "canonical")
    generic = "https://dtbrief.com/assets/og-card-1200x630.png"
    h = sub_once(h, r'<meta property="og:image" content="[^"]*" />',
                 '<meta property="og:image" content="%s" />' % generic,
                 "og image")
    h = sub_once(h, r'<meta name="twitter:image" content="[^"]*" />',
                 '<meta name="twitter:image" content="%s" />' % generic,
                 "twitter image")
    h = re.sub(r'<meta property="article:[^"]*" content="[^"]*" />\n?', "",
               h)
    # Strip the source post's episode/breadcrumb schema blocks; the
    # subscribe page is a WebPage, not that day's episode.
    h = re.sub(r'\s*<!-- podcast-schema -->.*?<!-- /podcast-schema -->',
               "", h, flags=re.S)
    h = re.sub(r'\s*<!-- breadcrumbs -->.*?<!-- /breadcrumbs -->',
               "", h, flags=re.S)
    schema = {"@context": "https://schema.org", "@type": "WebPage",
              "name": "Subscribe — Daily Tech Briefing",
              "url": "https://dtbrief.com/subscribe/",
              "description": desc}
    h = sub_once(h, r'\{"@context":"https://schema\.org".*?\}\n    </script>',
                 json.dumps(schema, ensure_ascii=False,
                            separators=(",", ":")) + "\n    </script>",
                 "json-ld")
    h = sub_once(h, r"<title>[^<]*</title>",
                 "<title>Subscribe &mdash; Daily Tech Briefing</title>",
                 "title")
    h = sub_once(h, r'<div class="sr-mast-date">.*?</div>',
                 '<div class="sr-mast-date">'
                 '<strong>Subscribe</strong>'
                 '<span>The briefing in your inbox by 7 AM</span>'
                 '</div>', "masthead meta")
    h = sub_once(h, r"      <article>.*?</article>", article_html(),
                 "article")

    out_dir = os.path.join(BASE, "subscribe")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(h)
    print("built subscribe/index.html (%d chars)" % len(h))
    return 0


if __name__ == "__main__":
    sys.exit(main())
