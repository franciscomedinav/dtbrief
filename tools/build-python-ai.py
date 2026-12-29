#!/usr/bin/env python3
"""Build learn/python-ai/index.html from tools/python-ai.json.
Future lessons: add youtube_id in the JSON, rerun, push both files."""
import json, math, html, pathlib, importlib.util
ROOT = pathlib.Path(__file__).resolve().parent.parent
d = json.loads((ROOT/'tools/python-ai.json').read_text())
def _strip(name, **kw):
    spec = importlib.util.spec_from_file_location(name, ROOT/'tools'/(name+'.py'))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod.strip_html('../../', indent='    ', **kw)
# Sitewide bands (Pepe, Dec 29, 2026): red Breaking above blue CES.
_bands = '\n'.join(b for b in (_strip('breaking_strip'),
                               _strip('ces_strip', variant='blue')) if b)
STRIPS = ('    <div class="strips-wrap">\n' + _bands + '\n    </div>') if _bands else '' 
e = html.escape

def embed(vid, title):
    if vid:
        return f'<div class="vid"><iframe src="https://www.youtube-nocookie.com/embed/{e(vid)}" title="{e(title)}" loading="lazy" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe></div>'
    return '<div class="vid soon"><span>Video publishing — check back shortly</span></div>'

# neural map nodes
cx, cy, R = 500, 310, 215
nodes, spokes = [], []
for i, p in enumerate(d['phases']):
    a = -math.pi/2 + i * 2*math.pi/7
    x, y = cx + R*math.cos(a), cy + R*math.sin(a)
    lit = p['status'] != 'coming'
    spokes.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.0f}" y2="{y:.0f}" class="spoke{" lit" if lit else ""}"/>')
    nodes.append(f'''<g class="node{" lit" if lit else ""}" data-phase="{p['n']}" tabindex="0" role="button" aria-label="Phase {p['n']}: {e(p['name'])}">
<circle cx="{x:.0f}" cy="{y:.0f}" r="46"/><text x="{x:.0f}" y="{y-4:.0f}" class="nn">{p['n']}</text>
<text x="{x:.0f}" y="{y+16:.0f}" class="nl">{e(p['name'].split(' ')[0])}</text>{'<text x="%0.f" y="%0.f" class="star">★</text>' % (x+34, y-34) if p.get('star') else ''}</g>''')
panels = []
for p in d['phases']:
    res = ''.join(f'<li><a href="{e(u)}" target="_blank" rel="noopener">{e(t)}</a>{(" — "+e(s)) if s else ""}</li>' for t,u,s in p['resources'])
    def cmds(l):
        return ('<h5>Commands from the video</h5><pre class="cmds">' + '\n'.join(e(c) for c in l['commands']) + '</pre>') if l.get('commands') else ''
    les = ''.join(f'<h4>{e(l["title"])}</h4>{embed(l.get("youtube_id"), l["title"])}{cmds(l)}' for l in p['lessons'])
    if not p['lessons']:
        les = '<p class="coming">Lessons coming as I learn this phase — in public, one step at a time.</p>'
    panels.append(f'''<section class="panel" id="phase-{p['n']}">
<h3>Phase {p['n']} — {e(p['name'])}{' ★ highest value' if p.get('star') else ''} <span class="time">{e(p['time'])}</span></h3>
<p class="tools">{' · '.join(e(t) for t in p['tools'])}</p>{les}
<h4>Free resources</h4><ul>{res}</ul>
<p class="build"><strong>Build:</strong> {e(p['build'])}</p></section>''')

page = f'''<!doctype html><html lang="en" data-theme="dark"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"/>
<meta name="color-scheme" content="light dark"/>
<link rel="icon" type="image/svg+xml" href="../../favicon.svg"/>
<link rel="stylesheet" href="/assets/v3.css?v=20261229-5"/>
<meta name="description" content="Python for AI — Pepe's 7-phase learning map, in public. Free resources only, one build per phase, no tutorial collecting."/>
<meta property="og:title" content="Python for AI — Learning in Public | Daily Tech Briefing"/>
<meta property="og:description" content="I run a daily publication with AI agents. Now I'm learning the Python underneath — 7 phases, free resources, learn by building."/>
<meta property="og:url" content="https://dtbrief.com/learn/python-ai/"/>
<link rel="canonical" href="https://dtbrief.com/learn/python-ai/"/>
<title>Python for AI — Learning in Public | Daily Tech Briefing</title>
<link rel="preconnect" href="https://fonts.googleapis.com"/><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>
<link href="https://fonts.googleapis.com/css2?family=Sora:wght@600;700;800&family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap" rel="stylesheet"/>
<style>
:root,:root[data-theme="dark"]{{--paper:#0A0F1E;--ink:#EDF1F8;--soft:#C7D3E8;--faint:#93A0B8;--rule:#263350;--accent:#00C2FF;--card:#101A30;--gold:#FFC24B}}
:root[data-theme="light"]{{--paper:#F5F5F7;--ink:#1D1D1F;--soft:#424245;--faint:#6E6E73;--rule:#D2D2D7;--accent:#0066CC;--card:#fff;--gold:#B7791F}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--paper);color:var(--ink);font-family:"IBM Plex Sans",system-ui,sans-serif;line-height:1.55}}
.wrap{{max-width:920px;margin:0 auto;padding:20px 18px 64px}}
.top{{display:flex;justify-content:space-between;align-items:center;font-family:"IBM Plex Mono",monospace;font-size:13px}}
.top a{{color:var(--accent);text-decoration:none}}
button.theme{{background:var(--card);color:var(--ink);border:1px solid var(--rule);border-radius:999px;padding:6px 14px;cursor:pointer;font:inherit}}
.kicker{{font-family:"IBM Plex Mono",monospace;color:var(--accent);letter-spacing:.14em;font-size:12px;text-transform:uppercase;margin-top:36px}}
h1{{font-family:Sora,sans-serif;font-size:clamp(30px,6vw,48px);line-height:1.1;margin:8px 0}}
.deck{{color:var(--soft);font-size:18px;max-width:680px}}
.rules{{display:flex;gap:10px;flex-wrap:wrap;margin:18px 0}}
.rules span{{border:1px solid var(--rule);background:var(--card);border-radius:999px;padding:6px 14px;font-size:14px}}
svg.map{{width:100%;height:auto;display:block}}
.spoke{{stroke:var(--rule);stroke-width:2}}.spoke.lit{{stroke:var(--accent);opacity:.7}}
.node circle{{fill:var(--card);stroke:var(--rule);stroke-width:2;cursor:pointer}}
.node.lit circle{{stroke:var(--accent);filter:drop-shadow(0 0 10px rgba(0,194,255,.45))}}
.node:hover circle,.node:focus circle{{stroke:var(--accent)}}
.nn{{fill:var(--ink);font-family:Sora,sans-serif;font-weight:800;font-size:22px;text-anchor:middle}}
.nl{{fill:var(--faint);font-size:13px;text-anchor:middle}}
.star{{fill:var(--gold);font-size:20px}}
.center circle{{fill:var(--accent)}}.center text{{fill:#04121F;font-family:Sora,sans-serif;font-weight:800;text-anchor:middle}}
.panel{{background:var(--card);border:1px solid var(--rule);border-radius:16px;padding:20px;margin:18px 0;scroll-margin-top:16px}}
.panel h3{{font-family:Sora,sans-serif;margin:0 0 6px}}.time{{color:var(--faint);font-size:14px;font-weight:400}}
.tools{{font-family:"IBM Plex Mono",monospace;color:var(--accent);font-size:14px}}
.vid{{position:relative;aspect-ratio:16/9;background:#000;border-radius:12px;overflow:hidden;margin:12px 0}}
.vid iframe{{position:absolute;inset:0;width:100%;height:100%;border:0}}
.vid.soon{{display:flex;align-items:center;justify-content:center;color:var(--faint);background:var(--paper);border:1px dashed var(--rule)}}
a{{color:var(--accent)}}.coming{{color:var(--faint)}}.build{{border-left:3px solid var(--accent);padding-left:12px}}
.cmds{{background:var(--paper);border:1px solid var(--rule);border-radius:12px;padding:14px 16px;overflow-x:auto;font-family:"IBM Plex Mono",monospace;font-size:14px;line-height:1.7;white-space:pre}}
.cap{{border-color:var(--gold)}}footer{{color:var(--faint);font-size:14px;margin-top:36px}}
</style></head><body><div class="wrap">
<div class="top"><a href="../../">← Daily Tech Briefing</a><a href="../">Learning Center</a><button class="theme" id="themeBtn" type="button">Light</button></div>
{STRIPS}
<p class="kicker">Learning in public · January 2027</p>
<h1>Python for AI: my 7-phase learning map</h1>
<p class="deck">I run a daily tech publication with AI agents. Now I'm learning the Python underneath — in public, phase by phase. Tap a node on the map.</p>
<div class="rules"><span>Free resources only</span><span>One build per phase</span><span>No tutorial collecting</span></div>
<h2>The map</h2>
{embed(d['intro'].get('youtube_id'), d['intro']['title'])}
<svg class="map" viewBox="0 0 1000 620" role="img" aria-label="Neural map of 7 learning phases">
{''.join(spokes)}
<g class="center"><circle cx="{cx}" cy="{cy}" r="72"/><text x="{cx}" y="{cy-6}" font-size="21">Python</text><text x="{cx}" y="{cy+20}" font-size="21">for AI</text></g>
{''.join(nodes)}</svg>
{''.join(panels)}
<section class="panel cap"><h3>Capstone — {e(d['capstone']['name'])}</h3><p>{e(d['capstone']['desc'])}</p></section>
<footer><p>Inspired by <a href="{e(d['credit']['url'])}" target="_blank" rel="noopener">{e(d['credit']['name'])}</a>'s Python-for-AI roadmap. Videos use AI narration, disclosed on YouTube. Part of the <a href="../">DTBrief Learning Center</a>.</p></footer>
</div><script>
document.querySelectorAll('.node').forEach(function(n){{function go(){{document.getElementById('phase-'+n.dataset.phase).scrollIntoView({{behavior:'smooth'}})}}
n.addEventListener('click',go);n.addEventListener('keydown',function(ev){{if(ev.key==='Enter'||ev.key===' '){{ev.preventDefault();go()}}}})}});
var b=document.getElementById('themeBtn');b.addEventListener('click',function(){{var h=document.documentElement;
var t=h.dataset.theme==='dark'?'light':'dark';h.dataset.theme=t;b.textContent=t==='dark'?'Light':'Dark'}});
</script></body></html>'''
out = ROOT/'learn/python-ai'; out.mkdir(parents=True, exist_ok=True)
(out/'index.html').write_text(page)
print('wrote', out/'index.html', len(page))
