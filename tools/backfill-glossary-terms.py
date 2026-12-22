#!/usr/bin/env python3
"""Backfill lesson key terms into tools/lessons.json (Pepe, Dec 21, 2026).

The Glossary used to carry one title term per lesson; the key terms at
the end of each lesson were rendered and discarded. This one-time
(idempotent) backfill extracts the Key terms section from every
published lesson HTML file (learn/<slug>.html, slugs from the registry
so drafts are excluded) and stores them in the registry entry's
"terms" field, which tools/build-glossary.py merges into the Glossary.
New lessons get the field directly from tools/build-lesson.py.

Standalone: python3 tools/backfill-glossary-terms.py
"""
import html as html_mod
import json
import os
import re

BASE = os.path.expanduser("~/workspace/dtbrief-blog")
REGISTRY = os.path.join(BASE, "tools", "lessons.json")

TERMS_RE = re.compile(
    r'<h2 id="terms">Key terms</h2>\s*<ul class="watch">(.*?)</ul>',
    re.S)
ITEM_RE = re.compile(
    r'<span class="w-label">(.*?)</span>\s*<span>(.*?)</span>', re.S)


def extract_terms(slug):
    path = os.path.join(BASE, "learn", slug + ".html")
    with open(path, encoding="utf-8") as f:
        h = f.read()
    m = TERMS_RE.search(h)
    if not m:
        return []
    return [{"term": html_mod.unescape(t).strip(),
             "def": html_mod.unescape(d).strip()}
            for t, d in ITEM_RE.findall(m.group(1))]


def main():
    registry = json.load(open(REGISTRY, encoding="utf-8"))
    total = 0
    for entry in registry:
        terms = extract_terms(entry["slug"])
        entry["terms"] = terms
        total += len(terms)
        print("%s: %d terms" % (entry["slug"], len(terms)))
    with open(REGISTRY, "w", encoding="utf-8") as f:
        # Match build-lesson.py save_registry formatting exactly.
        json.dump(registry, f, indent=2)
        f.write("\n")
    print("backfilled %d key-term entries across %d lessons"
          % (total, len(registry)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
