#!/usr/bin/env python3
"""Per-article share images (og:image / twitter:image), 1200x630 JPG.

Dec 12, 2026 (Pepe's improvement list, item 2): every post, lesson and
Editor's Take gets its own share image at assets/og/<slug>.jpg instead
of the site-wide generic card (assets/og-card-1200x630.png, which the
section/index pages keep).

  - Lessons with a hero image (learn/assets/*-hero.webp referenced by
    the page) use that hero, centre-cropped to 1200x630.
  - Everything else gets a generated Signal Room card: ink background,
    brand mark, kicker, headline (measured with PIL and shrunk until
    it fits), "Daily Tech Briefing" + date footer.

Usage:
  # One page (title/date/type/hero read from the HTML); --patch also
  # rewrites the page's og:image + twitter:image to the new image:
  python3 tools/make-og-image.py posts/2026-12-11-....html --patch
  python3 tools/make-og-image.py learn/2026-12-11-....html --patch
  python3 tools/make-og-image.py takes/2026-12-05-....html --patch

  # Explicit fields (no page needed):
  python3 tools/make-og-image.py --slug 2026-12-14-example \
      --title "Headline here" --date 2026-12-14 --type post
  # --type is post|lesson|take; --hero <path> forces a hero crop;
  # --out <path> overrides assets/og/<slug>.jpg.

  # Backfill every post/lesson/take (62 pages on Dec 12, 2026):
  python3 tools/make-og-image.py --all --patch

Daily run: after writing the day's post and lesson, run this on both
pages with --patch, then upload the two JPGs in the step-10d binary
(GitHub web UI) stage alongside the MP3s. JPGs are binaries: NEVER put
them in a push-files manifest (text only).

Prints one line per image: "<repo-relative path> <bytes> <kind>".
"""
import argparse
import html as html_mod
import os
import re
import sys
from datetime import date as _date

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1200, 630
INK = (10, 15, 30)
SIGNAL = (0, 194, 255)
VOLT = (255, 200, 0)
WHITE = (255, 255, 255)
AIR = (237, 241, 248)
MIST = (199, 211, 232)
FONTS = "/home/hatch/workspace/youtube/daily-tech-briefing/brand/fonts"
KICKERS = {
    "post": "DAILY TECH BRIEFING",
    "lesson": "LEARNING CENTER",
    "take": "THE EDITOR'S TAKE",
}
TYPE_DIRS = {"posts": "post", "learn": "lesson", "takes": "take"}


def F(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def clean_headline(title):
    t = html_mod.unescape(title or "").strip()
    for suffix in (" — Daily Tech Briefing", " - Daily Tech Briefing",
                   " — The Editor's Take", " — Learning Center",
                   ": What Happened, Why It Matters, What Comes Next"):
        if t.endswith(suffix):
            t = t[: -len(suffix)].strip()
    return t


def date_label(iso):
    try:
        d = _date.fromisoformat(iso[:10])
    except (ValueError, TypeError):
        return iso or ""
    return d.strftime("%B %-d, %Y")


def wrap(draw, text, font, max_w):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if font.getlength(trial) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_mark(img, mx, my, ms):
    """Brand mark (play tile + broadcast arcs), geometry from
    build-og-card.py / make_episode_art.py (viewBox 96)."""
    d = ImageDraw.Draw(img)
    s = ms / 96.0
    tx, ty, tw = mx + 4 * s, my + 14 * s, 66 * s
    d.rounded_rectangle((tx, ty, tx + tw, ty + tw), radius=17 * s,
                        fill=SIGNAL)
    d.polygon([(mx + 34 * s, my + 33.5 * s), (mx + 34 * s, my + 62.5 * s),
               (mx + 61 * s, my + 48 * s)], fill=INK)
    for cx, cy, r, alpha in ((76, 37, 17, 255), (84.5, 37, 29, 115)):
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ld.arc((mx + (cx - r) * s, my + (cy - r) * s,
                mx + (cx + r) * s, my + (cy + r) * s),
               start=-90, end=90, fill=VOLT + (alpha,),
               width=max(3, int(6.5 * s)))
        img.paste(Image.alpha_composite(img.convert("RGBA"), layer)
                  .convert("RGB"), (0, 0))
    return img


def card_image(title, iso_date, kind):
    img = Image.new("RGB", (W, H), INK)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((W - 500, -420, W + 260, 340), fill=(0, 194, 255, 70))
    glow = glow.filter(ImageFilter.GaussianBlur(140))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    img = draw_mark(img, 64, 48, 120)
    d = ImageDraw.Draw(img)

    # Kicker right of the mark, Volt mono.
    f_kick = F("IBMPlexMono-SemiBold.ttf", 30)
    d.text((212, 84), KICKERS.get(kind, "DAILY TECH BRIEFING"),
           font=f_kick, fill=VOLT)

    # Headline: shrink until it fits the box (max 4 lines).
    headline = clean_headline(title)
    max_w, box_top, box_h = W - 128, 216, 300
    size = 76
    while size > 30:
        font = F("Sora-ExtraBold.ttf", size)
        lines = wrap(d, headline, font, max_w)
        if len(lines) <= 4 and len(lines) * int(size * 1.18) <= box_h:
            break
        size -= 4
    font = F("Sora-ExtraBold.ttf", size)
    lines = wrap(d, headline, font, max_w)
    assert all(font.getlength(ln) <= max_w for ln in lines), \
        "headline line overflows: %r" % headline
    y = box_top
    for ln in lines:
        d.text((64, y), ln, font=font, fill=WHITE)
        y += int(size * 1.18)

    # Footer: brand left, date right.
    f_foot = F("IBMPlexMono-SemiBold.ttf", 27)
    d.text((64, H - 72), "Daily Tech Briefing", font=f_foot, fill=AIR)
    label = date_label(iso_date)
    if label:
        d.text((W - 64 - f_foot.getlength(label), H - 72), label,
               font=f_foot, fill=MIST)
    # Signal rule above the footer.
    d.rectangle((64, H - 104, W - 64, H - 100), fill=SIGNAL)
    return img


def hero_image(hero_path):
    """Centre-crop a lesson hero to 1200x630."""
    img = Image.open(hero_path).convert("RGB")
    target = W / H
    w, h = img.size
    if w / h > target:  # too wide: crop width
        nw = int(h * target)
        x = (w - nw) // 2
        img = img.crop((x, 0, x + nw, h))
    else:  # too tall: crop height, biased slightly above centre
        nh = int(w / target)
        y = max(0, int((h - nh) * 0.38))
        img = img.crop((0, y, w, y + nh))
    return img.resize((W, H), Image.LANCZOS)


def page_fields(path):
    """Title/date/type/hero/slug for a post, lesson or take page."""
    rel = os.path.relpath(path, ROOT)
    parts = rel.split(os.sep)
    kind = TYPE_DIRS.get(parts[0]) if len(parts) > 1 else None
    slug = os.path.splitext(os.path.basename(path))[0]
    text = open(path, encoding="utf-8").read()
    m = re.search(r'property="og:title" content="([^"]*)"', text)
    if not m:
        m = re.search(r"<title>([^<]*)</title>", text)
    title = m.group(1) if m else slug
    m = re.search(r'"datePublished"\s*:\s*"([^"]+)"', text)
    iso = m.group(1) if m else slug[:10]
    hero = None
    if kind == "lesson":
        for src in re.findall(r'(?:src|href)="([^"]*\.webp)"', text):
            if "-hero" in src:
                cand = os.path.normpath(
                    os.path.join(os.path.dirname(path), src))
                if os.path.exists(cand):
                    hero = cand
                    break
    return {"slug": slug, "title": title, "date": iso, "type": kind,
            "hero": hero, "path": path}


def make_image(slug, title, iso_date, kind, hero=None, out=None):
    out = out or os.path.join(ROOT, "assets", "og", slug + ".jpg")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if hero and os.path.exists(hero):
        img, how = hero_image(hero), "hero"
    else:
        img, how = card_image(title, iso_date, kind), "card"
    assert img.size == (W, H)
    img.save(out, "JPEG", quality=88)
    return out, how


def patch_page(path, slug):
    """Point og:image + twitter:image at assets/og/<slug>.jpg."""
    url = "https://dtbrief.com/assets/og/%s.jpg" % slug
    text = open(path, encoding="utf-8").read()
    new, n1 = re.subn(r'(<meta property="og:image" content=")[^"]*(" />)',
                      r"\g<1>" + url + r"\g<2>", text, count=1)
    new, n2 = re.subn(r'(<meta name="twitter:image" content=")[^"]*(" />)',
                      r"\g<1>" + url + r"\g<2>", new, count=1)
    assert n1 == 1 and n2 == 1, "og/twitter image tags not found in %s" % path
    if new != text:
        open(path, "w", encoding="utf-8").write(new)
    return url


def all_pages():
    pages = []
    for d in ("posts", "learn", "takes"):
        folder = os.path.join(ROOT, d)
        for name in sorted(os.listdir(folder)):
            if name.endswith(".html") and name != "index.html":
                pages.append(os.path.join(folder, name))
    return pages


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pages", nargs="*", help="page HTML paths (repo-relative)")
    ap.add_argument("--all", action="store_true",
                    help="every post/lesson/take page")
    ap.add_argument("--patch", action="store_true",
                    help="rewrite og:image/twitter:image in each page")
    ap.add_argument("--slug")
    ap.add_argument("--title")
    ap.add_argument("--date")
    ap.add_argument("--type", choices=["post", "lesson", "take"],
                    default="post")
    ap.add_argument("--hero")
    ap.add_argument("--out")
    args = ap.parse_args(argv)

    counts = {}
    if args.slug:
        assert args.title, "--slug needs --title"
        out, how = make_image(args.slug, args.title, args.date or "",
                              args.type, hero=args.hero, out=args.out)
        print("%s %d %s" % (os.path.relpath(out, ROOT),
                            os.path.getsize(out), how))
        return 0
    pages = all_pages() if args.all else [
        p if os.path.isabs(p) else os.path.join(ROOT, p) for p in args.pages]
    if not pages:
        ap.print_help()
        return 2
    for path in pages:
        f = page_fields(path)
        out, how = make_image(f["slug"], f["title"], f["date"], f["type"],
                              hero=f["hero"])
        if args.patch:
            patch_page(path, f["slug"])
        key = "%s/%s" % (f["type"], how)
        counts[key] = counts.get(key, 0) + 1
        print("%s %d %s" % (os.path.relpath(out, ROOT),
                            os.path.getsize(out), key))
    print("og images: %s (%d total)" % (counts, sum(counts.values())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
