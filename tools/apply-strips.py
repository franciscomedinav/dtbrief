#!/usr/bin/env python3
"""Sitewide strips pass for pages outside the shared header.

Pepe, Dec 29, 2026: blue CES band + red Breaking band on ALL pages.
Inner pages get both from tools/set-topnav.py header_block() and the
homepage from tools/build-homepage-v3.py; this script covers the
standalone page (404.html) and bumps the v3.css/v3.js asset token sitewide so no
visitor is stranded on a cached stylesheet without the band CSS.

Run after tools/set-topnav.py whenever a breaking item goes live,
changes, or expires, then push every changed page. Idempotent.
"""
import glob
import importlib.util
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOKEN = "20261231-10"


def _load(name):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def strips_block(prefix, wrapper_class):
    breaking = _load("breaking_strip").strip_html(prefix, indent="    ")
    ces = _load("ces_strip").strip_html(prefix, indent="    ",
                                        variant="blue")
    bands = "\n".join(b for b in (breaking, ces) if b)
    if not bands:
        return ""
    return (f'    <div class="{wrapper_class}">\n{bands}\n    </div>')


STRIPS_RE = re.compile(
    r'    <div class="(?:sr-wrap|srm-inner|strips-wrap)">\n'
    r'(?:    <!-- (?:breaking-news-strip|ces-2027-strip) -->.*?'
    r'    <!-- /(?:breaking-news-strip|ces-2027-strip) -->\n?)+'
    r'    </div>', re.S)
OLD_CES_RE = re.compile(
    r'    <!-- ces-2027-strip -->.*?    <!-- /ces-2027-strip -->', re.S)


def refresh_standalone(rel, prefix, wrapper_class, anchor):
    path = os.path.join(ROOT, rel)
    html = open(path, encoding="utf-8").read()
    block = strips_block(prefix, wrapper_class)
    if STRIPS_RE.search(html):
        new = STRIPS_RE.sub(lambda _: block, html, count=1)
    elif OLD_CES_RE.search(html):
        new = OLD_CES_RE.sub(lambda _: block, html, count=1)
    elif block:
        assert anchor in html, f"{rel}: anchor not found"
        new = html.replace(anchor, anchor + "\n" + block, 1)
    else:
        new = html
    if new != html:
        open(path, "w", encoding="utf-8").write(new)
        print("strips refreshed:", rel)
    return new != html


def main():
    changed = []
    # 404: standalone, strips inside .sr-wrap under <body>.
    if refresh_standalone("404.html", "", "sr-wrap", "  <body>"):
        changed.append("404.html")
    # Python-for-AI page (Dec 29, 2026) now carries the shared
    # set-topnav header like every inner page, so its bands refresh
    # with tools/set-topnav.py — no standalone pass here.
    # Asset token sitewide (never-fetched value; cache-trap rule).
    token_changed = []
    for path in sorted(glob.glob(os.path.join(ROOT, "**", "*.html"),
                                 recursive=True)):
        rel = os.path.relpath(path, ROOT)
        if rel.startswith("tools" + os.sep):
            continue
        html = open(path, encoding="utf-8").read()
        new = re.sub(r"(/assets/v3\.(?:css|js)\?v=)[0-9-]+",
                     r"\g<1>" + TOKEN, html)
        if new != html:
            open(path, "w", encoding="utf-8").write(new)
            token_changed.append(rel)
    print("token %s bumped on %d pages" % (TOKEN, len(token_changed)))
    print("standalone strips changed:", changed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
