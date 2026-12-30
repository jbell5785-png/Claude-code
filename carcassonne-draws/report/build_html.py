#!/usr/bin/env python3
"""Builds report/report.html, a single self-contained web page, from REPORT.md, docs/RULES.md and the figures.
Needs the Python package 'markdown'."""
import base64, json, random, re
from pathlib import Path
import markdown
ROOT = Path(__file__).resolve().parents[1]; md = (ROOT / "report/REPORT.md").read_text(); rules = (ROOT / "docs/RULES.md").read_text()
S = {m: json.loads((ROOT / f"data/summary/main_{m}.json").read_text())["draw"] for m in ("random", "competent", "competitive")}
def html(t): return markdown.markdown(t, extensions=["tables", "toc"])
def local(t): return re.sub(r'<a href="\.\./[^"]*">(.*?)</a>', r"<code>\1</code>", t)      # links into the project folder become plain names
def tidy(t):
    t = re.sub(r'<p><img alt="([^"]*)" src="([^"]*)" ?/></p>', lambda m: f'<img class="fig" alt="{m[1]}" src="data:image/png;base64,{base64.b64encode((ROOT / "report" / m[2]).read_bytes()).decode()}">', local(t))
    return t.replace("<table>", '<div class="scroll"><table>').replace("</table>", "</table></div>")
body = md.split("\n", 2)[2]; body = tidy(html(body)).replace("<code>docs/RULES.md</code>", '<a href="#rules">the rules section</a>')
app = tidy(html(rules.split("\n", 2)[2]).replace("<h2 ", "<h3 ").replace("</h2>", "</h3>"))
nav = "".join(f'<a href="#{i}">{t}</a>' for i, t in re.findall(r'<h2 id="([^"]*)">(.*?)</h2>', body)) + '<a href="#rules">Rules</a>'
rnd = random.Random(4); W, H = 40, 25; tiles = ""
for m, t in (("random", "Random players"), ("competent", "Competent players"), ("competitive", "Competitive players")):
    k = round(1000 * S[m]["p"]); hit = rnd.sample(range(W * H), k)
    d = "".join(f"M{i % W * 10 + 1} {i // W * 10 + 1}h8v8h-8z" for i in hit)
    tiles += f'<figure><svg viewBox="0 0 400 250" role="img" aria-label="{k} of 1,000 squares marked"><rect width="400" height="250" fill="url(#g)"/><path d="{d}" fill="var(--hit)"/></svg><figcaption><b>{100 * S[m]["p"]:.2f}%</b> {t}</figcaption></figure>'
CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#15180f);--ink:light-dark(#1b1d16,#eceadf);--mute:light-dark(#5b5e52,#aaa999);--rule:light-dark(#dcdccf,#383c2e);--link:light-dark(#9a2f1c,#f0957f);--tile:#6f9a45;--hit:#fff}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}html{scroll-padding-top:24px}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 'Source Sans 3',system-ui,sans-serif;overflow-x:clip}
header{background:#2f4a21;color:#fff;padding:clamp(28px,5vw,64px) max(5vw,16px)}header>div,main>*{max-width:1040px;margin-inline:auto}
h1{font:600 clamp(32px,5vw,52px)/1.05 'Grenze',Georgia,serif;margin:0 0 .4em;max-width:18em;text-wrap:balance}header p{max-width:62ch;margin:0 0 1.6em}
.pics{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,230px),1fr));gap:24px}figure{margin:0}svg{display:block;width:100%;height:auto}figcaption{margin-top:8px}figcaption b{font:600 34px/1 'Grenze',Georgia,serif;display:block}
nav{display:flex;gap:22px;overflow-x:auto;white-space:nowrap;padding:14px max(5vw,16px);border-bottom:1px solid var(--rule)}nav a{flex:none;padding:8px 0}
main{padding:12px max(5vw,16px) 64px}main{max-width:calc(1040px + 2*max(5vw,16px));margin:auto}main>*{margin-inline:0}main p,main ul,main ol{max-width:70ch}h2,h3{font-family:'Grenze',Georgia,serif;font-weight:600;line-height:1.15;text-wrap:balance}h2{font-size:34px;margin:1.7em 0 .5em}h3{font-size:25px;margin:1.6em 0 .4em}
a{color:var(--link)}main a{overflow-wrap:anywhere}code{font-size:.88em;overflow-wrap:anywhere}li{margin:.35em 0}
.scroll{overflow-x:auto;margin:1.2em 0}table{border-collapse:collapse;font-variant-numeric:tabular-nums;line-height:1.4}th,td{text-align:left;vertical-align:top;padding:8px 22px 8px 0;border-bottom:1px solid var(--rule)}th{border-bottom:2px solid var(--ink)}
.fig{display:block;width:100%;max-width:860px;height:auto;background:#fff;padding:14px;margin:1.4em 0;border:1px solid var(--rule)}
@media(max-width:600px){body{font-size:16px}table{font-size:14px}th,td{padding-right:14px}}"""
page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Carcassonne draw odds</title>
<meta name="claude:search" content="Research report on how often a three-player game of standard Carcassonne ends in a draw, from 1.2 million simulated games between random, competent and competitive computer players. Charts, tables, sensitivity tests, limits and the exact rules used. Long read with a green header showing 1,000 games per player type.">
<link href="https://fonts.googleapis.com/css2?family=Grenze:wght@600&family=Source+Sans+3:ital,wght@0,400;0,700;1,400&display=swap" rel="stylesheet"><style>{CSS}</style></head><body>
<header><div><h1>{md.splitlines()[0][2:]}</h1><p>Out of 1,000 simulated games between equally good players, the white squares show how many end with first place shared.</p>
<svg width="0" height="0" style="position:absolute" aria-hidden="true"><pattern id="g" width="10" height="10" patternUnits="userSpaceOnUse"><path d="M1 1h8v8h-8z" fill="var(--tile)"/></pattern></svg>
<div class="pics">{tiles}</div></div></header><nav aria-label="Sections">{nav}</nav>
<main>{body}<h2 id="rules">Rules used, and where they come from</h2>{app}</main></body></html>"""
(ROOT / "report/report.html").write_text(page); print(len(page))
