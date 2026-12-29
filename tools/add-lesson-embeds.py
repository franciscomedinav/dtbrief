#!/usr/bin/env python3
"""Insert YouTube lesson-video embeds into lesson pages (Dec 8, 2026).

Reads tools/lesson-videos.json (lesson, slug, video_id, public_et) and
inserts a click-to-play facade into learn/<slug> right after the byline
block, before the hero figure. Idempotent: pages already containing the
embed for that video ID are skipped. The embed carries data-public; the
JS in assets/v3.js hides the block until that instant, so scheduled
videos never show a broken player and appear automatically when public.

Usage: python3 tools/add-lesson-embeds.py [--dry-run]
Prints one line per page: inserted / already present / ERROR.
Exit code 1 if any page errors.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "tools" / "lesson-videos.json"

EMBED = """        <!-- lesson-video -->
        <div class="lesson-video" data-video-id="{vid}" data-public="{public}">
          <button class="lesson-video-facade" type="button" aria-label="Watch the lesson video on YouTube">
            <img src="https://i.ytimg.com/vi/{vid}/hqdefault.jpg" alt="" loading="lazy" width="480" height="360" />
            <span class="lesson-video-play" aria-hidden="true"><svg width="26" height="26" viewBox="0 0 24 24" fill="none"><path d="M7 4.8v14.4c0 .9 1 1.5 1.8 1L20 13a1.25 1.25 0 0 0 0-2L8.8 3.9C8 3.4 7 4 7 4.8Z" fill="currentColor"/></svg></span>
            <span class="lesson-video-label">Watch the lesson video</span>
          </button>
          <noscript><style>.lesson-video{{display:block}}.lesson-video-facade{{display:none}}</style><p class="lesson-video-noscript"><a href="https://youtu.be/{vid}">Watch the lesson video on YouTube</a></p></noscript>
        </div>
        <!-- /lesson-video -->
"""

# Anchor: end of the byline block (the byline div closes, then hero figure).
BYLINE_END = re.compile(r'(<!-- /byline -->\n|<div class="byline">.*?</div>\n)', re.S)


def main():
    dry = "--dry-run" in sys.argv
    entries = json.loads(REGISTRY.read_text(encoding="utf-8"))
    errors = 0
    for e in entries:
        page = ROOT / "learn" / e["slug"]
        if not page.exists():
            print(f"ERROR lesson {e['lesson']}: {page} missing")
            errors += 1
            continue
        html = page.read_text(encoding="utf-8")
        if f'data-video-id="{e["video_id"]}"' in html:
            print(f"lesson {e['lesson']}: already present ({e['slug']})")
            continue
        if "<!-- lt-watch -->" in html:
            # Tightened template (Dec 29, 2026): hero carries a small
            # "Watch instead" link instead of the embed facade.
            watch = ('<a class="lt-watch" href="https://youtu.be/%s" '
                     'target="_blank" rel="noopener">&#9654; Watch '
                     'instead &mdash; the video version of this lesson</a>'
                     % e["video_id"])
            if not dry:
                page.write_text(html.replace("<!-- lt-watch -->", watch, 1),
                                encoding="utf-8")
            print(f"lesson {e['lesson']}: watch link "
                  f"{'would insert' if dry else 'inserted'} ({e['slug']})")
            continue
        m = BYLINE_END.search(html)
        if not m:
            print(f"ERROR lesson {e['lesson']}: byline anchor not found in {e['slug']}")
            errors += 1
            continue
        embed = EMBED.format(vid=e["video_id"], public=e["public_et"])
        new = html[: m.end()] + "\n" + embed + html[m.end():]
        if dry:
            print(f"lesson {e['lesson']}: would insert into {e['slug']}")
        else:
            page.write_text(new, encoding="utf-8")
            print(f"lesson {e['lesson']}: inserted into {e['slug']}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
