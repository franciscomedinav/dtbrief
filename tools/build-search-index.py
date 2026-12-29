#!/usr/bin/env python3
"""Regenerate search-index.json for full-site search.

Indexes briefing posts, Learning Center lessons, Editor's Takes, glossary
terms, Leaders' Desk entries, From the Source entries, Learning Path pages,
section pages, and the Shows / Events / CES 2027 landing pages.
Each entry: title, excerpt, date, date_iso, episode, spotify, url, type.
Backward compatible: briefing entries keep their original fields.
Run after adding a post or lesson (the techbriefing-daily cron does this
every run). Consumers that only want posts must filter type == "Briefing"
(build-feed.py does).
"""
import glob
import html
import json
import os
import re
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def clean(text):
    text = re.sub(r"<[^>]+>", "", text or "")
    text = html.unescape(text)
    text = text.replace("\u00a0", " ")
    return re.sub(r"\s+", " ", text).strip()


def fmt_date(iso):
    try:
        y, m, d = (int(x) for x in iso.split("-"))
        return date(y, m, d).strftime("%B %-d, %Y")
    except Exception:
        return ""


def entry(title, excerpt, date_iso, url, type_, episode=None, spotify=None, date_str=None):
    return {
        "title": clean(title),
        "excerpt": clean(excerpt)[:400],
        "date": date_str if date_str is not None else fmt_date(date_iso),
        "date_iso": date_iso or "",
        "episode": episode,
        "spotify": spotify,
        "url": url,
        "type": type_,
    }


def page_title_excerpt(path):
    s = open(path, encoding="utf-8").read()
    m = re.search(r"<h1[^>]*>(.*?)</h1>", s, re.S)
    title = clean(m.group(1)) if m else ""
    m = re.search(r'<p class="deck">(.*?)</p>', s, re.S)
    excerpt = clean(m.group(1)) if m else ""
    if not excerpt:
        m = re.search(r'<meta name="description" content="([^"]*)"', s)
        excerpt = clean(m.group(1)) if m else ""
    return title, excerpt, s


def main():
    entries = []

    # Briefing posts (original behavior + type)
    for path in sorted(glob.glob(os.path.join(ROOT, "posts", "*.html"))):
        name = os.path.basename(path)
        date_iso = name[:10]
        title, excerpt, s = page_title_excerpt(path)
        if not title:
            print(f"SKIP {name}: no h1", file=sys.stderr)
            continue
        m = re.search(r'<div class="byline">(.*?)</div>', s, re.S)
        date_str = ""
        if m:
            spans = re.findall(r"<span>([^<]+)</span>", m.group(1))
            date_str = spans[0] if spans else ""
        ep = spotify = None
        m = re.search(r'<div class="episode-note">(.*?)</div>\s*</div>', s, re.S)
        if m:
            em = re.search(r"Episode\s+(\d+)", m.group(1))
            ep = int(em.group(1)) if em else None
            sm = re.search(r"open\.spotify\.com/episode/([A-Za-z0-9]+)", m.group(1))
            spotify = sm.group(1) if sm else None
        entries.append(entry(title, excerpt, date_iso, f"posts/{name}",
                             "Briefing", ep, spotify, date_str or fmt_date(date_iso)))

    # Lessons + Takes (dated files, skip index)
    for folder, type_ in (("learn", "Lesson"), ("takes", "Editor's Take")):
        for path in sorted(glob.glob(os.path.join(ROOT, folder, "*.html"))):
            name = os.path.basename(path)
            if name == "index.html":
                continue
            title, excerpt, _ = page_title_excerpt(path)
            if not title:
                continue
            entries.append(entry(title, excerpt, name[:10],
                                 f"{folder}/{name}", type_))

    # Glossary terms (JSON-LD DefinedTermSet; terms have no page anchors,
    # so results land on the glossary page itself)
    gloss = os.path.join(ROOT, "glossary", "index.html")
    if os.path.exists(gloss):
        s = open(gloss, encoding="utf-8").read()
        for m in re.finditer(
                r'"@type":\s*"DefinedTerm",\s*"name":\s*"([^"]+)",\s*'
                r'"description":\s*"([^"]*)"', s):
            entries.append(entry(m.group(1), m.group(2), "",
                                 "glossary/", "Glossary", date_str=""))

    # Leaders' Desk entries
    leaders_path = os.path.join(HERE, "leaders.json")
    if os.path.exists(leaders_path):
        data = json.load(open(leaders_path, encoding="utf-8"))
        for e in data.get("entries", []):
            title = f"{e.get('name','')} — {e.get('role','')}".strip(" —")
            excerpt = e.get("why") or e.get("quote") or ""
            entries.append(entry(title, excerpt, e.get("date", ""),
                                 "leaders/", "Leaders' Desk"))

    # From the Source entries
    fts_path = os.path.join(HERE, "from-the-source.json")
    if os.path.exists(fts_path):
        data = json.load(open(fts_path, encoding="utf-8"))
        for e in data.get("entries", []):
            title = e.get("headline", "")
            if e.get("company"):
                title = f"{e['company']}: {title}"
            entries.append(entry(title, e.get("summary", ""),
                                 e.get("date", ""), "from-the-source/",
                                 "From the Source"))

    # Learning Paths: index + week pages
    for rel in ["paths/index.html", "paths/agentic-ai/index.html",
                "learn/python-ai/index.html"] + sorted(
            glob.glob(os.path.join(ROOT, "paths", "week-*", "index.html"))):
        path = rel if os.path.isabs(rel) else os.path.join(ROOT, rel)
        if not os.path.exists(path):
            continue
        title, excerpt, _ = page_title_excerpt(path)
        if not title:
            continue
        url = os.path.relpath(os.path.dirname(path), ROOT).replace(os.sep, "/") + "/"
        entries.append(entry(title, excerpt, "", url, "Learning Path",
                             date_str=""))

    # Sections + landing pages
    landing = [("sections", "*.html", "Section"),
               ("shows", "index.html", "Shows"),
               ("events", "index.html", "Events"),
               ("ces-2027", "index.html", "CES 2027")]
    for folder, pattern, type_ in landing:
        for path in sorted(glob.glob(os.path.join(ROOT, folder, pattern))):
            name = os.path.basename(path)
            if folder == "sections" and name == "index.html":
                continue
            title, excerpt, _ = page_title_excerpt(path)
            if not title:
                continue
            url = f"{folder}/" if name == "index.html" else f"{folder}/{name}"
            entries.append(entry(title, excerpt, "", url, type_, date_str=""))

    # Breaking News posts (Pepe Dec 20, 2026: strip links to a post)
    bn_path = os.path.join(HERE, "breaking-news.json")
    if os.path.exists(bn_path):
        data = json.load(open(bn_path, encoding="utf-8"))
        for it in data.get("items", []):
            if it.get("post"):
                entries.append(entry(it["headline"], it.get("summary", ""),
                                     it.get("date", ""), it["post"],
                                     "Breaking"))

    entries.sort(key=lambda e: e["date_iso"], reverse=True)
    out = os.path.join(ROOT, "search-index.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)
        f.write("\n")
    from collections import Counter
    print(f"Wrote {out}: {len(entries)} entries {dict(Counter(e['type'] for e in entries))}")


if __name__ == "__main__":
    main()
