#!/usr/bin/env python3
"""Apply the DTBrief v3 ("Signal Room") shell to a page, in place.

What it does (idempotent — a page already carrying /assets/v3.css is
skipped):
  1. <html lang="en"> gains data-theme="dark" (the default theme).
  2. The head style block's light :root variable block is replaced by the
     v3 themed blocks: :root[data-theme="dark"] (default) and
     :root[data-theme="light"], using the SAME variable names the page
     CSS already reads, so every component restyles by variable.
  3. The old @media (prefers-color-scheme: dark) :root block is removed —
     the viewer's toggle (localStorage "dtb-theme") owns the theme now.
  4. Before </head>: the pre-paint theme script, /assets/v3.css and
     /assets/v3.js (defer). v3.js injects the masthead toggle button.
  5. The newsletter band's inline light-theme styles become the .nl-*
     classes styled in v3.css (the band is black in both v3 themes).

Body content, component CSS, the footer, the sticky nav and every
existing class hook are left untouched. Only full pages (with <html>,
a --paper :root block and </head>) are transformed; fragments are
returned unchanged.

CLI: python3 tools/v3_transform.py file1.html [file2.html ...]
"""
import re
import sys

DARK_VARS = """--paper: #0A0F1E;
        --ink: #EDF1F8;
        --ink-soft: #C7D3E8;
        --ink-faint: #93A0B8;
        --rule: #263350;
        --accent: #00C2FF;
        --accent-soft: rgba(0, 194, 255, 0.12);
        --card: #101A30;
        --chip-bg: #EDF1F8;
        --chip-ink: #0A0F1E;"""

LIGHT_VARS = """--paper: #F5F5F7;
        --ink: #1D1D1F;
        --ink-soft: #424245;
        --ink-faint: #6E6E73;
        --rule: #D2D2D7;
        --accent: #0066CC;
        --accent-soft: rgba(0, 113, 227, 0.08);
        --card: #ffffff;
        --chip-bg: #1D1D1F;
        --chip-ink: #F5F5F7;"""

HEAD_INJECT = """<script>(function(){try{var t=localStorage.getItem('dtb-theme');if(t==='light'||t==='dark'){document.documentElement.setAttribute('data-theme',t);}}catch(e){}})();</script>
    <link rel="stylesheet" href="/assets/v3.css?v=20261231-11" />
    <script src="/assets/v3.js?v=20261231-11" defer></script>
    """

ROOT_RE = re.compile(r":root\s*\{\s*--paper:\s*#F4F6F8;[^{}]*\}")
DARK_MEDIA_RE = re.compile(
    r"@media\s*\(prefers-color-scheme:\s*dark\)\s*\{\s*:root\s*\{[^{}]*\}\s*\}")

# Newsletter band: exact inline-style strings emitted by the builders.
BAND_SWAPS = [
    # container, posts/lessons variant (with and without the class)
    ('<div class="newsletter-band" style="margin:28px 0 8px;padding:24px 20px;'
     'border:1px solid #D8DEE7;border-radius:12px;background:#EDF1F8;">',
     '<div class="newsletter-band nl-band">'),
    ('<div style="margin:28px 0 8px;padding:24px 20px;'
     'border:1px solid #D8DEE7;border-radius:12px;background:#EDF1F8;">',
     '<div class="nl-band">'),
    # heading / paragraph / button, posts variant
    ("style=\"font-family:'Sora',sans-serif;font-weight:700;font-size:21px;"
     "line-height:1.25;color:#0A0F1E;margin:0 0 6px;\"", 'class="nl-h"'),
    ('style="font-size:15.5px;line-height:1.5;color:#2E3A52;margin:0 0 16px;"',
     'class="nl-p"'),
    ('style="display:block;text-align:center;background:#0A0F1E;color:#F4F6F8;'
     'border-radius:999px;padding:13px 22px;'
     "font-family:'IBM Plex Mono',monospace;font-size:15px;font-weight:600;"
     'text-decoration:none;"', 'class="nl-btn"'),
    # container, events variant
    ('<div style="margin:28px 0 8px;padding:22px 20px;background:#EDF1F8;'
     'border:1px solid #D8DEE7;border-radius:14px;">',
     '<div class="nl-band">'),
    # heading / paragraph / button, events variant
    ("style=\"font-family:'Sora',sans-serif;font-weight:700;font-size:19px;"
     "color:#0A0F1E;\"", 'class="nl-h nl-h-sm"'),
    ('style="margin:6px 0 14px;color:#2E3A52;font-size:15px;line-height:1.5;"',
     'class="nl-p"'),
    ('style="display:block;text-align:center;background:#0A0F1E;color:#FFFFFF;'
     "font-family:'Sora',sans-serif;font-weight:700;font-size:16px;"
     'padding:13px 16px;border-radius:999px;text-decoration:none;"',
     'class="nl-btn"'),
]


def transform(html):
    """Return the v3 version of a full page's HTML (or the input
    unchanged when it is not a transformable full page / already v3)."""
    if "/assets/v3.css" in html:
        return html
    if "<html" not in html or "</head>" not in html:
        return html
    m = ROOT_RE.search(html)
    if not m:
        return html

    # 1. default theme on <html>
    html = re.sub(r'<html lang="en">', '<html lang="en" data-theme="dark">',
                  html, count=1)

    # 2. themed variable blocks
    def _block(selector, vars_str):
        lines = [ln.strip() for ln in vars_str.strip().splitlines()]
        return "%s {\n        %s\n      }" % (selector, "\n        ".join(lines))
    themed = (_block(':root, :root[data-theme="dark"]', DARK_VARS) +
              "\n      " + _block(':root[data-theme="light"]', LIGHT_VARS))
    html = ROOT_RE.sub(lambda _: themed, html, count=1)

    # 3. drop the OS-driven dark block
    html = DARK_MEDIA_RE.sub("", html, count=1)

    # 4. head injections
    html = html.replace("</head>", HEAD_INJECT + "</head>", 1)

    # 5. newsletter band classes
    for old, new in BAND_SWAPS:
        html = html.replace(old, new)
    return html


def main(paths):
    for path in paths:
        with open(path, encoding="utf-8") as f:
            before = f.read()
        after = transform(before)
        if after != before:
            with open(path, "w", encoding="utf-8") as f:
                f.write(after)
            print("v3: %s" % path)
        else:
            print("skip: %s" % path)


if __name__ == "__main__":
    main(sys.argv[1:])
