#!/usr/bin/env python3
"""Regenerate the CES 2027 hub (dtbrief.com/ces-2027/) — PRE-LAUNCH
edition (Pepe approved live Dec 29, 2026 from preview
ces-hub-pre-launch-preview): countdown, five things to watch, PT/ET
schedule tabs with watch links, coverage timeline, working guide
signup (data-nl-form, source ces-hub). Live until Jan 3, 2027, when
the ces-live-hub-jan3 job replaces it with the live-coverage design
(preview ces-2027-live-coverage-preview). Guard: refuses to rebuild
on/after Jan 3, 2027 ET unless --force, so a stray rerun can never
revert the live hub to pre-launch. Inherits the archive.html shell."""
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ROOT, "tools", "ces2027.json")
SHELL_SRC = os.path.join(ROOT, "archive.html")
OUT_DIR = os.path.join(ROOT, "ces-2027")


def _load_topnav():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "set_topnav", os.path.join(ROOT, "tools", "set-topnav.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TOPNAV = _load_topnav()

EXTRA_CSS = """
      .ces-kicker{font-family:"IBM Plex Mono",monospace;font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:600}
      .ces-lede{font-size:18px;color:var(--ink-soft);max-width:760px;line-height:1.6}
      .ces-count{display:flex;gap:10px;flex-wrap:wrap;margin:22px 0}
      .ces-count div{background:var(--card);border:1px solid var(--rule);border-radius:14px;padding:12px 16px;min-width:82px;text-align:center}
      .ces-count b{font-family:Sora,sans-serif;font-size:30px;display:block;color:var(--accent)}
      .ces-count span{font-family:"IBM Plex Mono",monospace;font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--ink-faint)}
      .ces-signup{background:var(--card);border:1px solid var(--rule);border-left:4px solid #FFC800;border-radius:16px;padding:20px;margin:22px 0}
      .ces-signup h3{font-family:Sora,sans-serif;margin:0 0 6px;font-size:20px;color:var(--ink)}
      .ces-signup form{display:flex;gap:10px;flex-wrap:wrap;margin-top:12px}
      .ces-signup input{flex:1 1 240px;min-height:48px;border-radius:10px;border:1px solid var(--rule);background:var(--paper);color:var(--ink);padding:0 14px;font:inherit}
      .ces-cta{background:var(--accent);color:#04121C;border:0;border-radius:10px;padding:0 20px;min-height:48px;font-weight:600;cursor:pointer;font:inherit}
      html[data-theme="light"] .ces-cta{color:#fff}
      .ces-signup .nl-msg{flex-basis:100%;color:var(--accent);font-weight:600;min-height:1.4em;margin:0}
      .ces-sec{margin-top:44px}
      .ces-sec h2{font-family:Sora,sans-serif;font-size:clamp(24px,4vw,34px);margin:6px 0 8px;color:var(--ink)}
      .ces-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:16px;margin-top:18px}
      .ces-card{background:var(--card);border:1px solid var(--rule);border-radius:16px;padding:20px}
      .ces-card h3{font-family:Sora,sans-serif;margin:0 0 6px;font-size:19px;color:var(--ink)}
      .ces-num{font-family:"IBM Plex Mono",monospace;color:#B25E00;font-weight:600}
      html[data-theme="dark"] .ces-num{color:#FFC800}
      .ces-when{font-family:"IBM Plex Mono",monospace;font-size:13px;color:var(--accent);margin:6px 0}
      .ces-why{color:var(--ink-soft);line-height:1.6}
      .ces-look{font-size:14px;border-top:1px solid var(--rule);padding-top:10px;margin-top:12px;color:var(--ink-soft);line-height:1.6}
      .ces-tabs{display:flex;gap:8px;flex-wrap:wrap;margin:18px 0}
      .ces-tab{background:var(--card);color:var(--ink);border:1px solid var(--rule);border-radius:999px;padding:10px 16px;min-height:44px;font-weight:600;cursor:pointer;font:inherit}
      .ces-tab[aria-selected="true"]{background:var(--accent);color:#04121C;border-color:var(--accent)}
      html[data-theme="light"] .ces-tab[aria-selected="true"]{color:#fff}
      .ces-row{display:grid;grid-template-columns:230px 1fr auto;gap:16px;align-items:start;background:var(--card);border:1px solid var(--rule);border-radius:14px;padding:16px;margin-bottom:10px}
      .ces-row .ces-time{font-family:"IBM Plex Mono",monospace;font-size:14px;color:var(--accent);font-weight:600}
      .ces-row h3{font-family:Sora,sans-serif;margin:0 0 4px;font-size:17px;color:var(--ink)}
      .ces-where{color:var(--ink-faint);font-size:14px}
      .ces-tune{display:inline-block;background:#FF5A3C;color:#fff;font-family:"IBM Plex Mono",monospace;font-size:11px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;border-radius:999px;padding:3px 9px;margin-left:8px;vertical-align:middle}
      .ces-watch{font-weight:600;color:var(--accent)}
      .ces-note{background:var(--accent-soft);border:1px dashed var(--rule);border-radius:14px;padding:16px;color:var(--ink-soft);margin-top:14px;line-height:1.6}
      .ces-timeline{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-top:18px}
      .ces-timeline div{background:var(--card);border-top:3px solid var(--accent);border-radius:12px;padding:14px;color:var(--ink-soft);line-height:1.55}
      .ces-timeline b{font-family:"IBM Plex Mono",monospace;color:#B25E00;display:block;margin-bottom:6px}
      html[data-theme="dark"] .ces-timeline b{color:#FFC800}
      .ces-foot{margin-top:40px;color:var(--ink-faint);font-size:13.5px;line-height:1.6}
      [hidden]{display:none!important}
      @media(max-width:640px){.ces-row{grid-template-columns:1fr;gap:6px}.ces-count div{min-width:70px;flex:1}.ces-signup form{flex-direction:column}.ces-cta{width:100%}}
"""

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
        ('content="https://dtbrief.com/archive.html"', 'content="%s"' % url),
        ('<link rel="canonical" href="https://dtbrief.com/archive.html" />',
         '<link rel="canonical" href="%s" />' % url),
        ("<strong>Archive</strong>", "<strong>CES 2027</strong>"),
        ("Every story, newest first", "Special coverage, Jan 4\u20139"),
    ]
    for old, new in swaps:
        assert old in top, "shell anchor missing: %r" % old
        top = top.replace(old, new)
    top = top.replace('href="favicon.svg"', 'href="../favicon.svg"')
    # Current v3 asset token (Dec 31, 2026 search fix); archive shell lags.
    top = re.sub(r"(/assets/v3\.(?:css|js)\?v=)[0-9A-Za-z-]+",
                 r"\g<1>20261231-search1", top)
    # Per-event OG card (shared with the CES guide).
    top = top.replace("https://dtbrief.com/assets/og-card-1200x630.png",
                      "https://dtbrief.com/assets/og/events/ces-2027.jpg")
    top = TOPNAV.apply_to_html(top, "../", "ces")
    assert "</style>" in top
    top = top.replace("</style>", EXTRA_CSS + "    </style>", 1)
    fmark = "    <!-- site-footer -->"
    assert fmark in shell_html, "site footer not found in archive.html shell"
    tail = fmark + shell_html.split(fmark, 1)[1]
    tail = re.sub(r'href="(?!https?:|//|#|mailto:)([^"]+)"',
                  r'href="../\1"', tail)
    tail = tail.replace('  <script src="search.js" defer></script>\n', "")
    return top, tail


SIGNUP_TOP = """
        <div class="ces-signup">
          <h3>Get the free CES 2027 guide + the daily briefing</h3>
          <p class="ces-why"><em>CES 2027: The 10 Announcements That Will Matter</em> &mdash; our free PDF guide to Media Days and the show floor, in your welcome email when you confirm. Plus CES week in your inbox by 7 AM ET: the stories that matter, plain English, signed by a real editor. Free, no spam, unsubscribe anytime.</p>
          <form data-nl-form data-source="ces-hub"><input type="email" name="email" required placeholder="you@example.com" aria-label="Email address"><button type="submit" class="ces-cta">Send my free guide</button><p class="nl-msg" role="status" aria-live="polite"></p></form>
          <a href="/subscribe/?src=ces-hub">See what you get &rarr;</a>
        </div>
"""

SIGNUP_BOTTOM = """
        <div class="ces-signup">
          <h3>Don&rsquo;t watch CES alone. Get the guide.</h3>
          <p class="ces-why">Free PDF guide in your welcome email, then CES week by 7 AM ET. Plain English, no noise, unsubscribe anytime.</p>
          <form data-nl-form data-source="ces-hub"><input type="email" name="email" required placeholder="you@example.com" aria-label="Email address"><button type="submit" class="ces-cta">Send my free guide</button><p class="nl-msg" role="status" aria-live="polite"></p></form>
        </div>
"""

WATCH = [
    ("01 &middot; SAMSUNG", "The First Look: the next era of TV",
     "Mon Jan 4 &middot; 7:00 PM PT / 10:00 PM ET &middot; Wynn + livestream",
     "Samsung goes first and sets the bar. Its theme is &ldquo;The Next Era of TV Begins,&rdquo; with AI across TVs, home appliances and mobile devices &mdash; whatever it promises Monday night is what every other TV maker has to answer all week.",
     "real prices and ship dates, or AI demos with no date attached. That difference is the story."),
    ("02 &middot; LG", "CLOiD, the home robot, gets legs",
     "Tue Jan 5 &middot; 8:00 AM PT / 11:00 AM ET &middot; Mandalay Bay + livestream",
     "LG will show its CLOiD humanoid in two-legged form for the first time, under &ldquo;Physical AI Moves Life Forward.&rdquo; Robots that walk on stage are easy. Robots that do a chore in your kitchen are the hard part.",
     "one complete task, start to finish &mdash; and any price or sale date. LG has announced neither."),
    ("03 &middot; AMD", "The chips inside your next laptop",
     "Tue Jan 5 &middot; 10:00 AM PT / 1:00 PM ET &middot; Jack Huynh",
     "AMD promises 50+ AI advancements across PCs, gaming, physical AI, data center and automotive &mdash; but has named no new chip, price or date. What it names here decides what 2027 laptops can do, and what they cost.",
     "named products with dates. Note: Jack Huynh presents, not CEO Lisa Su."),
    ("04 &middot; WAYMO", "Driverless cars, from the person running them",
     "Tue Jan 5 &middot; 6:30 PM PT / 9:30 PM ET &middot; Venetian",
     "Waymo co-CEO Tekedra Mawakana keynotes on safety, international expansion and the fleet &mdash; while Waymo already carries public riders in Las Vegas, its 15th U.S. market. This is the &ldquo;is it coming to my city, and is it safe?&rdquo; talk.",
     "new cities or countries named, and how the safety bar is measured."),
    ("05 &middot; LENOVO", "Human + AI, on the Sphere stage",
     "Wed Jan 6 &middot; 5:00 PM PT / 8:00 PM ET &middot; Sphere + livestream",
     "Lenovo&rsquo;s Yuanqing Yang shares the Sphere stage with AMD&rsquo;s Lisa Su, Intel&rsquo;s Lip-Bu Tan and Yann LeCun to show a &ldquo;Human + AI&rdquo; future with Hybrid AI. It&rsquo;s the one stage where the PC giants have to agree in public on what AI on your own machine is for.",
     "anything you can buy this year, underneath the spectacle."),
]

# (panel, [(time, event_html, where, watch_label, watch_href)])
SCHEDULE = [
    ("mon", "Monday Jan 4", [
        ("1:00 PM PT / 4:00 PM ET", "ShowStoppers LaunchIt",
         "Startup first looks &middot; Mandalay Bay", None, None),
        ("3:00 PM PT / 6:00 PM ET", "CTA Tech Trends to Watch",
         "Mandalay Bay", None, None),
        ("4:00&ndash;7:00 PM PT / 7:00&ndash;10:00 PM ET", "CES Unveiled",
         "100+ exhibitors preview &middot; Mandalay Bay", None, None),
        ("7:00 PM PT / 10:00 PM ET",
         'Samsung The First Look<span class="ces-tune">Tune in</span>',
         "TM Roh keynote &middot; Wynn / livestream",
         "Watch: Samsung Newsroom / YouTube / TV Plus",
         "https://news.samsung.com/us/samsung-electronics-unveils-wide-range-new-2027-products-the-first-look"),
    ]),
    ("tue", "Tuesday Jan 5", [
        ("8:00 AM PT / 11:00 AM ET",
         'LG World Premiere<span class="ces-tune">Tune in</span>',
         "CLOiD reveal &middot; Mandalay Bay (Volkswagen same slot)",
         "Watch: LG site / YouTube / X",
         "https://www.lg.com/us/newsroom/corporate/lg-electronics-to-showcase-lifes-good-where-physical-ai-moves-life-forward-at-ces-2027"),
        ("9:00 AM PT / 12:00 PM ET", "Bosch press conference",
         "Mandalay Bay (ADT same slot)", "Watch: Bosch livestream",
         "https://www.bosch-presse.de/pressportal/de/en/ces-2027-livestream.html"),
        ("10:00 AM PT / 1:00 PM ET",
         'AMD press conference keynote<span class="ces-tune">Tune in</span>',
         "Jack Huynh &middot; Mandalay Bay (Chamberlain Group same slot)",
         "Watch: register for AMD livestream",
         "https://www.amd.com/en/corporate/events/ces.html"),
        ("11:00 AM PT / 2:00 PM ET", "Siemens Media Day",
         "Roland Busch &middot; Mandalay Bay", "Siemens CES page",
         "https://www.siemens.com/en-us/events/siemens-at-ces/"),
        ("1:00 PM PT / 4:00 PM ET", "Kia", "Mandalay Bay",
         "No stream confirmed", None),
        ("2:00&ndash;4:45 PM PT / 5:00&ndash;7:45 PM ET",
         "Brunswick &middot; Hisense &middot; Bosch",
         "Show-floor press conferences &middot; LVCC",
         "No stream confirmed", None),
        ("6:30 PM PT / 9:30 PM ET", "Waymo keynote &mdash; Tekedra Mawakana",
         "Venetian, Palazzo Ballroom", "Keynotes: ces.tech",
         "https://www.ces.tech/keynote"),
    ]),
    ("floor", "Show floor Jan 6&ndash;7", [
        ("Wed 8:30 AM PT / 11:30 AM ET",
         "CTA State of the Industry + Warner Music keynote",
         "Robert Kyncl &middot; Venetian", "Keynotes: ces.tech",
         "https://www.ces.tech/keynote"),
        ("Wed 10:00 AM PT / 1:00 PM ET", "Show floor opens",
         "LVCC + Venetian, through Sat Jan 9", None, None),
        ("Wed 10:40 AM PT / 1:40 PM ET",
         "CES Foundry keynote &mdash; Cristiano Amon, Qualcomm",
         "Fontainebleau", "Keynotes: ces.tech",
         "https://www.ces.tech/keynote"),
        ("Wed 11:00 AM PT / 2:00 PM ET",
         "C Space keynote: WPP &mdash; Cindy Rose", "ARIA",
         "Keynotes: ces.tech", "https://www.ces.tech/keynote"),
        ("Wed 5:00 PM PT / 8:00 PM ET",
         'Lenovo Tech World @ CES<span class="ces-tune">Tune in</span>',
         "Yuanqing Yang &middot; Sphere (separate ticket in person)",
         "Watch: live.ces.tech / YouTube / X / Facebook / LinkedIn",
         "https://www.ces.tech/keynote"),
        ("Thu 10:00 AM PT / 1:00 PM ET",
         "C Space keynote: Take-Two &mdash; Strauss Zelnick", "ARIA",
         "Keynotes: ces.tech", "https://www.ces.tech/keynote"),
    ]),
]

PAGE_JS = """
        <script>
        (function(){
          var target = Date.UTC(2027,0,4,16,0,0); // Jan 4 2027 8:00 AM PT / 11:00 AM ET
          function pad(n){return (n<10?'0':'')+n;}
          function tick(){
            var diff = Math.max(0, target - Date.now());
            var d=Math.floor(diff/86400000), h=Math.floor(diff%86400000/3600000),
                m=Math.floor(diff%3600000/60000), s=Math.floor(diff%60000/1000);
            var el;
            if(el=document.getElementById('cd-d'))el.textContent=d;
            if(el=document.getElementById('cd-h'))el.textContent=pad(h);
            if(el=document.getElementById('cd-m'))el.textContent=pad(m);
            if(el=document.getElementById('cd-s'))el.textContent=pad(s);
          }
          tick(); setInterval(tick,1000);
          document.querySelectorAll('[data-ces-tab]').forEach(function(btn){
            btn.addEventListener('click',function(){
              document.querySelectorAll('[data-ces-tab]').forEach(function(b){b.setAttribute('aria-selected', b===btn?'true':'false');});
              document.querySelectorAll('[data-ces-panel]').forEach(function(p){p.hidden = p.getAttribute('data-ces-panel')!==btn.getAttribute('data-ces-tab');});
            });
          });
        })();
        </script>
"""


def index_page(reg):
    title = "CES 2027 &mdash; Daily Tech Briefing"
    desc = ("CES 2027 covered live online by credentialed media: five "
            "things to watch, Media Days January 4-5 and show floor "
            "January 6-9 schedule in PT and ET, free guide signup.")
    top, tail = shell(title, desc, "https://dtbrief.com/ces-2027/")
    p = [top, '      <article>\n']
    p.append('        <div class="ces-kicker">CES 2027 &middot; Las Vegas '
             '&middot; Media Days Jan 4&ndash;5 &middot; Show floor '
             'Jan 6&ndash;9</div>\n')
    p.append('        <h1>CES starts before the doors open.</h1>\n')
    p.append('        <p class="ces-lede">The big announcements land Monday '
             'and Tuesday, before the show floor opens Wednesday. Here are '
             'the five things actually worth your time, when to watch them '
             'in Eastern time, and how DTBrief will cover the week &mdash; '
             'online from New Jersey, Jan 4&ndash;9, with the wrap on '
             'Jan 10. No noise, just signal.</p>\n')
    p.append('        <div class="ces-kicker">Countdown to Media Days '
             '&mdash; Mon Jan 4, 2027, 8:00 AM PT / 11:00 AM ET</div>\n')
    p.append('        <div class="ces-count" aria-live="off">'
             '<div><b id="cd-d">&ndash;</b><span>Days</span></div>'
             '<div><b id="cd-h">&ndash;</b><span>Hours</span></div>'
             '<div><b id="cd-m">&ndash;</b><span>Minutes</span></div>'
             '<div><b id="cd-s">&ndash;</b><span>Seconds</span></div>'
             '</div>\n')
    p.append(SIGNUP_TOP)

    # Five things to watch
    p.append('        <section class="ces-sec" aria-labelledby="watch-h">\n')
    p.append('          <div class="ces-kicker">The editorial core</div>\n')
    p.append('          <h2 id="watch-h">Five things to watch &mdash; '
             'and why</h2>\n')
    p.append('          <p class="ces-lede">Not a schedule. A reason to '
             'tune in. Everything below is public and announced; where a '
             'company has named no price or date, we say so.</p>\n')
    p.append('          <div class="ces-grid">\n')
    for num, head, when, why, look in WATCH:
        p.append('            <article class="ces-card">'
                 '<div class="ces-num">%s</div><h3>%s</h3>'
                 '<div class="ces-when">%s</div>'
                 '<p class="ces-why"><strong>Why it matters:</strong> %s</p>'
                 '<p class="ces-look"><strong>Look for:</strong> %s</p>'
                 '</article>\n' % (num, head, when, why, look))
    p.append('          </div>\n        </section>\n')

    # Schedule tabs
    p.append('        <section class="ces-sec" aria-labelledby="sched-h">\n')
    p.append('          <div class="ces-kicker">Schedule &middot; all '
             'times PT + ET</div>\n')
    p.append('          <h2 id="sched-h">When to tune in</h2>\n')
    p.append('          <p class="ces-lede">Las Vegas runs on Pacific '
             'time; your couch probably doesn&rsquo;t. Every time below '
             'shows both. <span class="ces-tune">Tune in</span> marks the '
             'few we&rsquo;d set an alarm for.</p>\n')
    p.append('          <div class="ces-tabs" role="tablist" '
             'aria-label="Schedule days">\n')
    for i, (key, label, rows) in enumerate(SCHEDULE):
        p.append('            <button class="ces-tab" role="tab" '
                 'aria-selected="%s" data-ces-tab="%s" type="button">%s'
                 '</button>\n' % ("true" if i == 0 else "false", key, label))
    p.append('          </div>\n')
    for i, (key, label, rows) in enumerate(SCHEDULE):
        p.append('          <div data-ces-panel="%s"%s>\n'
                 % (key, "" if i == 0 else " hidden"))
        for time, event, where, watch, href in rows:
            if href:
                side = ('<a class="ces-watch" href="%s">%s</a>'
                        % (html.escape(href, quote=True), watch))
            elif watch:
                side = '<div class="ces-where">%s</div>' % watch
            else:
                side = '<div></div>'
            p.append('            <div class="ces-row">'
                     '<div class="ces-time">%s</div>'
                     '<div><h3>%s</h3><div class="ces-where">%s</div></div>'
                     '%s</div>\n' % (time, event, where, side))
        p.append('          </div>\n')
    p.append('          <div class="ces-note"><strong>CES Foundry note:'
             '</strong> the AI + quantum program runs Wed&ndash;Fri, '
             'Jan 6&ndash;8 at Fontainebleau, starting Wednesday. '
             'It&rsquo;s noted here, under the schedule, so it never reads '
             'as a Thursday event.</div>\n')
    p.append('          <div class="ces-note"><strong>Watch-link warning:'
             '</strong> keynotes stream on the official CES YouTube '
             'channel and live.ces.tech, but on Dec 29 those YouTube '
             'pages listed start times more than three hours too early. '
             'Trust the PT/ET times above, not a video countdown.</div>\n')
    p.append('        </section>\n')

    # Coverage plan
    p.append('        <section class="ces-sec" aria-labelledby="cov-h">\n')
    p.append('          <div class="ces-kicker">Coverage plan</div>\n')
    p.append('          <h2 id="cov-h">How DTBrief covers it</h2>\n')
    p.append('          <p class="ces-lede">Online from New Jersey &mdash; '
             'not in Las Vegas, and we won&rsquo;t pretend otherwise. '
             'Announcements as they land, linked to the originals.</p>\n')
    p.append('          <div class="ces-timeline">\n')
    for when, what in [
            ("JAN 4&ndash;5",
             "Media Days. Hub updates as Samsung, LG, AMD and the rest "
             "announce."),
            ("JAN 5&ndash;8 &middot; 7 AM ET",
             "The briefing leads with CES, plain English, about 11 "
             "minutes."),
            ("JAN 6&ndash;9",
             "Show floor, covered online. From the Source links to "
             "company originals."),
            ("FRI JAN 8",
             "Leaders&rsquo; Desk: CES edition, plus Melody &amp; Ted "
             "discuss the week."),
            ("SUN JAN 10",
             "The wrap: best of CES, what to actually buy or watch.")]:
        p.append('            <div><b>%s</b>%s</div>\n' % (when, what))
    p.append('          </div>\n')
    p.append('          <p class="ces-lede">New to the show? Read the '
             '<a href="../events/ces-2027.html">evergreen CES 2027 guide</a> '
             '&mdash; what CES is, where it happens, and how to watch from '
             'home.</p>\n')
    p.append('        </section>\n')

    p.append('        <section class="ces-sec">\n')
    p.append(SIGNUP_BOTTOM)
    p.append('        </section>\n')
    p.append('        <p class="ces-foot">Schedule checked Dec 29, 2026 '
             'against CTA and company pages; times can change. Sources: '
             '<a href="https://www.ces.tech/keynote">ces.tech keynotes</a> '
             'and the company watch links above. CES is a trademark of '
             'the Consumer Technology Association. Coverage is independent; '
             'announcements link to original sources.</p>\n')
    p.append(PAGE_JS)
    p.append('      </article>\n    </div>\n\n')
    p.append(tail)
    page = "".join(p)
    assert "cloudflareinsights" in page, "analytics beacon missing"
    assert "ces-2027/" in page, "nav link missing"
    assert page.count('data-nl-form') == 2, "signup forms missing"
    assert "Preview only" not in page, "preview-only text leaked"
    return page


def main():
    import sys
    from datetime import datetime
    from zoneinfo import ZoneInfo
    today = datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    if today >= "2027-01-03" and "--force" not in sys.argv:
        raise SystemExit(
            "Refusing: pre-launch hub ends Jan 3, 2027 (live-coverage "
            "design takes over). Use --force only to restore pre-launch.")
    with open(REGISTRY, encoding="utf-8") as f:
        reg = json.load(f)
    os.makedirs(OUT_DIR, exist_ok=True)
    page = index_page(reg)
    out = os.path.join(OUT_DIR, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print("ces-2027/index.html: pre-launch,", len(page), "bytes")


if __name__ == "__main__":
    main()
