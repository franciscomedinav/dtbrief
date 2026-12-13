#!/usr/bin/env python3
"""Build Spanish lesson pages (es/aprende/), the Spanish lessons index,
and the Saturday Spanish recap (es/posts/) — Spanish pilot approved by
Pepe Dec 12, 2026 ("Let's do 2 and 3": Spanish lessons archive +
Saturday Spanish recap).

Usage:
  python3 tools/build-lesson-es.py --all     # every tools/lessons-es/*.json
                                             # + index + recap if present
  python3 tools/build-lesson-es.py tools/lessons-es/<slug>.json

Spanish lesson content lives in tools/lessons-es/<slug>.json (same
schema as tools/lessons/). The page shell is the corresponding English
lesson page (learn/<slug>.html) so design/nav/footer match exactly;
relative links are deepened one level (../ -> ../../) and the article
body is rendered in Spanish. English pages get reciprocal hreflang
tags inserted by --all (idempotent).

Weekly recipe: tools/spanish-pilot-recipe.md
"""
import glob
import html as html_mod
import json
import os
import re
import sys
from urllib.parse import quote

BASE = os.path.expanduser("~/workspace/dtbrief-blog")
ES_LESSONS_DIR = os.path.join(BASE, "tools", "lessons-es")
ES_APRENDE = os.path.join(BASE, "es", "aprende")
ES_POSTS = os.path.join(BASE, "es", "posts")
SITE = "https://dtbrief.com"

AUTHOR = {"@type": "Person", "name": "Francisco Medina",
          "jobTitle": "Editor, Daily Tech Briefing",
          "url": "https://dtbrief.com/newsroom/"}
PUBLISHER = {"@type": "Organization", "name": "Daily Tech Briefing",
             "url": "https://dtbrief.com/"}
GENERIC_OG = "https://dtbrief.com/assets/og-card-1200x630.png"
BEEHIIV = "/subscribe/"
LINKEDIN = "https://www.linkedin.com/in/francisco-medina-42778320"

TOPIC_ES = {
    "Agents": "Agentes",
    "AI Models": "Modelos de IA",
    "Building with AI": "Construir con IA",
    "Chips & Hardware": "Chips y hardware",
    "Robotics & New Interfaces": "Robótica y nuevas interfaces",
    "Cloud & Infrastructure": "Nube e infraestructura",
    "Security & Quantum": "Seguridad y cuántica",
    "AI for Science": "IA para la ciencia",
    "More lessons": "Más lecciones",
}
TOPIC_ORDER = ["Agents", "AI Models", "Building with AI",
               "Chips & Hardware", "Robotics & New Interfaces",
               "Cloud & Infrastructure", "Security & Quantum",
               "AI for Science"]


def sub_once(html, pattern, repl, name):
    new, n = re.subn(pattern, repl, html, count=1, flags=re.S)
    assert n == 1, "anchor not found exactly once: %s" % name
    return new


def deepen(html):
    """es/aprende/ and es/posts/ sit one level deeper than learn//posts/."""
    html = html.replace('href="../', 'href="../../')
    html = html.replace('src="../', 'src="../../')
    html = html.replace('var PREFIX = "../";', 'var PREFIX = "../../";')
    return html


def hreflang_block(en_url, es_url):
    return ('    <!-- hreflang -->\n'
            '    <link rel="alternate" hreflang="en" href="%s" />\n'
            '    <link rel="alternate" hreflang="es" href="%s" />\n'
            '    <link rel="alternate" hreflang="x-default" href="%s" />\n'
            '    <!-- /hreflang -->' % (en_url, es_url, en_url))


def set_hreflang(html, en_url, es_url):
    block = hreflang_block(en_url, es_url)
    if "<!-- hreflang -->" in html:
        return re.sub(r"[ ]*<!-- hreflang -->.*?<!-- /hreflang -->",
                      lambda _: block, html, count=1, flags=re.S)
    return sub_once(html, r'([ ]*<link rel="canonical" href="[^"]*" />)',
                    r"\1\n" + block.replace("\\", "\\\\"), "hreflang insert")


def set_meta(html, pattern, repl, name):
    return sub_once(html, pattern, lambda _: repl, name)


def figure_html(fig, lazy=False):
    lazy_attr = ' loading="lazy"' if lazy else ""
    src = fig["src"]
    if src.startswith("assets/"):
        src = "../../learn/" + src
    return ('        <figure class="figure">\n'
            '          <img src="%s" alt="%s" width="2048" height="1152"%s />\n'
            '          <figcaption>%s</figcaption>\n'
            '        </figure>' % (src, fig["alt"], lazy_attr, fig["caption"]))


def render_section(sec):
    out = ['        <section aria-labelledby="s%d">' % sec["num"],
           '          <h2 id="s%d"><span class="num">%d</span> %s</h2>'
           % (sec["num"], sec["num"], sec["title"])]
    paras = sec.get("paras", [])
    loop_after = sec.get("loop_after", 0)
    figure_after = sec.get("figure_after", 0)
    for i, p in enumerate(paras):
        out.append("          " + p)
        if i == loop_after and sec.get("loop"):
            steps = sec["loop"]["steps"]
            out.append('          <div class="loop-grid" role="img" '
                       'aria-label="El ciclo del agente: ' +
                       ", ".join(s["t"].lower() for s in steps) +
                       ', y repetir">')
            for j, s in enumerate(steps, 1):
                out.append('            <div class="loop-step"><span '
                           'class="loop-num">%d</span><strong>%s</strong>'
                           '<span>%s</span></div>' % (j, s["t"], s["d"]))
            out.append('          </div>')
        if i == figure_after and sec.get("figure"):
            out.append(figure_html(sec["figure"], lazy=True))
    if sec.get("vs"):
        out.append('          <div class="vs-grid">')
        for card in sec["vs"]:
            cls = "vs-card agent" if card.get("agent") else "vs-card"
            out.append('            <div class="%s"><strong>%s</strong>'
                       '<span>%s</span></div>' % (cls, card["label"],
                                                   card["text"]))
        out.append('          </div>')
    if sec.get("pull"):
        out.append('          <div class="pull">%s</div>' % sec["pull"])
    out.append('        </section>')
    return "\n".join(out)


def render_terms(terms):
    out = ['        <section aria-labelledby="terms">',
           '          <h2 id="terms">Términos clave</h2>',
           '          <ul class="watch">']
    for t in terms:
        out.append('            <li>\n'
                   '              <span class="w-label">%s</span>\n'
                   '              <span>%s</span>\n'
                   '            </li>' % (t["term"], t["def"]))
    out += ['          </ul>', '        </section>']
    return "\n".join(out)


def byline_html(lesson):
    mins = re.search(r"\d+", lesson["read_time"]).group(0)
    return ('<!-- byline -->\n'
            '        <div class="author-byline">\n'
            '          <img class="author-tile" src="/assets/francisco-medina.jpg"'
            ' alt="Francisco Medina" width="44" height="44" />\n'
            '          <div class="author-byline-text">\n'
            '            <div class="author-byline-name">Por '
            '<a href="/newsroom/">Francisco Medina</a></div>\n'
            '            <div class="author-byline-meta">Editor, Daily Tech '
            'Briefing &middot; <span>%s</span> &middot; '
            '<span>%s min de lectura</span></div>\n'
            '          </div>\n'
            '        </div>\n'
            '        <!-- /byline -->' % (lesson["date_long"], mins))


def author_box_html():
    return ('<!-- author-box -->\n'
            '        <div class="author-box">\n'
            '          <img class="author-tile" src="/assets/francisco-medina.jpg"'
            ' alt="Francisco Medina" width="64" height="64" />\n'
            '          <div class="author-box-text">\n'
            '            <div class="author-box-eyebrow">Sobre el autor</div>\n'
            '            <div class="author-box-name">Francisco Medina</div>\n'
            '            <p class="author-box-bio">Editor del Daily Tech '
            'Briefing. Construyo esta publicación con IA cada mañana y pongo '
            'mi nombre en cada historia: señal, no ruido, en lenguaje '
            'claro.</p>\n'
            '            <div class="author-box-links">'
            '<a href="/newsroom/">Más de Francisco</a>'
            '<span class="sep"> &middot; </span>'
            '<a href="%s" target="_blank" rel="noopener">LinkedIn</a>'
            '<span class="sep"> &middot; </span>'
            '<a href="%s" target="_blank" rel="noopener">Recibe el correo '
            'diario</a></div>\n'
            '          </div>\n'
            '        </div>\n'
            '        <!-- /author-box -->' % (LINKEDIN, BEEHIIV))


def newsletter_block():
    return ('<div class="newsletter-band nl-band">'
            '<div class="nl-h">El Daily Tech Briefing, en tu correo antes '
            'de las 7 AM</div>'
            '<p class="nl-p">De lunes a viernes: las 8&ndash;10 historias '
            'de tecnología que importan, explicadas en lenguaje claro en '
            'unos 4 minutos. El sábado: la semana en resumen. Gratis, sin '
            'spam, cancela cuando quieras.</p>'
            '<form class="nl-form" data-nl-form><input type="email" name="email" required placeholder="tu@ejemplo.com" aria-label="Correo electrónico"><button type="submit" class="nl-btn">Suscríbete</button><p class="nl-msg" role="status" aria-live="polite"></p></form>'
            '<div class="nl-more"><a href="/subscribe/">Mira lo que '
            'recibes &rarr;</a></div>'
            '</div>')


def share_row(url, title, label):
    u = quote(url, safe="")
    t = quote(title, safe="")
    pill = ("display:inline-block;background:#0A0F1E;color:#F4F6F8;"
            "border-radius:999px;padding:8px 16px;font-family:'IBM Plex Mono',"
            "monospace;font-size:13px;font-weight:600;text-decoration:none;")
    return (
        '        <div class="share-row" style="margin:28px 0 8px;'
        'padding-top:18px;border-top:1px solid #D8DEE7;">\n'
        '          <span style="font-family:\'IBM Plex Mono\',monospace;'
        'font-size:12px;letter-spacing:.12em;text-transform:uppercase;'
        'color:#5A6478;">%s</span>\n'
        '          <div style="margin-top:10px;display:flex;flex-wrap:wrap;'
        'gap:8px;">\n'
        '            <a href="https://twitter.com/intent/tweet?url=%s&text=%s" '
        'target="_blank" rel="noopener" style="%s">Publicar en X</a>\n'
        '            <a href="https://wa.me/?text=%s%%20%s" target="_blank" '
        'rel="noopener" style="%s">WhatsApp</a>\n'
        '            <a href="https://www.facebook.com/sharer/sharer.php?u=%s" '
        'target="_blank" rel="noopener" style="%s">Facebook</a>\n'
        '            <a href="#" onclick="navigator.clipboard.writeText'
        '(\'%s\');this.textContent=\'Enlace copiado\';return false;" '
        'style="%s">Copiar enlace</a>\n'
        '          </div>\n'
        '        </div>'
        % (label, u, t, pill, t, u, pill, u, pill, url, pill))


def load_es_lessons():
    lessons = []
    for path in sorted(glob.glob(os.path.join(ES_LESSONS_DIR, "*.json"))):
        if "recap" in os.path.basename(path):
            continue
        lessons.append(json.load(open(path, encoding="utf-8")))
    lessons.sort(key=lambda e: e["date"], reverse=True)
    return lessons


def related_html(lesson, lessons):
    others = [e for e in lessons if e["slug"] != lesson["slug"]]
    same = [e for e in others if e.get("topic") == lesson.get("topic")]
    rest = [e for e in others if e.get("topic") != lesson.get("topic")]
    rel = (same + rest)[:3]
    items = "\n".join(
        '            <li><a href="%s.html"><strong>%s</strong></a>'
        '<span class="rel-date">%s</span></li>'
        % (e["slug"], e["title"], e["date_long"]) for e in rel)
    return ('<!-- related-lessons -->\n'
            '        <div class="related-lessons">\n'
            '          <div class="rel-eyebrow">Sigue aprendiendo</div>\n'
            '          <ul class="rel-list">\n'
            + items + "\n"
            '          </ul>\n'
            '          <div class="rel-all">'
            '<a href="index.html">Todas las lecciones &rarr;</a></div>\n'
            '        </div>\n'
            '        <!-- /related-lessons -->')


def lesson_body(lesson, lessons):
    parts = []
    if lesson.get("hero"):
        parts.append(figure_html(lesson["hero"]))
    parts.append('        <div class="keynums" role="group" '
                 'aria-label="Ideas clave">')
    for k in lesson["key_ideas"]:
        parts.append('          <div class="keynum">\n'
                     '            <div class="fig">%s</div>\n'
                     '            <div class="lbl">%s</div>\n'
                     '          </div>' % (k["fig"], k["lbl"]))
    parts.append('        </div>')
    parts.append("")
    for sec in lesson["sections"]:
        parts.append(render_section(sec))
        parts.append("")
    if lesson.get("terms"):
        parts.append(render_terms(lesson["terms"]))
        parts.append("")
    b = lesson["briefing"]
    burl = b["url"]
    if burl.startswith("../"):
        burl = "../../" + burl[3:]
    parts.append('        <div class="source-card">\n'
                 '          <div class="sc-label">Del briefing de hoy</div>\n'
                 '          <p>Esta lección viene del Daily Tech Briefing de '
                 'hoy (Episodio %d, %s): %s. Lee el briefing completo '
                 '(en inglés): <a href="%s">%s</a>.</p>\n'
                 '        </div>'
                 % (b["episode"], lesson["date_long"], b["summary"],
                    burl, b["label"]))
    parts.append("")
    parts.append('        <div class="source-card">\n'
                 '          <div class="sc-label">Fuentes</div>\n'
                 '          <p>%s</p>\n'
                 '        </div>' % lesson["sources"])
    parts.append("")
    parts.append('        ' + author_box_html())
    parts.append('        ' + related_html(lesson, lessons))
    return "\n".join(parts)


def breadcrumbs_html(trail):
    items = [{"@type": "ListItem", "position": i + 1, "name": n, "item": u}
             for i, (n, u) in enumerate(trail)]
    schema = {"@context": "https://schema.org", "@type": "BreadcrumbList",
              "itemListElement": items}
    return ('    <!-- breadcrumbs -->\n'
            '    <script type="application/ld+json">\n'
            + json.dumps(schema, ensure_ascii=False, separators=(",", ":"))
            + '\n    </script>\n'
            '    <!-- /breadcrumbs -->')


def set_breadcrumbs(html, trail):
    block = breadcrumbs_html(trail)
    if "<!-- breadcrumbs -->" in html:
        return re.sub(r"[ ]*<!-- breadcrumbs -->.*?<!-- /breadcrumbs -->",
                      lambda _: block, html, count=1, flags=re.S)
    return sub_once(html, r'([ ]*</head>)',
                    block.replace("\\", "\\\\") + r"\n\1", "breadcrumbs insert")


def article_schema(lesson, url, og_image):
    return {"@context": "https://schema.org", "@type": "Article",
            "headline": html_mod.unescape(lesson["title"]),
            "description": html_mod.unescape(lesson["meta_description"]),
            "datePublished": lesson["date"],
            "dateModified": lesson["date"],
            "inLanguage": "es",
            "author": AUTHOR, "publisher": PUBLISHER,
            "image": og_image, "mainEntityOfPage": url}


def build_es_lesson(lesson, lessons):
    slug = lesson["slug"]
    en_path = os.path.join(BASE, "learn", slug + ".html")
    h = open(en_path, encoding="utf-8").read()
    en_url = "%s/learn/%s.html" % (SITE, slug)
    es_url = "%s/es/aprende/%s.html" % (SITE, slug)
    og_image = "%s/assets/og/%s.jpg" % (SITE, slug)
    h = deepen(h)
    h = h.replace('<html lang="en"', '<html lang="es"', 1)
    h = set_meta(h, r'<meta name="description" content="[^"]*" />',
                 '<meta name="description" content="%s" />'
                 % lesson["meta_description"], "meta description")
    h = set_meta(h, r'<meta property="og:title" content="[^"]*" />',
                 '<meta property="og:title" content="%s" />'
                 % lesson["og_title"], "og title")
    h = set_meta(h, r'<meta property="og:description" content="[^"]*" />',
                 '<meta property="og:description" content="%s" />'
                 % lesson["og_description"], "og description")
    h = set_meta(h, r'<meta property="og:url" content="[^"]*" />',
                 '<meta property="og:url" content="%s" />' % es_url, "og url")
    h = set_meta(h, r'<link rel="canonical" href="[^"]*" />',
                 '<link rel="canonical" href="%s" />' % es_url, "canonical")
    h = set_meta(h, r'<meta property="og:image" content="[^"]*" />',
                 '<meta property="og:image" content="%s" />' % og_image,
                 "og image")
    h = set_meta(h, r'<meta name="twitter:image" content="[^"]*" />',
                 '<meta name="twitter:image" content="%s" />' % og_image,
                 "twitter image")
    if 'property="og:locale"' not in h:
        h = sub_once(h, r'(<meta property="og:url" content="[^"]*" />)',
                     r'\1\n    <meta property="og:locale" content="es_ES" />',
                     "og locale")
    schema = article_schema(lesson, es_url, og_image)
    h = sub_once(h, r'\{"@context":"https://schema\.org","@type":"Article".*?\}\n    </script>',
                 lambda _: json.dumps(schema, ensure_ascii=False,
                                      separators=(",", ":"))
                 + "\n    </script>", "json-ld")
    h = set_breadcrumbs(h, [("Inicio", SITE + "/"),
                            ("Aprende", SITE + "/es/aprende/"),
                            (html_mod.unescape(lesson["title"]), es_url)])
    h = set_hreflang(h, en_url, es_url)
    h = sub_once(h, r'<title>[^<]*</title>',
                 lambda _: '<title>%s &mdash; Aprende &mdash; Daily Tech '
                 'Briefing</title>' % lesson["title_short"], "title")
    h = sub_once(h, r'<div class="sr-mast-date">.*?</div>',
                 lambda _: '<div class="sr-mast-date">'
                 '<strong>Aprende</strong>'
                 '<span>Una tecnología, explicada en lenguaje claro</span>'
                 '</div>', "masthead meta")
    article = ['      <article>',
               '        <div class="dateline-row">',
               '          <span class="kicker">Aprende &middot; Lección %d</span>'
               % lesson["lesson_no"],
               '        </div>',
               '',
               '        <h1>%s</h1>' % lesson["title"],
               '',
               '        <p class="deck">%s</p>' % lesson["deck"],
               '',
               '        ' + byline_html(lesson),
               '',
               lesson_body(lesson, lessons),
               '',
               '        ' + newsletter_block(),
               share_row(es_url, html_mod.unescape(lesson["title"]),
                         "Comparte esta lección"),
               '      </article>']
    h = sub_once(h, r'      <article>.*?</article>',
                 lambda _: "\n".join(article), "article")
    return h


def build_es_index(lessons):
    h = open(os.path.join(BASE, "learn", "index.html"),
             encoding="utf-8").read()
    en_url = SITE + "/learn/"
    es_url = SITE + "/es/aprende/"
    h = deepen(h)
    h = h.replace('<html lang="en"', '<html lang="es"', 1)
    h = set_meta(h, r'<meta name="description" content="[^"]*" />',
                 '<meta name="description" content="Aprende — una '
                 'tecnología del Daily Tech Briefing, explicada en lenguaje '
                 'claro. Una lección nueva cada día laborable." />', "idx meta")
    h = set_meta(h, r'<meta property="og:title" content="[^"]*" />',
                 '<meta property="og:title" content="Aprende — Daily Tech '
                 'Briefing" />', "idx og title")
    h = set_meta(h, r'<meta property="og:description" content="[^"]*" />',
                 '<meta property="og:description" content="Una tecnología '
                 'del briefing diario, explicada en lenguaje claro. Una '
                 'lección nueva cada día laborable." />', "idx og desc")
    h = set_meta(h, r'<meta property="og:url" content="[^"]*" />',
                 '<meta property="og:url" content="%s" />' % es_url,
                 "idx og url")
    h = set_meta(h, r'<link rel="canonical" href="[^"]*" />',
                 '<link rel="canonical" href="%s" />' % es_url,
                 "idx canonical")
    h = set_meta(h, r'<meta property="og:image" content="[^"]*" />',
                 '<meta property="og:image" content="%s" />' % GENERIC_OG,
                 "idx og image")
    h = set_meta(h, r'<meta name="twitter:image" content="[^"]*" />',
                 '<meta name="twitter:image" content="%s" />' % GENERIC_OG,
                 "idx twitter image")
    if 'property="og:locale"' not in h:
        h = sub_once(h, r'(<meta property="og:url" content="[^"]*" />)',
                     r'\1\n    <meta property="og:locale" content="es_ES" />',
                     "idx og locale")
    h = sub_once(h, r'\{"@context":"https://schema\.org".*?\}\n    </script>',
                 lambda _: '{"@context":"https://schema.org","@type":"WebPage",'
                 '"name":"Aprende","inLanguage":"es",'
                 '"url":"https://dtbrief.com/es/aprende/"}\n    </script>',
                 "idx json-ld")
    h = set_breadcrumbs(h, [("Inicio", SITE + "/"),
                            ("Aprende", es_url)])
    h = set_hreflang(h, en_url, es_url)
    h = sub_once(h, r'<title>[^<]*</title>',
                 lambda _: '<title>Aprende &mdash; Daily Tech Briefing</title>',
                 "idx title")
    h = sub_once(h, r'<div class="sr-mast-date">.*?</div>',
                 lambda _: '<div class="sr-mast-date">'
                 '<strong>Aprende</strong>'
                 '<span>Una tecnología, explicada en lenguaje claro</span>'
                 '</div>', "idx masthead meta")

    def watch_item(e):
        return ('            <li>\n'
                '              <span class="w-label">%s &middot; %s</span>\n'
                '              <span><a href="%s.html"><strong>%s</strong></a>'
                ' &mdash; %s</span>\n'
                '            </li>' % (e["date_long"], e["read_time"],
                                       e["slug"], e["title"],
                                       e["deck_short"]))

    article = ['      <article>',
               '        <div class="dateline-row">',
               '          <span class="kicker">Aprende</span>',
               '        </div>',
               '',
               '        <h1>Aprende</h1>',
               '',
               '        <p class="deck">Una tecnología del Daily Tech '
               'Briefing, explicada en lenguaje claro. Una lección nueva '
               'cada día laborable &mdash; sin jerga, sin humo: qué es, '
               'cómo funciona y por qué importa. Explora por tema.</p>',
               '']
    latest = lessons[0]
    if latest.get("hero"):
        hero = dict(latest["hero"])
        hero["alt"] = hero.get("index_alt", hero["alt"])
        hero["caption"] = hero.get("index_caption", hero["caption"])
        article.append(figure_html(hero))
        article.append('')
    article += ['        <div class="byline">',
                '          <span class="who">Daily Tech Briefing</span>',
                '          <span class="dot" aria-hidden="true"></span>',
                '          <span>Actualizado cada día laborable</span>',
                '        </div>',
                '']
    groups = {}
    for e in lessons:
        groups.setdefault(e.get("topic") or "More lessons", []).append(e)
    ordered = [t for t in TOPIC_ORDER if t in groups]
    ordered += sorted(t for t in groups
                      if t not in TOPIC_ORDER and t != "More lessons")
    if "More lessons" in groups:
        ordered.append("More lessons")
    for num, topic in enumerate(ordered, 1):
        label = TOPIC_ES.get(topic, topic)
        tid = re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")
        article += ['        <section aria-labelledby="topic-%s">' % tid,
                    '          <h2 id="topic-%s"><span class="num">%d</span> %s</h2>'
                    % (tid, num, label),
                    '          <ul class="watch">']
        for e in groups[topic]:
            article.append(watch_item(e))
        article += ['          </ul>', '        </section>', '']
    how_num = len(ordered) + 1
    article += ['        <section aria-labelledby="how">',
                '          <h2 id="how"><span class="num">%d</span> Cómo funciona</h2>'
                % how_num,
                '          <p>Cada día laborable, el briefing elige una '
                'tecnología de las noticias del día &mdash; un modelo, un '
                'chip, un protocolo, un producto &mdash; y la explica desde '
                'cero: qué es, cómo funciona y por qué importa. Las '
                'lecciones se apoyan unas en otras, y cada una enlaza al '
                'briefing del que salió.</p>',
                '          <p>Una lección nueva llega aquí cada día '
                'laborable. Empieza con la más reciente o vuelve mañana por '
                'la siguiente.</p>',
                '        </section>',
                '',
                '        <div class="source-card">',
                '          <div class="sc-label">¿Nuevo por aquí?</div>',
                '          <p>Aprende es el aula junto a la redacción. El '
                '<a href="../../index.html">Daily Tech Briefing</a> te cuenta '
                'qué pasó hoy; aquí aprendes la tecnología detrás de la '
                'noticia.</p>',
                '        </div>',
                '',
                '        ' + newsletter_block(),
                '      </article>']
    h = sub_once(h, r'      <article>.*?</article>',
                 lambda _: "\n".join(article), "idx article")
    return h


def build_es_recap(date="2026-12-12"):
    body_path = os.path.join(ES_LESSONS_DIR,
                             "recap-%s-body-es.html" % date)
    meta_path = os.path.join(ES_LESSONS_DIR,
                             "recap-%s-meta-es.json" % date)
    if not (os.path.exists(body_path) and os.path.exists(meta_path)):
        return None
    meta = json.load(open(meta_path, encoding="utf-8"))
    body = open(body_path, encoding="utf-8").read().strip()
    en_slug = "%s-weekly-recap" % date
    es_slug = "%s-resumen-semanal" % date
    h = open(os.path.join(BASE, "posts", en_slug + ".html"),
             encoding="utf-8").read()
    en_url = "%s/posts/%s.html" % (SITE, en_slug)
    es_url = "%s/es/posts/%s.html" % (SITE, es_slug)
    og_image = "%s/assets/og/%s.jpg" % (SITE, en_slug)
    h = deepen(h)
    h = h.replace('<html lang="en"', '<html lang="es"', 1)
    h = set_meta(h, r'<meta name="description" content="[^"]*" />',
                 '<meta name="description" content="%s" />'
                 % meta["meta_description"], "recap meta")
    h = set_meta(h, r'<meta property="og:title" content="[^"]*" />',
                 '<meta property="og:title" content="%s" />'
                 % meta["og_title"], "recap og title")
    h = set_meta(h, r'<meta property="og:description" content="[^"]*" />',
                 '<meta property="og:description" content="%s" />'
                 % meta["og_description"], "recap og desc")
    h = set_meta(h, r'<meta property="og:url" content="[^"]*" />',
                 '<meta property="og:url" content="%s" />' % es_url,
                 "recap og url")
    h = set_meta(h, r'<link rel="canonical" href="[^"]*" />',
                 '<link rel="canonical" href="%s" />' % es_url,
                 "recap canonical")
    h = set_meta(h, r'<meta property="og:image" content="[^"]*" />',
                 '<meta property="og:image" content="%s" />' % og_image,
                 "recap og image")
    h = set_meta(h, r'<meta name="twitter:image" content="[^"]*" />',
                 '<meta name="twitter:image" content="%s" />' % og_image,
                 "recap twitter image")
    if 'property="og:locale"' not in h:
        h = sub_once(h, r'(<meta property="og:url" content="[^"]*" />)',
                     r'\1\n    <meta property="og:locale" content="es_ES" />',
                     "recap og locale")
    # Article schema: swap headline/description/language/URLs in place.
    def fix_article(m):
        schema = json.loads(m.group(0).rsplit("\n", 2)[0])
        schema["headline"] = html_mod.unescape(meta["title"])
        schema["description"] = html_mod.unescape(meta["meta_description"])
        schema["inLanguage"] = "es"
        schema["mainEntityOfPage"] = es_url
        return (json.dumps(schema, ensure_ascii=False,
                           separators=(",", ":")) + "\n    </script>")
    h = sub_once(h, r'\{"@context":"https://schema\.org","@type":"NewsArticle".*?\}\n    </script>',
                 fix_article, "recap json-ld")
    # PodcastEpisode schema: keep episode/audio, point url at Spanish page.
    def fix_podcast(m):
        block = m.group(0)
        block = block.replace(en_url, es_url)
        return block
    if "<!-- podcast-schema -->" in h:
        h = re.sub(r"<!-- podcast-schema -->.*?<!-- /podcast-schema -->",
                   fix_podcast, h, count=1, flags=re.S)
    h = set_breadcrumbs(h, [("Inicio", SITE + "/"),
                            ("Resumen semanal", SITE + "/"),
                            (html_mod.unescape(meta["title"]), es_url)])
    h = set_hreflang(h, en_url, es_url)
    h = sub_once(h, r'<title>[^<]*</title>',
                 lambda _: "<title>%s</title>" % meta["title_tag"],
                 "recap title")
    h = sub_once(h, r'      <article>.*?</article>',
                 lambda _: "      <article>\n" + body + "\n      </article>",
                 "recap article")
    os.makedirs(ES_POSTS, exist_ok=True)
    out = os.path.join(ES_POSTS, es_slug + ".html")
    open(out, "w", encoding="utf-8").write(h)
    return out


def add_hreflang_to_english(lessons):
    """Reciprocal hreflang on English lesson pages, /learn/, recap."""
    changed = []
    pairs = [("learn/%s.html" % e["slug"],
              "%s/learn/%s.html" % (SITE, e["slug"]),
              "%s/es/aprende/%s.html" % (SITE, e["slug"]))
             for e in lessons]
    pairs.append(("learn/index.html", SITE + "/learn/",
                  SITE + "/es/aprende/"))
    pairs.append(("posts/2026-12-12-weekly-recap.html",
                  SITE + "/posts/2026-12-12-weekly-recap.html",
                  SITE + "/es/posts/2026-12-12-resumen-semanal.html"))
    for rel, en_url, es_url in pairs:
        path = os.path.join(BASE, rel)
        h = open(path, encoding="utf-8").read()
        new = set_hreflang(h, en_url, es_url)
        if new != h:
            open(path, "w", encoding="utf-8").write(new)
            changed.append(rel)
    return changed


def main():
    lessons = load_es_lessons()
    assert lessons, "no Spanish lesson JSONs in tools/lessons-es/"
    os.makedirs(ES_APRENDE, exist_ok=True)
    if len(sys.argv) == 2 and sys.argv[1] != "--all":
        one = json.load(open(sys.argv[1], encoding="utf-8"))
        targets = [one]
    else:
        targets = lessons
    for lesson in targets:
        html = build_es_lesson(lesson, lessons)
        out = os.path.join(ES_APRENDE, lesson["slug"] + ".html")
        open(out, "w", encoding="utf-8").write(html)
        print("built es/aprende/%s.html (%d chars)"
              % (lesson["slug"], len(html)))
    idx = build_es_index(lessons)
    open(os.path.join(ES_APRENDE, "index.html"), "w",
         encoding="utf-8").write(idx)
    print("built es/aprende/index.html from %d lessons" % len(lessons))
    recap = build_es_recap()
    print("recap: %s" % (recap or "skipped (no translated body yet)"))
    changed = add_hreflang_to_english(lessons)
    print("hreflang added/refreshed on %d English pages" % len(changed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
