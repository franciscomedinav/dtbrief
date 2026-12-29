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


def article_html():
    items = "\n".join(
        '            <li>\n'
        '              <span class="w-label">%s</span>\n'
        '              <span><a href="../posts/%s"><strong>%s</strong></a></span>\n'
        '            </li>' % (date_long, fname, title)
        for fname, title, date_long in recent_headlines())
    return """      <article>
        <div class="dateline-row">
          <span class="kicker">Subscribe</span>
        </div>

        <h1>The Daily Tech Briefing, in your inbox by 7 AM</h1>

        <p class="deck">Get the free <em>60-Second AI Atlas</em> — ten ideas behind modern AI, one diagram per page (free PDF, arrives with your welcome email) — then weekday mornings the 8&ndash;10 tech stories that matter, explained in plain English in about 4 minutes. Friday at noon: Melody and Ted discuss the week. Free, no spam, unsubscribe anytime.</p>

        <div class="sub-cta">
          <form class="nl-form" data-nl-form><input type="email" name="email" required placeholder="you@example.com" aria-label="Email address"><button type="submit" class="nl-btn">Subscribe free</button><p class="nl-msg" role="status" aria-live="polite"></p></form>
          <p class="sub-fine">Confirm your email and the free 60-Second AI Atlas arrives with your welcome email — plus the CES 2027 guide until January 9. One email each weekday morning. No spam, no selling your address, unsubscribe in one click.</p>
        </div>

        <section aria-labelledby="what">
          <h2 id="what"><span class="num">1</span> What you get</h2>
          <ul class="watch">
            <li>
              <span class="w-label">Free Atlas</span>
              <span><strong>The 60-Second AI Atlas.</strong> Ten ideas behind modern AI, one diagram per page, condensed from our daily lessons &mdash; a free PDF in your welcome email when you confirm. Until January 9 the welcome email also carries the free CES 2027 guide.</span>
            </li>
            <li>
              <span class="w-label">Weekday mornings</span>
              <span><strong>The briefing.</strong> The overnight tech stories that actually matter &mdash; AI, chips, big tech, security &mdash; with the hype stripped out and the numbers kept in. About 4 minutes to read, with a link to the full edition and the podcast.</span>
            </li>
            <li>
              <span class="w-label">Every weekday</span>
              <span><strong>The daily lesson.</strong> One technology from that day&rsquo;s news, explained from zero in the <a href="../learn/">Learning Center</a> &mdash; what it is, how it works, why it matters.</span>
            </li>
            <li>
              <span class="w-label">Fridays at noon</span>
              <span><strong>The week in tech, discussed.</strong> Melody and Ted argue over the week&rsquo;s biggest stories in a Friday podcast, so a busy week doesn&rsquo;t mean a missed story.</span>
            </li>
            <li>
              <span class="w-label">Mondays</span>
              <span><strong>Editor&rsquo;s Take.</strong> One argument a week, in my own name, about where this is all heading.</span>
            </li>
          </ul>
        </section>

        <section aria-labelledby="recent">
          <h2 id="recent"><span class="num">2</span> Recent editions</h2>
          <ul class="watch">
%s
          </ul>
        </section>

        <section aria-labelledby="who">
          <h2 id="who"><span class="num">3</span> Who writes it</h2>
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
      </article>""" % (items,)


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

    desc = ("Get the free 60-Second AI Atlas: ten ideas behind modern AI, one diagram per page, plus the Daily Tech Briefing. The 8-10 tech stories "
            "that matter, in plain English, in your inbox by 7 AM every "
            "weekday. Friday: the week discussed. Free.")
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
