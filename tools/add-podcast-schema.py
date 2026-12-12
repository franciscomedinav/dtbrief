#!/usr/bin/env python3
"""Insert/refresh PodcastEpisode JSON-LD on briefing posts.

Approved by Pepe Dec 12, 2026 (SEO leftovers, point 8). Applies to
posts/ only (daily briefings + the Saturday weekly recap, which is
also a numbered episode). Lessons and Editor's Takes are not podcast
episodes and are skipped.

Usage:
  python3 tools/add-podcast-schema.py posts/<page>.html [more pages...]
  python3 tools/add-podcast-schema.py --all   # backfill every post

Idempotent: the block lives between HTML comment markers
(<!-- podcast-schema --> ... <!-- /podcast-schema -->); re-running
refreshes it in place, never duplicates it.

Field sources (never guessed):
  name          existing NewsArticle headline, else the page <h1>,
                else <title> minus the site suffix
  episodeNumber "Listen to Episode N" player title, else the
                "led/is Episode N" episode note, else "Ep. N";
                omitted entirely when the page states no number
  datePublished YYYY-MM-DD filename prefix, else the
                article:published_time meta, else the article schema
  url           the page canonical
  associatedMedia  AudioObject for the episode MP3 the page itself
                references (../audio/<slug>.mp3); omitted when the
                page references no MP3 (e.g. the Dec 12, 2026 recap)
  partOfSeries  PodcastSeries "Daily Tech Briefing"
"""
import glob
import html as html_mod
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOCK_RE = re.compile(r"[ ]*<!-- podcast-schema -->.*?<!-- /podcast-schema -->\n?", re.S)


def clean_text(raw):
    text = re.sub(r"<[^>]+>", " ", raw)
    text = html_mod.unescape(text).replace("\xa0", " ")
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s+([.,;:!?])", r"\1", text)
    return text


def article_headline(h):
    """Headline from the existing article JSON-LD (markers stripped first
    so a refresh never reads its own block back)."""
    body = BLOCK_RE.sub("", h)
    for m in re.finditer(
            r'<script type="application/ld\+json">\s*(.*?)\s*</script>',
            body, re.S):
        try:
            data = json.loads(m.group(1))
        except ValueError:
            continue
        if isinstance(data, dict) and data.get("headline"):
            return data["headline"].strip(), data.get("datePublished")
    return None, None


def episode_number(h):
    # The Spotify player title is the most reliable statement on the
    # page (Nov 30 / Dec 1, 2026 posts carry a stale "led Episode 46"
    # note while their players correctly say 48 / 49).
    m = re.search(r'title="Listen to Episode (\d+)', h)
    if m:
        return int(m.group(1))
    m = re.search(r"(?:led|is) <strong>Episode (\d+)</strong>", h)
    if m:
        return int(m.group(1))
    m = re.search(r"\bEp\.\s*(\d+)\b", h)
    if m:
        return int(m.group(1))
    return None


def page_date(path, h, schema_date):
    m = re.match(r"(\d{4}-\d{2}-\d{2})-", os.path.basename(path))
    if m:
        return m.group(1)
    m = re.search(r'<meta property="article:published_time" '
                  r'content="(\d{4}-\d{2}-\d{2})', h)
    if m:
        return m.group(1)
    return schema_date


def canonical_url(path, h):
    m = re.search(r'<link rel="canonical" href="([^"]+)"', h)
    if m:
        return m.group(1)
    return "https://dtbrief.com/posts/" + os.path.basename(path)


def episode_mp3(h):
    m = re.search(r'(?:src|href)="((?:https?://[^"]+|(?:\.\./|/)?audio/[^"]+)\.mp3)"', h)
    if not m:
        return None
    url = m.group(1)
    if url.startswith("../"):
        url = "https://dtbrief.com/" + url[3:]
    elif url.startswith("/"):
        url = "https://dtbrief.com" + url
    return url


def build_schema(path, h):
    headline, schema_date = article_headline(h)
    if not headline:
        m = re.search(r"<h1[^>]*>(.*?)</h1>", h, re.S | re.I)
        headline = clean_text(m.group(1)) if m else None
    if not headline:
        m = re.search(r"<title>(.*?)</title>", h, re.S | re.I)
        headline = clean_text(m.group(1)) if m else os.path.basename(path)
        headline = re.sub(r"\s*[—-]\s*Daily Tech Briefing$", "", headline)
    schema = {"@context": "https://schema.org",
              "@type": "PodcastEpisode",
              "name": headline}
    number = episode_number(h)
    if number is not None:
        schema["episodeNumber"] = number
    date = page_date(path, h, schema_date)
    if date:
        schema["datePublished"] = date
    schema["url"] = canonical_url(path, h)
    mp3 = episode_mp3(h)
    if mp3:
        schema["associatedMedia"] = {
            "@type": "AudioObject",
            "contentUrl": mp3,
            "encodingFormat": "audio/mpeg"}
    schema["partOfSeries"] = {"@type": "PodcastSeries",
                              "name": "Daily Tech Briefing",
                              "url": "https://dtbrief.com/"}
    return schema


def block_html(schema):
    return ("    <!-- podcast-schema -->\n"
            '    <script type="application/ld+json">\n    '
            + json.dumps(schema, ensure_ascii=False,
                         separators=(",", ":"))
            + "\n    </script>\n"
            "    <!-- /podcast-schema -->\n")


def process(path):
    """Add/refresh the block on one page. Returns a status string."""
    if os.path.basename(os.path.dirname(os.path.abspath(path))) != "posts":
        return "skipped (not a briefing post): %s" % path
    with open(path, encoding="utf-8") as f:
        h = f.read()
    block = block_html(build_schema(path, h))
    if BLOCK_RE.search(h):
        new = BLOCK_RE.sub(lambda m: block, h, count=1)
        action = "refreshed"
    else:
        assert "</head>" in h, "no </head> in %s" % path
        new = h.replace("</head>", block + "  </head>", 1)
        action = "added"
    if new != h:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)
    else:
        action = "unchanged"
    return "%s: %s" % (action, os.path.relpath(path, ROOT))


def main(argv):
    if argv == ["--all"]:
        paths = sorted(glob.glob(os.path.join(ROOT, "posts", "*.html")))
    elif argv:
        paths = argv
    else:
        print("usage: add-podcast-schema.py <page.html> [...] | --all",
              file=sys.stderr)
        return 2
    for path in paths:
        print(process(path))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
