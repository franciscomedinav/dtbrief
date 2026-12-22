#!/usr/bin/env python3
"""DTBrief Newsroom — event log helper.

The agent jobs append events to the full (private) log:
    ~/workspace/techbriefing/newsroom-log.jsonl
and this helper rebuilds the public rollup:
    ~/workspace/dtbrief-blog/newsroom.json

Usage:
    newsroom_log.py append --agent Anchor --event done --summary "..." [--run 2026-11-25-daily] [--metrics '{...}'] [--links '{...}']
    newsroom_log.py rebuild   (regenerates newsroom.json from the log + registries)

Public-safety rule: only events with "public": true reach newsroom.json,
and only the whitelisted fields below are copied. Anything else stays private.
"""
import argparse, json, os, sys
from datetime import datetime

LOG = os.path.expanduser("~/workspace/techbriefing/newsroom-log.jsonl")
BLOG = os.path.expanduser("~/workspace/dtbrief-blog")
ROLLUP = os.path.join(BLOG, "newsroom.json")
BREAKING = os.path.join(BLOG, "tools/breaking-news.json")

PUBLIC_FIELDS = ("ts", "run", "agent", "event", "summary", "links", "metrics")
AGENTS = ["Scout", "Editor", "Writer", "Anchor", "QC", "Mixer", "Publisher", "Teacher"]


def append_event(agent, event, summary, run=None, metrics=None, links=None, public=True, ts=None):
    rec = {
        "ts": ts or datetime.now().astimezone().isoformat(timespec="seconds"),
        "run": run or "",
        "agent": agent,
        "event": event,
        "summary": summary,
        "public": bool(public),
    }
    if metrics:
        rec["metrics"] = metrics
    if links:
        rec["links"] = links
    with open(LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")
    return rec


def read_log():
    if not os.path.exists(LOG):
        return []
    out = []
    with open(LOG) as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return out


def rebuild(runs):
    """runs: archive rows built by the caller (backfill or the sync job).
    Floor + stream come from the log; breaking from the registry."""
    events = read_log()
    pub = [{k: e[k] for k in PUBLIC_FIELDS if k in e} for e in events if e.get("public")]
    # floor: latest public state per agent from the newest run in the log
    floor = []
    log_latest_run = None
    for e in reversed(events):
        if e.get("run"):
            log_latest_run = e["run"]
            break
    # The event log can go stale (last entry Dec 11, 2026) while runs keep
    # publishing; latest_run must follow the newest derived run, or a
    # rebuild regresses it (2026-12-22-daily -> 2026-12-11-daily).
    # Floor stays keyed to the log's newest run: it is log state, and
    # blanking it would be its own regression.
    latest_run = log_latest_run
    if runs:
        derived = f"{runs[0]['date']}-{runs[0].get('kind') or 'daily'}"
        if not latest_run or derived[:10] > latest_run[:10]:
            latest_run = derived
    for a in AGENTS:
        state, last = "idle", None
        for e in events:
            if e.get("agent") == a and e.get("run") == log_latest_run and e.get("public"):
                last = e
                if e["event"] == "done":
                    state = "done"
                elif e["event"] == "start":
                    state = "working"
                elif e["event"] == "fail":
                    state = "failed"
        floor.append({
            "agent": a,
            "state": state,
            "last": (last or {}).get("summary"),
            "ts": (last or {}).get("ts"),
        })
    breaking = []
    if os.path.exists(BREAKING):
        data = json.load(open(BREAKING))
        breaking = data.get("items", [])
    today = runs[0] if runs else None
    rollup = {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "latest_run": latest_run,
        "today": today,
        "floor": floor,
        "stream": list(reversed(pub))[:40],
        "runs": runs,
        "breaking": breaking,
    }
    with open(ROLLUP, "w") as f:
        json.dump(rollup, f, indent=1)
    return rollup


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("append")
    a.add_argument("--agent", required=True)
    a.add_argument("--event", required=True, choices=["start", "done", "fail", "note"])
    a.add_argument("--summary", required=True)
    a.add_argument("--run", default="")
    a.add_argument("--metrics")
    a.add_argument("--links")
    a.add_argument("--private", action="store_true")
    sub.add_parser("rebuild")
    args = ap.parse_args()
    if args.cmd == "append":
        rec = append_event(
            args.agent, args.event, args.summary, run=args.run,
            metrics=json.loads(args.metrics) if args.metrics else None,
            links=json.loads(args.links) if args.links else None,
            public=not args.private,
        )
        print(json.dumps(rec))
    else:
        # standalone rebuild keeps the existing runs table
        existing = []
        if os.path.exists(ROLLUP):
            existing = json.load(open(ROLLUP)).get("runs", [])
        r = rebuild(existing)
        print(f"rebuilt: {len(r['runs'])} runs, stream {len(r['stream'])} events")
