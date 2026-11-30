#!/usr/bin/env python3
"""One-off generator: apply the approved homepage redesign (Nov 30, 2026).

Takes the approved preview (exported artifact HTML) as the design source and
rebuilds index.html with the live site's real data and automation contracts:

- real post URLs everywhere (the preview used dtbrief.com/ placeholders),
- real section tags from tools/topics.json (the preview's were assumptions),
- the shared site footer transplanted verbatim (own <style> included),
- preserved hooks: <!-- events-strip --> markers (build-events.py),
  <!-- breaking-slot --> (breaking watches), <!-- hero-main --> and
  <!-- episode-rundown --> / <!-- rundown-ep --> (daily run +
  update_rundown.py), id="latest-lesson" (daily lesson step).

Run once; afterwards the homepage is maintained by the daily run as usual.
"""
import json
import re
import sys

BASE = "/home/hatch/workspace/dtbrief-blog"
PREVIEW = ("/home/hatch/workspace/your_files/"
           "dtbrief-homepage-redesign-preview/"
           "dtbrief-homepage-redesign-preview.html")

MONTHS = {m: i + 1 for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July",
     "August", "September", "October", "November", "December"])}
MON_ABBR = {v: k[:3] for k, v in MONTHS.items()}

SEC_LABEL = {"ai": "AI", "chips": "Chips &amp; Hardware",
             "bigtech": "Big Tech", "business": "Business &amp; Markets",
             "security": "Security &amp; Privacy"}
KIND_BY_FILE = {
    "2026-11-18-nvidia-earnings-blowout.html": "Earnings",
    "2026-11-04-amd-record-quarter-ai-data-center.html": "Earnings",
    "2026-11-03-apple-record-quarter-ternus.html": "Earnings",
    "2026-11-13-nvidia-huang-resigns-fallout.html": "Developing",
    "2026-11-24-nvidia-reinstates-huang.html": "Developing",
}

BREAKING_CSS = """
  /* ---------- Breaking news (inserted at the breaking-slot marker) ---------- */
  .breaking{border:2px solid #FF5A3C; border-radius:14px; background:var(--surface); padding:20px 22px 18px; margin:26px 0 6px}
  .breaking-head{display:flex; align-items:center; gap:9px; margin-bottom:10px}
  .breaking-dot{width:10px; height:10px; border-radius:50%; background:#FF5A3C; flex:none; animation:breaking-pulse 1.6s ease-in-out infinite}
  @keyframes breaking-pulse{0%,100%{opacity:1} 50%{opacity:.2}}
  .breaking-label{font-family:"IBM Plex Mono",monospace; font-size:13px; font-weight:600; text-transform:uppercase; letter-spacing:.08em; color:#FF5A3C}
  .breaking-time{font-family:"IBM Plex Mono",monospace; font-size:12px; color:var(--muted); margin-left:auto; text-align:right; white-space:nowrap}
  .breaking h2{font-family:"Bricolage Grotesque",sans-serif; font-weight:700; font-size:27px; line-height:1.22; margin:0 0 10px}
  .breaking p{font-size:16.5px; line-height:1.55; margin:0 0 12px}
  .breaking-links{display:flex; flex-wrap:wrap; gap:6px 20px; font-family:"IBM Plex Mono",monospace; font-size:12.5px; font-weight:600}
  .breaking-links a{text-decoration:none}
"""


def fail(msg):
    print("FAIL: " + msg)
    sys.exit(1)


def main():
    old = open(BASE + "/index.html", encoding="utf-8").read()
    prev = open(PREVIEW, encoding="utf-8").read()
    topics = json.load(open(BASE + "/tools/topics.json", encoding="utf-8"))

    # ---------- CSS: preview stylesheet minus the preview-strip rules ----------
    css = re.search(r"<style>(.*?)</style>", prev, re.S).group(1)
    css = css.replace("/* ---------- Preview strip ---------- */", "")
    css = re.sub(r"\.preview-strip\{[^}]*\}", "", css)
    assert "preview-strip" not in css
    css = css.rstrip() + "\n" + BREAKING_CSS

    # ---------- Head meta: everything from the old head up to its <style> ----------
    head_meta = old[:old.index("    <style>")]
    head_meta = re.sub(r'\s*<link rel="preconnect"[^>]*>', "", head_meta)
    head_meta = re.sub(r'\s*<link\s+href="https://fonts\.googleapis[^>]*>', "", head_meta, flags=re.S)
    fonts = re.search(r'<link href="https://fonts\.googleapis\.com/css2\?family=Bricolage[^>]*>',
                      prev).group(0)
    fonts = ('<link rel="preconnect" href="https://fonts.googleapis.com" />\n'
             '    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />\n'
             '    ' + fonts)

    # ---------- Body: start from the preview body ----------
    body = re.search(r"<body>(.*?)</body>", prev, re.S).group(1)
    body = re.sub(r'<div class="preview-strip">.*?</div>', "", body, flags=re.S)
    assert "preview-strip" not in body and "not live" not in body.lower()

    # Events bar -> regeneration markers (build-events.py fills them)
    body, n = re.subn(r'<div class="events-bar".*?</div>\s*</div>',
                      "<!-- events-strip -->\n<!-- /events-strip -->", body, flags=re.S)
    assert n == 1, "events bar replace: %d" % n

    # Brand + nav links -> relative
    body = body.replace('<a class="brand" href="https://dtbrief.com/"', '<a class="brand" href="/"')
    body = body.replace('href="https://dtbrief.com/events/"', 'href="events/"')

    # Breaking slot: first thing inside <main>
    body = body.replace("<main>", '<main>\n  <div class="wrap"><!-- breaking-slot --></div>', 1)

    # Hero markers around the left column
    body, n = re.subn(r'(<div class="hero-grid">\s*<div>)', r"\1<!-- hero-main -->", body)
    assert n == 1, "hero-main open: %d" % n
    body, n = re.subn(r'(</div>)\s*(<aside class="rundown")', r"<!-- /hero-main -->\1\n\n        \2", body)
    assert n == 1, "hero-main close: %d" % n
    body = body.replace('href="https://dtbrief.com/posts/2026-11-30-aws-reinvent-quick-ai-agents.html"',
                        'href="posts/2026-11-30-aws-reinvent-quick-ai-agents.html"')

    # Rundown: episode label markers + empty item markers (update_rundown.py fills)
    body, n = re.subn(r'<span class="ep">(EP\. [^<]*)</span>',
                      r'<span class="ep"><!-- rundown-ep -->\1<!-- /rundown-ep --></span>', body)
    assert n == 1, "rundown-ep: %d" % n
    body, n = re.subn(r'(<aside class="rundown".*?<ol>).*?(</ol>)',
                      r"\1<!-- episode-rundown --><!-- /episode-rundown -->\2",
                      body, flags=re.S)
    assert n == 1, "episode-rundown: %d" % n

    # ---------- Previous-briefings cards: real data from the old homepage ----------
    raw_cards = re.findall(r'<a class="post-card" href="([^"]+)">(.*?)</a>', old, re.S)
    assert len(raw_cards) >= 13, "only %d post-cards parsed" % len(raw_cards)
    cards_html = []
    for href, cbody in raw_cards[1:13]:  # skip today's (it is the hero)
        fname = href.split("/")[-1]
        topic = topics[fname].replace("big-tech", "bigtech")
        headline = re.search(r"<h3>(.*?)</h3>", cbody, re.S).group(1).strip()
        if headline.endswith("."):
            headline = headline[:-1]
        excerpt = re.search(r"<p>(.*?)</p>", cbody, re.S).group(1).strip()
        excerpt = re.sub(r"\s*Here is what[^.]*\.$", "", excerpt)  # boilerplate tail
        meta = re.search(r"([A-Z][a-z]+ \d+, \d+) &middot; ([^&]+) &middot; (Episode \d+)",
                         cbody)
        d = re.match(r"([A-Z][a-z]+) (\d+), (\d+)", meta.group(1))
        date_short = "%s %s, %s" % (MON_ABBR[MONTHS[d.group(1)]], d.group(2), d.group(3))
        read_time = meta.group(2).strip().lstrip("~")
        kind = KIND_BY_FILE.get(fname, "News")
        cards_html.append(
            '        <article class="card" data-section="%s">\n'
            '          <div class="meta"><span class="sec-tag %s">%s</span>'
            '<span>%s</span><span class="kind">%s</span></div>\n'
            '          <h3><a href="%s">%s</a></h3>\n'
            '          <p>%s</p>\n'
            '          <div class="foot"><span>%s</span><span>%s</span></div>\n'
            '        </article>'
            % (topic, topic, SEC_LABEL[topic], date_short, kind,
               href, headline, excerpt, read_time, meta.group(3)))
    body, n = re.subn(r'(<div class="cards" id="cards">).*?(\n\s*</div>\s*\n\s*<p id="filter-status")',
                      lambda m: m.group(1) + "\n" + "\n\n".join(cards_html) + m.group(2),
                      body, flags=re.S)
    assert n == 1, "cards replace: %d" % n

    # ---------- Timelines: real post URLs in document order ----------
    tl_urls = [
        "posts/2026-11-09-nvidia-board-probe-jensen-huang.html",
        "posts/2026-11-12-nvidia-board-oust-jensen-huang.html",
        "posts/2026-11-13-nvidia-huang-resigns-fallout.html",
        "posts/2026-11-16-huang-comeback-talk.html",
        "posts/2026-11-18-nvidia-earnings-blowout.html",
        "posts/2026-11-24-nvidia-reinstates-huang.html",
        "posts/2026-11-26-nvidia-credit-watch.html",
        "posts/2026-11-27-nvidia-southeast-asia-shipment-halt.html",
        "posts/2026-11-30-aws-reinvent-quick-ai-agents.html",
        "sections/chips.html",
        "posts/2026-10-27-anthropic-ipo-trillion-dollar-listing.html",
        "posts/2026-11-10-anthropic-fable-mythos-5-2.html",
        "posts/2026-11-11-anthropic-ipo-roadshow.html",
        "posts/2026-11-19-anthropic-ipo-83-record-debut.html",
        "posts/2026-11-20-anthropic-ipo-debut-first-day.html",
        "posts/2026-11-30-aws-reinvent-quick-ai-agents.html",
        "sections/business.html",
    ]
    tstart = body.index('<section class="block" id="timelines"')
    tend = body.index('<section class="block" id="learning"')
    region = body[tstart:tend]
    anchors = re.findall(r'href="[^"]*"', region)
    assert len(anchors) == len(tl_urls), \
        "timeline anchors: %d found, %d expected" % (len(anchors), len(tl_urls))
    it = iter(tl_urls)
    region = re.sub(r'href="[^"]*"', lambda m: 'href="%s"' % next(it), region)
    assert 'href="https://dtbrief.com/"' not in region, "timeline placeholders remain"
    body = body[:tstart] + region + body[tend:]

    # ---------- Learning Center: real lesson cards ----------
    lessons = json.load(open(BASE + "/tools/lessons.json", encoding="utf-8"))
    lessons_sorted = sorted(lessons, key=lambda L: L["date"])
    number = {L["slug"]: i + 1 for i, L in enumerate(lessons_sorted)}
    by_date = {L["date"]: L for L in lessons_sorted}

    def lesson_card(L, label=None, latest=False):
        d = re.match(r"(\d+)-(\d+)-(\d+)", L["date"])
        date_up = "%s %s, %s" % (MON_ABBR[int(d.group(2))].upper(), d.group(3), d.group(1))
        lab = label or ("LESSON %d" % number[L["slug"]])
        idattr = ' id="latest-lesson"' if latest else ""
        return (
            '          <article class="lesson"%s>\n'
            '            <div class="lmeta"><span>%s</span><span>%s</span></div>\n'
            '            <h3><a href="learn/%s.html">%s</a></h3>\n'
            '            <p>%s</p>\n'
            '          </article>'
            % (idattr, lab, date_up, L["slug"], L["title"], L["deck_short"]))

    latest = lessons_sorted[-1]
    assert latest["date"] == "2026-11-30", "latest lesson is %s" % latest["date"]
    new_lessons = "\n".join([
        lesson_card(latest, latest=True),
        lesson_card(by_date["2026-11-27"]),
        lesson_card(by_date["2026-11-10"], label="EXPLAINER"),
    ])
    body, n = re.subn(r'(<div class="lessons">).*?(\n\s*</div>\s*\n\s*</div>\s*\n\s*</div>\s*\n\s*</section>)',
                      lambda m: m.group(1) + "\n" + new_lessons + m.group(2),
                      body, flags=re.S)
    assert n == 1, "lessons replace: %d" % n

    # Signup form -> the real beehiiv subscribe page
    body = body.replace('action="https://franciscos-newsletter-df7908.beehiiv.com"',
                        'action="https://franciscos-newsletter-df7908.beehiiv.com/subscribe"')

    # ---------- Footer: transplant the shared site footer verbatim ----------
    footer = re.search(r"<!-- site-footer -->.*?<!-- /site-footer -->", old, re.S).group(0)
    body, n = re.subn(r'<footer class="site">.*?</footer>', footer, body, flags=re.S)
    assert n == 1, "footer replace: %d" % n

    # Cloudflare analytics (from the old page)
    analytics = re.search(r"<!-- Cloudflare Web Analytics -->.*?<!-- End Cloudflare Web Analytics -->",
                           old, re.S).group(0)
    script = re.search(r"<script>\n\(function\(\)\{.*?</script>", body, re.S).group(0)
    body = body.replace(script, script + "\n" + analytics)

    html = (head_meta + fonts + "\n    <style>" + css + "    </style>\n  </head>\n  <body>"
            + body + "\n  </body>\n</html>\n")
    assert 'href="https://dtbrief.com/"' not in html, "placeholder links remain"
    assert "dtbrief-homepage-redesign-preview" not in html
    open(BASE + "/index.html", "w", encoding="utf-8").write(html)
    print("new index.html written: %d bytes" % len(html))


if __name__ == "__main__":
    main()
