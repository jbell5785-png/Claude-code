"""Turn a YouTube Studio audience-retention export into scene-level notes for the next script.

Input CSV: two columns, position (0-100 % or seconds) and audience retention (%). No API credentials needed."""
from __future__ import annotations
import csv, re
import numpy as np
from .config import Production, read_json


def retention(prod: Production, path):
    tl = read_json(prod.build / "timeline.json")
    pts = []
    for row in csv.reader(open(path, encoding="utf-8-sig")):
        n = [float(m[0]) for c in row if (m := re.search(r"-?\d+(?:\.\d+)?", c))]
        if len(n) >= 2: pts.append(n[:2])
    if len(pts) < 5: raise SystemExit("Could not read a retention curve from that file")
    x, y = np.array(pts).T
    x = x / x.max() * tl["duration"]
    rows = []
    for sc in tl["scenes"]:
        a, b = sc["start"], sc["start"] + sc["frames"] / tl["fps"]
        ya, yb = np.interp([a, b], x, y); rows.append((sc["id"], sc.get("chapter") or "", a, b - a, ya, (ya - yb) / max(b - a, .1) * 60))
    med = float(np.median([r[5] for r in rows]))
    out = ["# Retention by scene", "", f"Viewers left at 30 s: {np.interp(30, x, y):.0f}%. Median loss: {med:.1f} points a minute.", "", "| Scene | Start | Length | Watching at start | Loss per minute | |", "|---|---|---|---|---|---|"]
    out += [f"| {i} {c} | {a/60:.1f} min | {d:.0f} s | {ya:.0f}% | {l:.1f} | {'**review**' if l > 1.75 * max(med, .5) else ''} |" for i, c, a, d, ya, l in rows]
    p = prod.out / "retention.md"; p.write_text("\n".join(out), encoding="utf-8"); print(p)
    return rows
