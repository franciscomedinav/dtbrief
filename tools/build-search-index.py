#!/usr/bin/env python3
"""Regenerate search-index.json for full-site search.

Indexes briefing posts, Learning Center lessons, Editor's Takes, glossary
terms (anchored to the term row), Leaders' Desk entries, From the Source
entries, Learning Path pages, section pages, Shows / Events / CES 2027
landings, every event page, and the utility pages (Press, Advertise,
Standards, Ethics, Contact, Atlas, Subscribe, Privacy, Terms, Newsroom,
Kit, System, Learning Center, Archive, Leaders / Takes / Breaking
landings) with keywords + a ranking boost (Dec 31, 2026 search fix).
Each entry: title, excerpt, date, date_iso, episode, spotify, url, type,
plus optional keywords / boost consumed by tools/search_core.py ranking.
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


def entry(title, excerpt, date_iso, url, type_, episode=None, spotify=None,
          date_str=None, keywords=None, boost=None):
    e = {
        "title": clean(title),
        "excerpt": clean(excerpt)[:400],
        "date": date_str if date_str is not None else fmt_date(date_iso),
        "date_iso": date_iso or "",
        "episode": episode,
        "spotify": spotify,
        "url": url,
        "type": type_,
    }
    if keywords:
        e["keywords"] = keywords
    if boost:
        e["boost"] = boost
    return e


def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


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

    # Glossary terms (JSON-LD DefinedTermSet; rows carry slug ids and the
    # glossary JS highlights/scrolls to the hash, so anchor to the term)
    gloss = os.path.join(ROOT, "glossary", "index.html")
    if os.path.exists(gloss):
        s = open(gloss, encoding="utf-8").read()
        for m in re.finditer(
                r'"@type":\s*"DefinedTerm",\s*"name":\s*"([^"]+)",\s*'
                r'"description":\s*"([^"]*)"', s):
            entries.append(entry(m.group(1), m.group(2), "",
                                 "glossary/#" + slugify(m.group(1)),
                                 "Glossary", date_str=""))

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

    # Sections + landing pages (CES hub is in UTILITY below, boosted)
    landing = [("sections", "*.html", "Section"),
               ("shows", "index.html", "Shows"),
               ("events", "index.html", "Events")]
    for folder, pattern, type_ in landing:
        for path in sorted(glob.glob(os.path.join(ROOT, folder, pattern))):
            name = os.path.basename(path)
            if folder == "sections" and name == "index.html":
                continue
            title, excerpt, _ = page_title_excerpt(path)
            if not title:
                continue
            url = f"{folder}/" if name == "index.html" else f"{folder}/{name}"
            kw = {"shows/": "podcast shows melody ted friday discussion listen",
                  "events/": "events conferences calendar dates"}.get(url)
            entries.append(entry(title, excerpt, "", url, type_, date_str="",
                                 keywords=kw))

    # Every individual event page, from the registry so excerpts carry
    # local dates + status and past events rank below upcoming ones.
    # The CES guide is excluded: it canonicalizes to the hub (UTILITY,
    # boost 60), so search shows one CES result, not two.
    reg_path = os.path.join(HERE, "events.json")
    registry = {}
    if os.path.exists(reg_path):
        for e in json.load(open(reg_path, encoding="utf-8"))["events"]:
            registry[e["slug"]] = e
    from datetime import datetime, timezone
    from zoneinfo import ZoneInfo
    now = datetime.now(timezone.utc)
    for path in sorted(glob.glob(os.path.join(ROOT, "events", "*.html"))):
        name = os.path.basename(path)
        if name in ("index.html", "ces-2027.html"):
            continue
        title, excerpt, _ = page_title_excerpt(path)
        if not title:
            continue
        ev = registry.get(name[:-5], {})
        kw = "event conference " + name[:-5].replace("-", " ")
        date_iso, boost = "", 10
        if ev.get("start_utc"):
            tz = ZoneInfo(ev.get("tz") or "America/New_York")
            start = datetime.fromisoformat(
                ev["start_utc"].replace("Z", "+00:00"))
            end = datetime.fromisoformat(
                (ev.get("end_utc") or ev["start_utc"]).replace("Z", "+00:00"))
            date_iso = start.astimezone(tz).date().isoformat()
            status = ("Wrapped" if now >= end else
                      "Live now" if now >= (datetime.fromisoformat(
                          (ev.get("media_start_utc") or ev["start_utc"])
                          .replace("Z", "+00:00"))) else "Upcoming")
            if status == "Wrapped":
                boost = -10
            excerpt = "%s · %s — %s" % (fmt_date(date_iso), status, excerpt)
        elif ev.get("usual_month"):
            excerpt = "Date to be announced (%s) — %s" % (
                ev["usual_month"], excerpt)
        entries.append(entry(title, excerpt, date_iso, f"events/{name}",
                             "Event", keywords=kw, boost=boost))

    # Utility / landing pages (Dec 31, 2026: a sponsor searching
    # "advertise" or PR searching "press" must land here first).
    # (file, url, type, title override or None, keywords, boost)
    UTILITY = [
        ("press/index.html", "press/", "Press", "Press & Media",
         "press media kit journalist pr embargo credential logo boilerplate", 45),
        ("advertise.html", "advertise.html", "Advertise",
         "Advertise — Sponsor the Daily Tech Briefing",
         "advertise advertising sponsor sponsorship media kit rates pilot", 45),
        ("standards.html", "standards.html", "Standards",
         "Standards & Corrections",
         "standards corrections accuracy ai disclosure how we work", 40),
        ("ethics.html", "ethics.html", "Ethics", "Editor's Code of Ethics",
         "ethics code embargo sources conflicts sponsors ai disclosure", 40),
        ("contact.html", "contact.html", "Contact", "Contact",
         "contact tip correction lesson idea business email editor", 40),
        ("atlas/index.html", "atlas/", "Atlas", "60-Second AI Atlas",
         "atlas free pdf diagrams download signup", 40),
        ("subscribe/index.html", "subscribe/", "Subscribe", "Subscribe",
         "subscribe newsletter signup email free briefing atlas", 45),
        ("privacy.html", "privacy.html", "Privacy", "Privacy Policy",
         "privacy policy data analytics newsletter tracking", 35),
        ("terms.html", "terms.html", "Terms", "Terms of Use",
         "terms of use legal sponsors affiliate", 35),
        ("newsroom/index.html", "newsroom/", "Newsroom", "Newsroom",
         "newsroom how it is made agents editor production behind the scenes", 40),
        ("kit/index.html", "kit/", "Kit", "Agent Development Kit",
         "kit agent development memory skills guardrails subagents distribution", 35),
        ("system/index.html", "system/", "System", "System Map",
         "system map how dtbrief works newsroom agents architecture", 35),
        ("learn/index.html", "learn/", "Learning Center", "Learning Center",
         "lessons learning center explained plain english courses", 40),
        ("archive.html", "archive.html", "Archive", "Archive",
         "archive every story past briefings episodes search", 35),
        ("ces-2027/index.html", "ces-2027/", "CES 2027", "CES 2027",
         "ces 2027 las vegas media days show floor guide coverage", 60),
        ("leaders/index.html", "leaders/", "Leaders' Desk",
         "The Leaders' Desk",
         "leaders desk what they said quotes ceo statements weekly", 35),
        ("takes/index.html", "takes/", "Editor's Take", "Editor's Take",
         "editor take opinion francisco medina weekly", 35),
        ("breaking/index.html", "breaking/", "Breaking", "Breaking News",
         "breaking news latest updates outcomes", 35),
        ("glossary/index.html", "glossary/", "Glossary", "Glossary",
         "glossary definitions terms dictionary explained", 30),
    ]
    for rel, url, type_, title, kw, boost in UTILITY:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            print(f"SKIP utility {rel}: missing", file=sys.stderr)
            continue
        _, excerpt, _ = page_title_excerpt(path)
        entries.append(entry(title, excerpt, "", url, type_, date_str="",
                             keywords=kw, boost=boost))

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
