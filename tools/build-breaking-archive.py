#!/usr/bin/env python3
"""Regenerate breaking/index.html from tools/breaking-news.json.

Dec 29, 2026 organized archive (Pepe approved preview): every story has
a dated outcome, Developing/Updated/Resolved status, category, caveat,
related-story links and outcome sources. Compact month-grouped rows open
for the original report and sources; category/status/search filters run
in-page. The builder validates the registry and warns when a Developing
story's outcome check is more than two days old (the morning-run guard).
"""
import datetime
import html
import json
import os
import re
import sys
from collections import Counter
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ROOT, "tools", "breaking-news.json")
SHELL_SRC = os.path.join(ROOT, "archive.html")
OUT = os.path.join(ROOT, "breaking", "index.html")
ASSET_TOKEN = "20261231-10"
CATEGORIES = ["Security", "Chips and policy", "Outages", "Business"]
STATUSES = ["Developing", "Updated", "Resolved"]

BAND = """
        <div class="nl-band">
          <div class="nl-h nl-h-sm">The Daily Tech Briefing, in your inbox by 7 AM</div>
          <p class="nl-p">Weekday mornings: the 8&ndash;10 tech stories that matter, explained in plain English in about 4 minutes. Friday at noon: Melody and Ted discuss the week. Free, no spam, unsubscribe anytime.</p>
          <form class="nl-form" data-nl-form><input type="email" name="email" required placeholder="you@example.com" aria-label="Email address"><button type="submit" class="nl-btn">Subscribe</button><p class="nl-msg" role="status" aria-live="polite"></p></form>
          <div class="nl-more"><a href="/subscribe/">See what you get &rarr;</a></div>
        </div>
"""

PAGE_JS = """
<script>
(function(){
var cat="All",status="All",query="";
var rows=[].slice.call(document.querySelectorAll(".bn2-row"));
var months=[].slice.call(document.querySelectorAll(".bn2-month-wrap"));
function setOpen(row,on){row.classList.toggle("open",on);var t=row.querySelector(".bn2-toggle");t.setAttribute("aria-expanded",on);t.textContent=on?"Close \\u25b4":"Open \\u25be";}
function render(){
 var vis=0;
 rows.forEach(function(r){
  var show=(cat==="All"||r.dataset.cat===cat)&&(status==="All"||r.dataset.status===status)&&(!query||r.dataset.search.indexOf(query)>-1);
  r.hidden=!show;if(show)vis++;
 });
 months.forEach(function(m){
  var n=[].slice.call(m.querySelectorAll(".bn2-row")).filter(function(r){return !r.hidden}).length;
  m.hidden=n===0;var c=m.querySelector(".bn2-month-count");if(c)c.textContent=n+(n===1?" story":" stories");
 });
 document.querySelectorAll("[data-filter-kind]").forEach(function(b){
  var cur=b.dataset.filterKind==="cat"?cat:status;
  b.setAttribute("aria-pressed",b.dataset.filterValue===cur);
 });
 document.getElementById("bn2-empty").classList.toggle("show",vis===0);
 document.getElementById("bn2-showing").textContent="SHOWING "+vis+" OF "+rows.length+" STORIES"+(cat!=="All"?" \\u00b7 "+cat.toUpperCase():"")+(status!=="All"?" \\u00b7 "+status.toUpperCase():"")+(query?' \\u00b7 \\u201c'+query.toUpperCase()+'\\u201d':"");
}
function reset(){cat="All";status="All";query="";document.getElementById("bn2-q").value="";render();}
document.querySelectorAll("[data-filter-kind]").forEach(function(b){b.onclick=function(){
 if(b.dataset.filterKind==="cat")cat=b.dataset.filterValue;else status=b.dataset.filterValue;render();
 if(b.classList.contains("bn2-stat"))document.querySelector(".bn2-controls").scrollIntoView({behavior:"smooth"});
};});
rows.forEach(function(r){r.querySelector(".bn2-toggle").onclick=function(){setOpen(r,!r.classList.contains("open"))};});
document.querySelectorAll("[data-jump]").forEach(function(b){b.onclick=function(){
 reset();var r=document.getElementById("row-"+b.dataset.jump);if(!r)return;
 setOpen(r,true);r.scrollIntoView({behavior:"smooth",block:"start"});
 r.classList.add("flash");setTimeout(function(){r.classList.remove("flash")},1800);
};});
document.getElementById("bn2-reset").onclick=reset;
document.getElementById("bn2-empty-reset").onclick=reset;
document.getElementById("bn2-q").addEventListener("input",function(e){query=e.target.value.trim().toLowerCase();render();});
render();
})();
</script>
"""


def _load_topnav():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "set_topnav", os.path.join(ROOT, "tools", "set-topnav.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TOPNAV = _load_topnav()


def esc(value):
    return html.escape(str(value or ""))


def validate(items):
    ids = [it.get("id") for it in items]
    assert len(ids) == len(set(ids)) and all(ids), "breaking ids must be unique"
    for it in items:
        for field in ("date", "date_label", "headline", "summary", "post",
                      "category", "status", "outcome", "outcome_checked",
                      "caveat", "related", "outcome_links", "links"):
            assert it.get(field) not in (None, ""), "%s missing %s" % (it.get("id"), field)
        assert it["category"] in CATEGORIES, it
        assert it["status"] in STATUSES, it
        assert all(r in ids for r in it["related"]), it["id"]
        assert not any(ln.get("href") == "breaking/" or
                       ln.get("label") == "Past breaking news"
                       for ln in it["links"]), it["id"]
    assert sum(1 for it in items if it.get("live")) <= 1


def stale_developing(items):
    today = datetime.datetime.now(ZoneInfo("America/New_York")).date()
    stale = []
    for it in items:
        if it["status"] != "Developing":
            continue
        checked = datetime.date.fromisoformat(it["outcome_checked"])
        if (today - checked).days > 2:
            stale.append(it)
    return stale


def shell():
    source = open(SHELL_SRC, encoding="utf-8").read()
    marker = '    <div class="wrap">'
    assert marker in source
    top = source.split(marker, 1)[0] + marker + "\n"
    swaps = [
        ("Archive — Daily Tech Briefing", "Breaking News — Daily Tech Briefing"),
        ('content="Every story from every Daily Tech Briefing, newest first — each linked to the original reporting."',
         'content="Every DTBrief breaking story, newest first — with a dated outcome, status and original sources, so old stories do not read as live."'),
        ('content="https://dtbrief.com/archive.html"', 'content="https://dtbrief.com/breaking/"'),
        ('<link rel="canonical" href="https://dtbrief.com/archive.html" />',
         '<link rel="canonical" href="https://dtbrief.com/breaking/" />'),
        ("<strong>Archive</strong>", "<strong>Breaking News</strong>"),
        ("Every story, newest first", "Breaking, with outcomes"),
        ('href="favicon.svg"', 'href="../favicon.svg"'),
    ]
    for old, new in swaps:
        assert old in top, old
        top = top.replace(old, new)
    top = re.sub(r"/assets/v3\.(css|js)\?v=[^\"']+",
                 r"/assets/v3.\1?v=" + ASSET_TOKEN, top)
    top = TOPNAV.apply_to_html(top, "../", "breaking")
    fmark = "    <!-- site-footer -->"
    assert fmark in source
    tail = fmark + source.split(fmark, 1)[1]
    tail = re.sub(r'href="(?!https?:|//|#|mailto:)([^"]+)"', r'href="../\1"', tail)
    tail = tail.replace('  <script src="search.js" defer></script>\n', "")
    tail = re.sub(r"/assets/v3\.(css|js)\?v=[^\"']+",
                  r"/assets/v3.\1?v=" + ASSET_TOKEN, tail)
    return top, tail


def source_links(links):
    out = []
    for ln in links:
        href = ln["href"]
        if ln.get("site"):
            href = "../" + href
            out.append('<a href="%s">%s</a>' % (esc(href), esc(ln["label"])))
        else:
            out.append('<a href="%s" target="_blank" rel="noopener">%s ↗</a>'
                       % (esc(href), esc(ln["label"])))
    return "".join(out)


def row_html(it, by_id):
    date = datetime.date.fromisoformat(it["date"])
    short = date.strftime("%b %-d, %Y")
    extra = ('<span class="bn2-tag bn2-extra">%s</span>' % esc(it["status_extra"])
             if it.get("status_extra") else "")
    live = '<span class="bn2-tag bn2-extra">Live now</span>' if it.get("live") else ""
    body = "".join("<p>%s</p>" % esc(p) for p in (it.get("body") or [it["summary"]]))
    if it["related"]:
        related = '<div class="bn2-related">' + "".join(
            '<button type="button" class="bn2-relbtn" data-jump="%s">'
            '<span>%s · %s · %s</span>%s</button>' % (
                esc(rid),
                datetime.date.fromisoformat(by_id[rid]["date"]).strftime("%b %-d"),
                esc(by_id[rid]["status"]), esc(by_id[rid]["category"]),
                esc(by_id[rid]["headline"]))
            for rid in it["related"]) + "</div>"
    else:
        related = '<p class="bn2-none">No direct predecessor or sequel in the archive.</p>'
    original_links = list(it["links"]) + [
        {"label": "DTBrief story page", "href": it["post"].split("/")[-1], "site": False}]
    # The story-page link is same-folder; render it without target=_blank.
    original = source_links(it["links"]) + \
        '<a href="%s">DTBrief story page</a>' % esc(it["post"].split("/")[-1])
    search = esc((it["headline"] + " " + it["summary"] + " " + it["category"]).lower())
    return f'''<article class="bn2-row" id="row-{esc(it['id'])}" data-id="{esc(it['id'])}" data-cat="{esc(it['category'])}" data-status="{esc(it['status'])}" data-search="{search}">
<div class="bn2-rowhead"><div class="bn2-date"><b>{short}</b>{esc(it.get('time_label',''))}</div>
<div><div class="bn2-tags"><span class="bn2-tag bn2-{esc(it['status'])}">{esc(it['status'])}</span><span class="bn2-tag">{esc(it['category'])}</span>{extra}{live}</div>
<h3 class="bn2-headline">{esc(it['headline'])}</h3><p class="bn2-summary">{esc(it['summary'])}</p>
<div class="bn2-outcome"><b>Outcome</b>{esc(it['outcome'])}</div></div>
<button type="button" class="bn2-toggle" aria-expanded="false">Open ▾</button></div>
<div class="bn2-detail"><h3>What is still unverified</h3><div class="bn2-caveat">{esc(it['caveat'])}</div>
<h3>Original report · {esc(it['date_label'])}{' · ' + esc(it['time_label']) if it.get('time_label') else ''}</h3>{body}
<h3>Original sources</h3><div class="bn2-srcs">{original}</div>
<h3>Outcome sources</h3><div class="bn2-srcs">{source_links(it['outcome_links'])}</div>
<h3>Related stories</h3>{related}</div></article>
'''


def main():
    items = json.load(open(REGISTRY, encoding="utf-8"))["items"]
    validate(items)
    stale = stale_developing(items)
    if stale:
        print("WARNING stale Developing outcomes (>2 days): " +
              ", ".join(it["id"] for it in stale), file=sys.stderr)
    by_id = {it["id"]: it for it in items}
    counts = Counter(it["status"] for it in items)
    cat_counts = Counter(it["category"] for it in items)
    checked = max(it["outcome_checked"] for it in items)
    checked_label = datetime.date.fromisoformat(checked).strftime("%b %-d, %Y").upper()
    dates = [datetime.date.fromisoformat(it["date"]) for it in items]
    range_label = "%s – %s" % (min(dates).strftime("%b %-d").upper(),
                               max(dates).strftime("%b %-d, %Y").upper())
    top, tail = shell()
    parts = [top, '<article class="bn2-page">\n']
    parts.append(f'''<h1><span class="bn2-red">Breaking</span> archive,<br>organized.</h1>
<p class="bn2-lede">Old stories no longer read as live. Every one of the <strong>{len(items)} breaking stories</strong> now carries a dated <strong>outcome line</strong> and a <strong>status tag</strong> — Developing, Updated, or Resolved — with related stories linked and the original sources kept.</p>
<p class="bn2-checked">OUTCOMES CHECKED {checked_label} · {range_label} · NEWEST FIRST</p>
<div class="bn2-stats" role="group" aria-label="Filter by status">
<button class="bn2-stat bn2-all" type="button" data-filter-kind="status" data-filter-value="All" aria-pressed="true"><span class="bn2-n">{len(items)}</span><span class="bn2-l">stories in the archive</span></button>
<button class="bn2-stat bn2-dev" type="button" data-filter-kind="status" data-filter-value="Developing" aria-pressed="false"><span class="bn2-n">{counts['Developing']}</span><span class="bn2-l">Developing — still open</span></button>
<button class="bn2-stat bn2-upd" type="button" data-filter-kind="status" data-filter-value="Updated" aria-pressed="false"><span class="bn2-n">{counts['Updated']}</span><span class="bn2-l">Updated — moved on, not closed</span></button>
<button class="bn2-stat bn2-res" type="button" data-filter-kind="status" data-filter-value="Resolved" aria-pressed="false"><span class="bn2-n">{counts['Resolved']}</span><span class="bn2-l">Resolved — outcome settled</span></button></div>
<section class="bn2-controls" aria-label="Filters"><h2>Category</h2><div class="bn2-pills">''')
    for cat in ["All"] + CATEGORIES:
        n = len(items) if cat == "All" else cat_counts[cat]
        parts.append('<button type="button" class="bn2-pill" data-filter-kind="cat" '
                     'data-filter-value="%s" aria-pressed="%s">%s<span>%d</span></button>'
                     % (esc(cat), str(cat == "All").lower(), esc(cat), n))
    parts.append('</div><h2>Status</h2><div class="bn2-pills">')
    for status in ["All"] + STATUSES:
        n = len(items) if status == "All" else counts[status]
        parts.append('<button type="button" class="bn2-pill bn2-status-pill" data-filter-kind="status" '
                     'data-filter-value="%s" aria-pressed="%s">%s<span>%d</span></button>'
                     % (esc(status), str(status == "All").lower(), esc(status), n))
    parts.append(f'''</div><div class="bn2-searchrow">
<input id="bn2-q" type="search" placeholder="Search headlines — try Allstate, Huang, chip…" aria-label="Search headlines">
<button class="bn2-reset" id="bn2-reset" type="button">Reset filters</button></div>
<p class="bn2-showing" id="bn2-showing" aria-live="polite"></p></section>
<div id="bn2-list">''')
    month = None
    for it in items:
        key = it["date"][:7]
        if key != month:
            if month is not None:
                parts.append("</div></section>")
            month = key
            label = datetime.date.fromisoformat(it["date"]).strftime("%B %Y")
            n = sum(1 for x in items if x["date"][:7] == key)
            parts.append('<section class="bn2-month-wrap"><h2 class="bn2-month">%s'
                         '<span class="bn2-month-count">%d %s</span></h2><div class="bn2-rows">'
                         % (label, n, "story" if n == 1 else "stories"))
        parts.append(row_html(it, by_id))
    if month is not None:
        parts.append("</div></section>")
    developing = [it for it in items if it["status"] == "Developing"]
    parts.append(f'''</div>
<div class="bn2-empty" id="bn2-empty"><p><strong>No stories match those filters.</strong></p>
<button class="bn2-reset" id="bn2-empty-reset" type="button">Show all {len(items)} stories</button></div>
<div class="bn2-notes">
<section class="bn2-note"><h2>How we keep this current</h2>
<p>Any story still tagged <strong>Developing</strong> after a couple of days is flagged in the morning run for review, so its outcome line gets refreshed or its status changes. {len(developing)} {'story is' if len(developing)==1 else 'stories are'} Developing now.</p></section>
<section class="bn2-note"><h2>Corrections in this archive</h2><ul>
<li><strong>SHIFTS:</strong> Dec 7 was a Monday, not Tuesday — weekday fixed; Dec 8 still-offline confirmation added.</li>
<li><strong>UK benefits:</strong> entry dated Sunday Nov 29 described Monday Nov 30 — now labeled “updated Nov 30.”</li>
<li><strong>DoorDash:</strong> “273 million users” softened to 273.9 million email addresses in the leaked dataset.</li>
<li>Anything that could not be verified is flagged inside the story, not filled in.</li></ul></section></div>
{BAND}</article>
</div>
{PAGE_JS}
''')
    parts.append(tail)
    page = "".join(parts)
    assert "cloudflareinsights" in page
    assert page.count('class="bn2-row"') == len(items)
    assert "Past breaking news" not in page
    assert "Preview — not live" not in page
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(page)
    print("breaking/index.html written: %d items, %d bytes" % (len(items), len(page)))


if __name__ == "__main__":
    sys.exit(main())
