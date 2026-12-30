#!/usr/bin/env python3
"""Recounts the main results directly from the raw game lists, using only the Python standard library
and none of the project's own statistics code, and compares them with data/summary."""
import csv, io, json, lzma, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; bad = 0
for m in ("random", "competent", "competitive"):
    s = json.loads((ROOT / f"data/summary/main_{m}.json").read_text()); n = two = three = one = total = sums = 0; margins = {}; seats = {}
    for r in csv.DictReader(io.TextIOWrapper(lzma.open(ROOT / f"data/raw/main_{m}.csv.xz"))):
        v = [int(r[f"score{i}"]) for i in range(3)]; best = max(v); k = v.count(best); n += 1
        one += k == 1; two += k == 2; three += k == 3; total += sum(v); seats[r["seating"]] = seats.get(r["seating"], 0) + 1
        sums += all(v[i] == sum(int(r[f"{c}{i}"]) for c in ("road", "city", "mon", "road_inc", "city_inc", "mon_inc", "farm")) for i in range(3))
        d = best - sorted(v)[1]; margins[d] = margins.get(d, 0) + 1
    ok = (n == s["games"] and two == s["draw2"]["k"] and three == s["draw3"]["k"] and one == s["unique"]["k"] and two + three == s["draw"]["k"] == margins[0] and one + two + three == n and sums == n
          and abs(total / (3 * n) - s["score_mean"]) < 1e-9 and all(margins.get(i, 0) == x for i, x in enumerate(s["margin_hist"])) and max(seats.values()) - min(seats.values()) <= 1 and len(seats) == 6)
    bad += not ok; print(f"{m}: {n:,} games, {two:,} two-way + {three:,} three-way draws, {one:,} clear winners, mean score {total/(3*n):.2f}: {'AGREES' if ok else 'DIFFERS'}")
sys.exit(bad)
