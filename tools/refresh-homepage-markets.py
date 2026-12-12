#!/usr/bin/env python3
"""Refresh the homepage Markets block with the latest trading close.

Weekend-staleness fix (Pepe, Dec 12, 2026): the homepage is built on
weekday mornings with the previous close, so from Friday's build until
Monday's, the block showed Thursday's close and Friday's close never
appeared. The label was honest ("Thursday's close · Dec 10") but stale.

This rebuilds the homepage from the most recent per-day homepage JSON
with the markets block refilled by tools/fetch-markets.py — on a
Saturday that yields Friday's close, correctly labeled. The day's
story-tied movers are dropped for the weekend (their "why" lines belong
to the weekday build); indexes only. Everything else on the page —
episode hero, stories, Packt strip (date-gated on the JSON date),
previous-briefing cards — rebuilds unchanged from the same JSON.

No-op when the newest homepage JSON is dated today or later (a weekday
build already carries fresh markets + movers), unless --force.

Wired into tools/build-events.py, which the 07:54 ET events refresh
runs seven days a week: on Saturdays and Sundays it calls this before
patching the events strip into the homepage.
"""
import datetime
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

TOOLS = os.path.dirname(os.path.abspath(__file__))
BRIEFING_DIR = os.path.expanduser("~/workspace/techbriefing")


def latest_homepage_json():
    paths = sorted(glob.glob(os.path.join(
        BRIEFING_DIR, "????-??-??-homepage.json")))
    assert paths, "no homepage JSON found in %s" % BRIEFING_DIR
    path = paths[-1]
    m = re.search(r"(\d{4}-\d{2}-\d{2})-homepage\.json$", path)
    return path, datetime.date.fromisoformat(m.group(1))


def main(argv):
    force = "--force" in argv
    path, json_date = latest_homepage_json()
    today = datetime.date.today()
    if json_date >= today and not force:
        print("markets refresh: homepage JSON is dated %s (today %s) — "
              "already fresh, no-op" % (json_date, today))
        return 0
    data = json.load(open(path, encoding="utf-8"))
    markets = data.get("markets") or {}
    markets["movers"] = []  # weekend: indexes only, no stale story movers
    data["markets"] = markets
    with tempfile.NamedTemporaryFile(
            "w", suffix="-homepage-weekend.json", delete=False,
            encoding="utf-8") as tmp:
        json.dump(data, tmp, ensure_ascii=False)
        tmp_path = tmp.name
    try:
        subprocess.run([sys.executable,
                        os.path.join(TOOLS, "fetch-markets.py"), tmp_path],
                       check=True)
        subprocess.run([sys.executable,
                        os.path.join(TOOLS, "build-homepage-v3.py"),
                        tmp_path], check=True)
    finally:
        os.unlink(tmp_path)
    print("markets refresh: homepage rebuilt from %s with latest close"
          % os.path.basename(path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
