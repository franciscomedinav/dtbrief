#!/usr/bin/env python3
"""Build learn/python-ai/index.html — Python for AI.

Dec 29, 2026 (Pepe): python-paths-organized preview made live with
the same structure/layout/elements/width — intro + "Starting
January 2027", capstone named up top, at-a-glance, clickable
7-phase map (1-2 lit), progress, overview video, seven collapsible
phases (Phase 2 open), same template per phase: You'll build first
-> time/status -> Tools -> Lesson video -> Commands (collapsed,
copy buttons, macOS/Linux + Windows labeled) -> Free resources.
Data: tools/python-ai.json (future lessons: add youtube_id there,
rerun, push both). Shell/CSS shared with tools/build-paths.py.
Honest status: no phase complete; Phases 3-7 coming.
Standalone: python3 tools/build-python-ai.py
"""
import html
import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
d = json.loads((ROOT / "tools/python-ai.json").read_text())
e = html.escape

_spec = importlib.util.spec_from_file_location(
    "build_paths", ROOT / "tools/build-paths.py")
paths_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(paths_mod)

WINDOWS_UV = ('powershell -ExecutionPolicy ByPass -c '
              '"irm https://astral.sh/uv/install.ps1 | iex"')


def command_groups(phase):
    """(label, code) groups from the lesson commands. Phase 1 splits
    the uv install by OS (Windows line verified docs.astral.sh/uv,
    Dec 29, 2026 — it was missing live); the rest is cross-platform."""
    groups = []
    for lesson in phase["lessons"]:
        cmds = lesson.get("commands") or []
        if not cmds:
            continue
        if cmds[0].startswith("curl -LsSf https://astral.sh/uv/"):
            groups.append(("Install uv — macOS / Linux", cmds[0]))
            groups.append(("Install uv — Windows (PowerShell)",
                           WINDOWS_UV))
            if len(cmds) > 1:
                groups.append(("Then, on any system",
                               "\n".join(cmds[1:])))
        else:
            groups.append(("Commands from the video",
                           "\n".join(cmds)))
    return groups


def phase_html(p):
    live = p["status"] != "coming"
    status = ('<span class="pill live">&#9679; Lesson 1 live</span>'
              if live else
              '<span class="pill soon">Coming soon</span>')
    star = (' <span class="star">&#9733; highest value</span>'
            if p.get("star") else "")
    lesson = p["lessons"][0] if p["lessons"] else None
    if lesson and lesson.get("youtube_id"):
        title = lesson["title"].replace("·", "—", 1)
        video = ('<div class="video"><iframe loading="lazy" '
                 'src="https://www.youtube-nocookie.com/embed/%s" '
                 'title="%s" allow="accelerometer; encrypted-media; '
                 'picture-in-picture" allowfullscreen></iframe></div>'
                 % (e(lesson["youtube_id"]), e(title)))
    else:
        video = ('<p class="coming">Lesson video coming as Francisco '
                 'learns this phase.</p>')
    groups = command_groups(p)
    if groups:
        blocks = "".join(
            '<p class="cmdlabel">%s</p><div class="codewrap">'
            '<pre>%s</pre><button class="copybtn" type="button">Copy'
            '</button></div>' % (e(label), e(code))
            for label, code in groups)
        cmds = ('<details class="cmds"><summary>Commands from the '
                'video <span class="chev">&#9662;</span></summary>'
                '<div class="cmdblock">%s</div></details>' % blocks)
    else:
        cmds = ('<p class="coming">Commands arrive with the lesson '
                '&mdash; nothing to copy yet.</p>')
    res = "".join(
        '<li><a href="%s" target="_blank" rel="noopener">%s</a>%s</li>'
        % (e(url), e(label),
           '<span class="rt">%s</span>' % e(note) if note else "")
        for label, url, note in p["resources"])
    return """        <details class="phase%s" id="phase-%d"%s>
          <summary><span class="pnum">%d</span><span class="phead">
            <h3>Phase %d &middot; %s%s</h3>
            <p class="build"><b>You&rsquo;ll build:</b> %s</p>
            <span class="pmeta"><span class="pill">Time: %s</span>%s</span>
          </span><span class="chev">&#9662;</span></summary>
          <div class="pbody">
            <div class="step"><h4><span class="n">1 &middot;</span> Tools</h4><p class="tools"><b>%s</b></p></div>
            <div class="step"><h4><span class="n">2 &middot;</span> Lesson video</h4>%s</div>
            <div class="step"><h4><span class="n">3 &middot;</span> Commands</h4>%s</div>
            <div class="step"><h4><span class="n">4 &middot;</span> Free resources</h4><ul class="reslist">%s</ul></div>
          </div>
        </details>""" % (
        " lit" if live else "", p["n"], " open" if p["n"] == 2 else "",
        p["n"], p["n"], e(p["name"]), star, e(p["build"]),
        e(p["time"]), status, e(" · ".join(p["tools"])), video,
        cmds, res)


def article_html():
    nodes = []
    for p in d["phases"]:
        live = p["status"] != "coming"
        nodes.append(
            '          <button type="button" class="node%s%s" '
            'data-phase="%d" aria-label="Go to Phase %d: %s">'
            '<span class="ball">%d</span>'
            '<span class="nlabel">%s%s</span>'
            '<span class="nstat">%s</span></button>'
            % (" lit" if live else "", " star" if p.get("star") else "",
               p["n"], p["n"], e(p["name"]), p["n"], e(p["name"]),
               " &#9733;" if p.get("star") else "",
               "Lesson live" if live else "Coming"))
    phases = "\n".join(phase_html(p) for p in d["phases"])
    return """      <article class="pp-page">
        <div class="pyhero">
          <p class="kicker">Learning in public</p>
          <h1>Python for AI: my 7-phase learning map</h1>
          <p class="deck">I&rsquo;m Francisco Medina. I run a daily tech publication with AI agents. Now I&rsquo;m learning the Python underneath &mdash; in public, phase by phase.</p>
          <div class="chips">
            <span class="chip jan">Starting January 2027</span>
            <span class="chip">Free resources only</span>
            <span class="chip">One build per phase</span>
            <span class="chip">No tutorial collecting</span>
          </div>
          <div class="finish">
            <span class="fl">&#127937; The finish line</span>
            <p><b>Capstone &mdash; &ldquo;Ask DTBrief&rdquo;:</b> one demo at the end of Phase 7 &mdash; RAG + agent + MCP + evaluation scores, visible. Role + data + memory + feedback. Every phase below builds one piece of it.</p>
          </div>
        </div>
        <div class="glance" aria-label="At a glance">
          <div class="fact"><b>7 phases</b><span>one build each</span></div>
          <div class="fact"><b>~6&ndash;7 weeks</b><span>total, sum of phase estimates</span></div>
          <div class="fact"><b>Free</b><span>resources only</span></div>
          <div class="fact"><b>2 lessons live</b><span>Phases 1&ndash;2 &middot; 3&ndash;7 coming</span></div>
        </div>
        <div class="maphead">
          <h2>The map</h2>
          <p>Tap a phase to jump to it &middot; &#9733; = highest value</p>
        </div>
        <div class="map" id="map" role="navigation" aria-label="Phase map">
%s
        </div>
        <div class="progress">
          <h2>My progress</h2>
          <p><b style="color:var(--pp-ink)">Phases 1&ndash;2 have lessons. Phases 3&ndash;7 coming</b> as I learn each phase. No phase is marked complete &mdash; the builds are targets I&rsquo;m working toward, in public. Your pace doesn&rsquo;t wait for mine.</p>
          <div class="bar" aria-hidden="true"><i style="width:28.6%%"></i><i class="soon" style="width:71.4%%"></i></div>
          <div class="barlabels"><span>2 of 7 phases have lessons</span><span>5 coming</span></div>
        </div>
        <div class="overview">
          <h2>Start here: the overview</h2>
          <div class="video"><iframe loading="lazy" src="https://www.youtube-nocookie.com/embed/%s" title="%s" allow="accelerometer; encrypted-media; picture-in-picture" allowfullscreen></iframe></div>
        </div>
        <div class="phaseshead">
          <h2>The seven phases</h2>
          <div class="expandbtns">
            <button type="button" id="expandAll">Expand all</button>
            <button type="button" id="collapseAll">Collapse all</button>
          </div>
        </div>
%s
        <div class="capstone">
          <span class="fl">&#127937; Finish line &middot; Capstone</span>
          <h2>&ldquo;Ask DTBrief&rdquo;</h2>
          <p>One demo: RAG + agent + MCP + evaluation scores, visible. Role + data + memory + feedback &mdash; everything the seven phases built, working together over the real DTBrief archive.</p>
        </div>
        <p class="pp-credit">Inspired by <a href="%s" target="_blank" rel="noopener">%s&rsquo;s Python-for-AI roadmap</a>. Videos use AI narration, disclosed on YouTube. Part of the <a href="../">DTBrief Learning Center</a>.</p>
        <script>(function(){
          function openPhase(n){var el=document.getElementById('phase-'+n);if(!el)return;el.open=true;el.scrollIntoView({behavior:'smooth',block:'start'});}
          document.querySelectorAll('.pp-page .node').forEach(function(b){b.addEventListener('click',function(){openPhase(b.dataset.phase);});});
          var ex=document.getElementById('expandAll'),co=document.getElementById('collapseAll');
          if(ex)ex.addEventListener('click',function(){document.querySelectorAll('details.phase').forEach(function(x){x.open=true;});});
          if(co)co.addEventListener('click',function(){document.querySelectorAll('details.phase').forEach(function(x){x.open=false;});});
          document.querySelectorAll('.copybtn').forEach(function(btn){btn.addEventListener('click',function(){
            var code=btn.parentElement.querySelector('pre').textContent;
            function done(){btn.textContent='Copied \\u2713';setTimeout(function(){btn.textContent='Copy';},1600);}
            function fallback(){var ta=document.createElement('textarea');ta.value=code;document.body.appendChild(ta);ta.select();try{document.execCommand('copy');}catch(err){}ta.remove();done();}
            if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(code).then(done,fallback);}else{fallback();}
          });});
        })();</script>
      </article>""" % (
        "\n".join(nodes), e(d["intro"]["youtube_id"]),
        e(d["intro"]["title"]), phases, e(d["credit"]["url"]),
        e(d["credit"]["name"]))


def main():
    desc = ("Python for AI &mdash; Francisco&rsquo;s 7-phase learning "
            "map, in public. Free resources only, one build per "
            "phase, no tutorial collecting.")
    schema = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "Python for AI — Learning in Public",
        "url": "https://dtbrief.com/learn/python-ai/",
        "description": html.unescape(desc),
        "author": {"@type": "Person", "name": "Francisco Medina",
                   "jobTitle": "Editor, Daily Tech Briefing",
                   "url": "https://dtbrief.com/newsroom/"},
    }
    page = paths_mod.shell_page(
        "../../", "python", paths_mod.PP_CSS,
        "Python for AI &mdash; Learning in Public | Daily Tech Briefing",
        desc,
        "Python for AI &mdash; Learning in Public | Daily Tech Briefing",
        "https://dtbrief.com/learn/python-ai/",
        "Python for AI", "Learning in public", schema, article_html(),
        ('class="pp-page"', "Starting January 2027",
         "Ask DTBrief", "The map", "My progress",
         "No phase is marked complete", "The seven phases",
         "Install uv — Windows (PowerShell)",
         "Kumud Deepali Rudraraju"))
    assert page.count('<details class="phase') == 7
    assert page.count('<details class="phase lit" id="phase-2" open>') == 1
    assert "Pepe&rsquo;s 7-phase" not in page
    out = ROOT / "learn/python-ai"
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page, encoding="utf-8")
    print("learn/python-ai/index.html written: %d bytes" % len(page))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
