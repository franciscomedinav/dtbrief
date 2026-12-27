#!/usr/bin/env python3
"""SEO pilot internal-linking loop (Pepe approved Dec 27, 2026).

Modes (all idempotent, marker-wrapped):
  post   posts/<file>.html  - 2-3 inline first-mention links to real
         glossary anchors / lesson pages + "Go deeper" footer block.
  lesson learn/<file>.html  - "Where this appears in the news" module
         (recent briefings that really mention the concept + parent
         topic hub + related glossary terms).
Only real existing targets are linked; matches come from
tools/lessons.json terms/titles and post text. Nothing invented.
Daily run: run `post` on the new briefing after link-today-lesson.py;
build-lesson.py runs `lesson` on each new lesson automatically.
"""
import glob
import html as html_mod
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LESSONS = json.load(open(os.path.join(ROOT, "tools", "lessons.json"),
                         encoding="utf-8"))
TOPICS = json.load(open(os.path.join(ROOT, "tools", "topics.json"),
                        encoding="utf-8"))
SECTION_NAMES = {"ai": "AI", "chips": "Chips & Hardware",
                 "big-tech": "Big Tech", "business": "Business & Markets",
                 "security": "Security & Privacy"}
LESSON_TOPIC_SECTION = {
    "AI Models": "ai", "Agents": "ai", "Building with AI": "ai",
    "AI for Science": "ai", "Robotics & New Interfaces": "ai",
    "Chips & Hardware": "chips", "Cloud & Infrastructure": "business",
    "Security & Quantum": "security"}
STOP = {"ai", "agent", "model", "kernel", "inference", "training",
        "data", "cloud", "chip", "chips", "security", "privacy"}


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def esc(s):
    return html_mod.escape(str(s), quote=False)


def glossary_anchors():
    try:
        h = open(os.path.join(ROOT, "glossary", "index.html"),
                 encoding="utf-8").read()
    except OSError:
        return set()
    return set(re.findall(r'id="(term-[^"]+)"', h))


def term_targets():
    """(term, href-from-posts, lesson_slug) longest first, deduped."""
    out, seen = [], set()
    for les in LESSONS:
        title_term = html_mod.unescape(les["title"]).split(", Explained")[0]
        anchors = glossary_anchors()
        cands = []
        for t in les.get("terms") or []:
            anchor = "term-" + slugify(t["term"])
            href = ("../glossary/#" + anchor if anchor in anchors
                    else "../learn/%s.html" % les["slug"])
            cands.append((t["term"], href))
        cands.append((title_term, "../learn/%s.html" % les["slug"]))
        for term, href in cands:
            k = term.lower()
            if k in seen or k in STOP or len(term) < 5:
                continue
            seen.add(k)
            out.append((term, href, les["slug"]))
    out.sort(key=lambda x: -len(x[0]))
    return out


def strip_old(h):
    h = re.sub(r'[ ]*<!-- seo-go-deeper -->.*?<!-- /seo-go-deeper -->\n?',
               "", h, flags=re.S)
    h = re.sub(r'[ ]*<!-- seo-where-news -->.*?<!-- /seo-where-news -->\n?',
               "", h, flags=re.S)
    h = re.sub(r'<a class="seo-gloss" href="[^"]*">(.*?)</a>', r"\1", h)
    return h


def inline_link(h, max_links=3):
    """Link first mentions inside article <p> text (not in links/tags)."""
    m = re.search(r"<article>.*?</article>", h, re.S)
    if not m:
        return h, []
    art, used = m.group(0), []
    # protect existing anchors and the today-lesson/go-deeper cards
    for term, href, _slug in term_targets():
        if len(used) >= max_links:
            break
        if href in art:
            continue
        pat = re.compile(r"(?<![\w\"'/=-])(" + re.escape(term) +
                         r")(?![\w-])", re.I)
        done = False
        parts = re.split(r"(<[^>]+>)", art)
        in_a = in_card = 0
        for i, part in enumerate(parts):
            if part.startswith("<"):
                if re.match(r"<a[\s>]", part):
                    in_a += 1
                elif part.startswith("</a>"):
                    in_a = max(0, in_a - 1)
                if 'class="source-card"' in part:
                    in_card += 1
                continue
            if in_a or done:
                continue
            mm = pat.search(part)
            if mm:
                parts[i] = (part[:mm.start()] +
                            '<a class="seo-gloss" href="%s">%s</a>'
                            % (href, mm.group(1)) + part[mm.end():])
                used.append((term, href))
                done = True
        if done:
            art = "".join(parts)
    return h[:m.start()] + art + h[m.end():], used


def post_mode(path):
    name = os.path.basename(path)
    h = strip_old(open(path, encoding="utf-8").read())
    h, used = inline_link(h)
    date = name[:10]
    lesson = next((l for l in LESSONS if l["date"] == date), None)
    items = []
    if lesson:
        items.append(
            '<li><strong>Concept explained:</strong> <a href="../learn/'
            '%s.html">%s</a> &mdash; %s</li>'
            % (lesson["slug"], esc(html_mod.unescape(lesson["title"])),
               esc(html_mod.unescape(lesson["deck_short"]))))
    gloss = [u for u in used if u[1].startswith("../glossary/")]
    if gloss:
        items.append(
            '<li><strong>Quick definition:</strong> <a href="%s">%s</a>'
            ' in the Glossary, defined in one plain-English sentence.</li>'
            % (gloss[0][1], esc(gloss[0][0])))
    items.append(
        '<li><strong>Listen:</strong> this briefing is read by Melody '
        'on the <a href="../shows/">Daily Tech Briefing show page</a>, '
        'with Spotify and Apple Podcasts links.</li>')
    sec = TOPICS.get(name)
    if sec:
        items.append(
            '<li><strong>More in this beat:</strong> follow '
            '<a href="../sections/%s.html">%s</a> for every briefing '
            'on this topic.</li>' % (sec, SECTION_NAMES[sec]))
    block = (
        "        <!-- seo-go-deeper -->\n"
        '        <div class="source-card">\n'
        '          <div class="sc-label">Go deeper on today&rsquo;s '
        'briefing</div>\n          <ul>\n            ' +
        "\n            ".join(items) +
        "\n          </ul>\n        </div>\n"
        "        <!-- /seo-go-deeper -->\n")
    anchor = '        <div class="episode-note">'
    if anchor in h:
        h = h.replace(anchor, block + anchor, 1)
    else:
        h = h.replace("      </article>", block + "      </article>", 1)
    open(path, "w", encoding="utf-8").write(h)
    return "post %s: %d inline links %s + go-deeper footer" % (
        name, len(used), [u[0] for u in used])


def plain(fragment):
    return re.sub(r"\s+", " ", html_mod.unescape(
        re.sub(r"<[^>]+>", " ", fragment))).strip()


def lesson_mode(path):
    slug = os.path.basename(path)[:-5]
    les = next((l for l in LESSONS if l["slug"] == slug), None)
    if not les:
        return "lesson %s: not in registry, skipped" % slug
    title_term = html_mod.unescape(les["title"]).split(", Explained")[0]
    needles = [title_term] + [t["term"] for t in les.get("terms") or []
                              if len(t["term"]) >= 6
                              and t["term"].lower() not in STOP]
    hits = []
    for p in sorted(glob.glob(os.path.join(ROOT, "posts", "*.html")),
                    reverse=True):
        if "weekly-discussion" in p:
            continue
        text = open(p, encoding="utf-8").read()
        body = plain(re.search(r"<article>.*?</article>", text, re.S)
                     .group(0)) if "<article>" in text else ""
        if any(re.search(r"\b" + re.escape(n) + r"\b", body, re.I)
               for n in needles):
            h1 = plain(re.search(r"<h1>(.*?)</h1>", text, re.S).group(1))
            hits.append((os.path.basename(p), h1))
        if len(hits) >= 3:
            break
    items = ['<li><a href="../posts/%s">%s</a></li>' % (f, esc(t))
             for f, t in hits]
    items.append('<li><strong>Listen:</strong> Melody reads the '
                 'weekday briefing on the <a href="../shows/">show '
                 'page</a>.</li>')
    sec = LESSON_TOPIC_SECTION.get(les.get("topic") or "")
    if sec:
        items.append('<li><strong>Parent topic:</strong> '
                     '<a href="../sections/%s.html">%s</a></li>'
                     % (sec, SECTION_NAMES[sec]))
    terms = les.get("terms") or []
    if terms:
        items.append('<li><strong>Related terms:</strong> ' +
                     " &middot; ".join(
                         '<a href="%s">%s</a>'
                         % (("../glossary/#term-" + slugify(t["term"]))
                            if "term-" + slugify(t["term"])
                            in glossary_anchors()
                            else "../glossary/", esc(t["term"]))
                         for t in terms[:4]) + "</li>")
    block = (
        "        <!-- seo-where-news -->\n"
        '        <div class="source-card">\n'
        '          <div class="sc-label">Where this appears in the '
        'news</div>\n          <ul>\n            ' +
        "\n            ".join(items) +
        "\n          </ul>\n        </div>\n"
        "        <!-- /seo-where-news -->\n")
    h = strip_old(open(path, encoding="utf-8").read())
    # insert before Keep-learning related block if present, else article end
    m = re.search(r'[ ]*<!-- related-lessons -->', h)
    if m:
        h = h[:m.start()] + block + h[m.start():]
    else:
        h = h.replace("      </article>", block + "      </article>", 1)
    open(path, "w", encoding="utf-8").write(h)
    return "lesson %s: %d briefing hits %s" % (
        slug, len(hits), [f for f, _ in hits])


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ("post", "lesson"):
        print(__doc__, file=sys.stderr)
        return 2
    fn = post_mode if sys.argv[1] == "post" else lesson_mode
    print(fn(sys.argv[2]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
