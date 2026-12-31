#!/usr/bin/env python3
"""Generate the topic section pages for dtbrief.com (Nov 14, 2026).

Reads tools/topics.json (post filename -> one topic key), extracts each
post's headline (<h1>), summary (<p class="deck">) and read time from the
post's own HTML, and writes sections/<key>.html for the five topics plus
sections/index.html, using archive.html as the page shell (prefix "../").
Re-run after adding/classifying a post; include sections/ in the push."""
import glob, html, json, os, re
from datetime import datetime, date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

SECTIONS = [
    ("ai", "AI", "Models, agents and the labs building them, explained plainly."),
    ("chips", "Chips & Hardware", "The silicon the AI race runs on — Nvidia, AMD and the supply chain."),
    ("big-tech", "Big Tech", "Apple, Google, Meta, Microsoft and the platform giants."),
    ("business", "Business & Markets", "Deals, IPOs, earnings and the money moving tech."),
    ("security", "Security & Privacy", "Breaches, security models and staying safe online."),
]

def _load_topnav():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "set_topnav", os.path.join(HERE, "set-topnav.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TOPNAV = _load_topnav()

def _load_footer():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "add_footer", os.path.join(HERE, "add-footer.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


FOOTER = _load_footer()

topics = json.load(open(os.path.join(HERE, "topics.json"), encoding="utf-8"))
shell = open(os.path.join(ROOT, "archive.html"), encoding="utf-8").read()
home = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()


def _extract_newsletter(html_text):
    """Balanced-div scan for the homepage's newsletter band — the band's
    beehiiv form contains nested divs, so a flat regex to the first
    </div> truncates it."""
    start = html_text.find('<div class="newsletter-band')
    if start < 0:
        return ""
    depth, i = 0, start
    while True:
        open_at = html_text.find("<div", i)
        close_at = html_text.find("</div>", i)
        if close_at < 0:
            return ""
        if 0 <= open_at < close_at:
            depth += 1
            i = open_at + 4
        else:
            depth -= 1
            i = close_at + 6
            if depth == 0:
                return html_text[start:i]


NEWSLETTER = _extract_newsletter(home).strip()
# Atlas-first signup (Pepe, Dec 31, 2026): CES guide is a dated extra,
# removed by the builder after Jan 9, 2027 (daily rebuild carries it).
_ces_extra = (" Until January 9, your welcome email also carries the "
              "free CES 2027 guide.") if date.today() <= date(2027, 1, 9) else ""
NEWSLETTER = NEWSLETTER.replace(
    "Get the free CES 2027 guide + the daily briefing",
    "Get the free 60-Second AI Atlas + the daily briefing").replace(
    "<em>CES 2027: The 10 Announcements That Will Matter</em> "
    "(free PDF in your welcome email) + weekday tech",
    "The free <em>60-Second AI Atlas</em> (PDF in your welcome email)"
    + _ces_extra + " Weekday tech")


def plain(fragment):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()


def post_info(fname):
    text = open(os.path.join(ROOT, "posts", fname), encoding="utf-8").read()
    h1 = re.search(r"<h1>(.*?)</h1>", text, re.S).group(1)
    deck = re.search(r'<p class="deck">(.*?)</p>', text, re.S).group(1).strip()
    mins = re.search(r"(\d+) min read", text)
    date = datetime.strptime(fname[:10], "%Y-%m-%d").strftime("%B %-d, %Y")
    return {"file": fname, "headline": plain(h1), "deck": deck,
            "date": date, "mins": mins.group(1) if mins else None}


def shell_for(title, desc, url, meta_strong, meta_sub):
    p = shell
    p = p.replace("<title>Archive — Daily Tech Briefing</title>", f"<title>{title}</title>")
    p = p.replace('content="Every story from every Daily Tech Briefing, newest first — each linked to the original reporting."',
                  f'content="{desc}"')
    p = p.replace('<meta property="og:title" content="Archive — Daily Tech Briefing" />',
                  f'<meta property="og:title" content="{title}" />')
    p = p.replace('<meta property="og:url" content="https://dtbrief.com/archive.html" />',
                  f'<meta property="og:url" content="{url}" />')
    p = p.replace('<link rel="canonical" href="https://dtbrief.com/archive.html" />',
                  f'<link rel="canonical" href="{url}" />')
    p = p.replace('<link rel="icon" type="image/svg+xml" href="favicon.svg" />',
                  '<link rel="icon" type="image/svg+xml" href="../favicon.svg" />')
    p = re.sub(r"<strong>Archive</strong><span>Every story, newest first</span>",
               f"<strong>{meta_strong}</strong><span>{meta_sub}</span>", p)
    # Header: the set-topnav.py block is regenerated per page in
    # write_page (prefix ../, the section's own active state) — the old
    # .topnav string swaps are gone.
    p = p.replace('  <script src="search.js" defer></script>\n', '')
    return p


def article(kicker, h1, deck, byline_note, cards_html):
    body = ['      <article>',
            '        <div class="dateline-row">',
            f'          <span class="kicker">{kicker}</span>',
            '        </div>', '',
            f'        <h1>{h1}</h1>', '',
            f'        <p class="deck">{deck}</p>', '',
            '        <div class="byline">',
            '          <span class="who">Daily Tech Briefing</span>',
            '          <span class="dot" aria-hidden="true"></span>',
            f'          <span>{byline_note}</span>',
            '        </div>', '',
            cards_html, '',
            '        ' + NEWSLETTER,
            '      </article>']
    return "\n".join(body)


def card(href, kicker, headline, deck_html, meta):
    return (f'        <a class="post-card" href="{href}">\n'
            f'          <span class="kicker">{kicker}</span>\n'
            f'          <h3>{headline}</h3>\n'
            f'          <p>{deck_html}</p>\n'
            f'          <span class="meta">{meta}</span>\n'
            f'        </a>')


def write_page(fname, page_shell, article_html, active=None):
    p, n = re.subn(r"      <article>.*?</article>", lambda _: article_html,
                   page_shell, count=1, flags=re.S)
    assert n == 1, f"article replace failed: {fname}"
    p = TOPNAV.apply_to_html(p, "../", active)
    # The archive.html shell carries a root-prefixed footer; section pages
    # live one level down, so swap in the "../" footer block (Nov 17 fix:
    # footer links 404'd from every section page).
    p, n = FOOTER.BLOCK_RE.subn(lambda _: FOOTER.footer_html("../"), p, count=1)
    assert n == 1, f"footer replace failed: {fname}"
    out = os.path.join(ROOT, "sections", fname)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write(p)
    print("wrote sections/" + fname, len(p))


HUB = {
    "ai": {
        "lessons": ["2026-11-10-ai-agents-explained",
                    "2026-12-04-ai-inference-explained",
                    "2026-12-30-model-weights-explained",
                    "2026-11-16-mixture-of-experts-explained",
                    "2026-12-02-open-weight-models-explained",
                    "2026-12-15-computer-use-explained"],
        "terms": [("AI agent", "ai-agents"), ("Inference", "ai-inference"),
                  ("Model weights", "model-weights"),
                  ("Prompt injection", "prompt-injection"),
                  ("Token", "token"), ("Context window", "context-window"),
                  ("Distillation", "distillation"), ("Training", "training"),
                  ("Fine-tuning", "fine-tuning"), ("Open-weight", "open-weight")],
        "take_kw": ["agent", "chatgpt", "ai labs", "anthropic"],
    },
    "chips": {
        "lessons": ["2026-11-18-on-device-ai-explained",
                    "2026-11-30-custom-ai-chips-explained",
                    "2026-12-18-advanced-packaging-explained",
                    "2026-12-23-rare-earths-explained",
                    "2026-12-09-export-controls-explained",
                    "2026-12-25-chip-bricking-explained"],
        "terms": [("HBM", "hbm"), ("Chiplet", "chiplet"),
                  ("Advanced packaging", "advanced-packaging"),
                  ("Rare earths", "rare-earths"),
                  ("Export controls", "export-controls"), ("NPU", "npu"),
                  ("TOPS", "tops"), ("Quantization", "quantization"),
                  ("On-device AI", "on-device-ai")],
        "take_kw": ["chip", "nvidia", "semiconductor"],
    },
    "big-tech": {
        "lessons": ["2026-12-15-computer-use-explained",
                    "2026-11-13-neoclouds-explained",
                    "2026-11-26-ebpf-explained"],
        "terms": [("Hyperscaler", "hyperscaler"),
                  ("GPU cluster", "gpu-cluster"), ("API", "api"),
                  ("Lock-in", "lock-in"), ("Sandbox", "sandbox"),
                  ("Computer use", "computer-use"), ("eBPF", "ebpf"),
                  ("InfiniBand", "infiniband")],
        "take_kw": ["microsoft", "gates", "google", "apple", "meta"],
    },
    "business": {
        "lessons": ["2026-11-13-neoclouds-explained",
                    "2026-12-09-export-controls-explained"],
        "terms": [("ARR", "arr"), ("Hyperscaler", "hyperscaler"),
                  ("Neoclouds", "neoclouds"), ("GPU cluster", "gpu-cluster"),
                  ("Export controls", "export-controls"),
                  ("Lock-in", "lock-in")],
        "take_kw": ["costs", "jobs", "congress"],
    },
    "security": {
        "lessons": ["2026-12-28-social-engineering-explained",
                    "2026-12-17-zero-day-vulnerabilities-explained",
                    "2026-12-01-post-quantum-cryptography-explained",
                    "2026-11-25-quantum-computing-explained"],
        "terms": [("Phishing", "phishing"),
                  ("Social engineering", "social-engineering"),
                  ("Zero-day vulnerabilities", "zero-day-vulnerabilities"),
                  ("Exploit", "exploit"), ("Patch", "patch"),
                  ("Prompt injection", "prompt-injection"),
                  ("Post-quantum cryptography", "post-quantum-cryptography")],
        "take_kw": ["safety", "regulate", "security"],
    },
}


def trim(text, limit=150):
    """1-2 line summary: plain text, sentence-aware truncation."""
    t = plain(text)
    if len(t) <= limit:
        return html.escape(t)
    cut = t[:limit].rsplit(". ", 1)[0]
    if len(cut) < 60:
        cut = t[:limit].rsplit(" ", 1)[0]
    return html.escape(cut.rstrip(" ,;:") + ".")


def today_briefing():
    """Clear link to today's briefing (fixes the floating story count):
    newest homepage JSON if present, else newest post."""
    import glob as _g
    files = sorted(_g.glob(os.path.join(
        os.path.dirname(ROOT), "techbriefing", "*-homepage.json")))
    if files:
        try:
            d = json.load(open(files[-1], encoding="utf-8"))
            ep = d["episode"]
            return (f"../{ep['post_url']}",
                    f"Today&rsquo;s briefing &mdash; Ep. {ep['no']}: "
                    + html.escape(ep["title_hl"]),
                    html.escape(ep["deck"]))
        except Exception:
            pass
    posts = sorted(glob.glob(os.path.join(ROOT, "posts", "*.html")))
    if posts:
        info = post_info(os.path.basename(posts[-1]))
        return ("../posts/" + info["file"],
                "Today&rsquo;s briefing: " + html.escape(info["headline"]),
                trim(info["deck"]))
    return None


def hub_cards(key, name, infos):
    """Topic hub (Pepe, Dec 31, 2026, AI preview approved + rolled to all
    five): today's briefing link, latest 3 stories, numbered Start here
    lessons, relevant Editor's Take, Recent <topic> stories (trimmed),
    basics-first terms. No filters. Data-driven; daily rebuild fresh."""
    cfg = HUB[key]
    lessons = json.load(open(os.path.join(HERE, "lessons.json"),
                             encoding="utf-8"))
    by_slug = {l["slug"]: l for l in lessons}
    out = []
    tb = today_briefing()
    if tb:
        out.append(card(tb[0], "Today&rsquo;s briefing", tb[1], tb[2],
                        "Read it &rarr;"))
    out.append(f"        <h2>Latest {html.escape(name)} stories</h2>")
    for i in infos[:3]:
        out.append(card("../posts/%s" % i["file"], html.escape(name),
                        html.escape(i["headline"]), trim(i["deck"]),
                        i["date"] + (f" &middot; {i['mins']} min read"
                                     if i["mins"] else "")))
    pinned = [by_slug[s] for s in cfg["lessons"] if s in by_slug]
    if pinned:
        out.append("        <h2>Start here</h2>")
        for n, l in enumerate(pinned, 1):
            out.append(card("../learn/%s.html" % l["slug"],
                            f"Lesson {n} of {len(pinned)}",
                            html.unescape(l["title"]),
                            trim(l["deck_short"]),
                            l["date_long"] + " &middot; " + l["read_time"]))
    takes = json.load(open(os.path.join(HERE, "takes.json"),
                           encoding="utf-8"))["takes"]
    rel = [t for t in takes if any(
        k in (t["headline"] + " " + t["dek"]).lower() for k in cfg["take_kw"])]
    if rel:
        t = max(rel, key=lambda x: x["date"])
        out.append("        <h2>Latest Editor&rsquo;s Take</h2>")
        out.append(card("../takes/%s.html" % t["slug"], "Editor's Take",
                        t["headline"], trim(t["dek"]), t["date_label"]))
    recent = infos[3:11]
    if recent:
        out.append(f"        <h2>Recent {html.escape(name)} stories</h2>")
        for i in recent:
            out.append(card("../posts/%s" % i["file"], html.escape(name),
                            html.escape(i["headline"]), trim(i["deck"]),
                            i["date"] + (f" &middot; {i['mins']} min read"
                                         if i["mins"] else "")))
    gloss = open(os.path.join(ROOT, "glossary", "index.html"),
                 encoding="utf-8").read()
    terms = [(t, a) for t, a in cfg["terms"] if 'id="%s"' % a in gloss]
    if terms:
        links = " &middot; ".join(
            '<a href="../glossary/#%s">%s</a>' % (a, html.escape(t))
            for t, a in terms)
        out.append(f"        <h2>{html.escape(name)} terms, defined plainly</h2>")
        out.append("        <p>%s</p>" % links)
    return "\n".join(out)


by_topic = {key: [] for key, _, _ in SECTIONS}
for fname, key in topics.items():
    assert key in by_topic, f"unknown topic {key} for {fname}"
    by_topic[key].append(post_info(fname))
for key in by_topic:
    by_topic[key].sort(key=lambda x: x["file"], reverse=True)

all_posts = {os.path.basename(p) for p in glob.glob(os.path.join(ROOT, "posts", "*.html"))}
missing = all_posts - set(topics)
if missing:
    print("WARNING unclassified posts:", sorted(missing))

for key, name, desc in SECTIONS:
    infos = by_topic[key]
    if key == "ai":
        desc = ("AI is the beat this briefing was built for: the models, "
                "the agents, and the labs racing to ship them, explained "
                "in plain English every weekday. Latest stories first, "
                "then the evergreen lessons, the Editor's Take, and the "
                "key terms.")
    else:
        desc = desc + (" Latest stories first, then the evergreen "
                       "lessons, recent stories, and the key terms, "
                       "explained in plain English.")
    cards = hub_cards(key, name, infos)
    write_page(f"{key}.html",
               shell_for(f"{name} — Daily Tech Briefing", desc,
                         f"https://dtbrief.com/sections/{key}.html", name, "Section"),
               article("Section", html.escape(name), html.escape(desc),
                       f"{len(infos)} {'story' if len(infos) == 1 else 'stories'}", cards),
               active=key)

overview = []
for key, name, desc in SECTIONS:
    infos = by_topic[key]
    latest = infos[0]["date"] if infos else "—"
    overview.append(card(f"{key}.html", "Section", html.escape(name), html.escape(desc),
                         f"{len(infos)} {'story' if len(infos) == 1 else 'stories'} &middot; Latest: {latest}"))
total = sum(len(v) for v in by_topic.values())
write_page("index.html",
           shell_for("Sections — Daily Tech Briefing",
                     "Browse the Daily Tech Briefing by topic: AI, chips and hardware, big tech, business and markets, security and privacy.",
                     "https://dtbrief.com/sections/", "Sections", "Browse by topic"),
           article("Sections", "Browse by topic",
                   "Every Daily Tech Briefing story, sorted into the five beats we cover.",
                   f"5 sections &middot; {total} stories",
                   "\n".join(overview)))
print("sections done:", {k: len(v) for k, v in by_topic.items()}, "total", total)
