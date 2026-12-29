#!/usr/bin/env python3
"""Runs the experiments defined in configs/*.cfg and stores their results.

  python3 run_experiments.py main                 the three principal experiments
  python3 run_experiments.py sensitivity          all sensitivity experiments
  python3 run_experiments.py twoplayer            two-player runs for the comparison with human data
  python3 run_experiments.py strength             head-to-head comparisons of the models
  python3 run_experiments.py NAME [NAME ...]      individual experiments
Existing results are kept; add --force to recompute. Every experiment is fully
determined by its .cfg file (which includes the master seed).
"""
import hashlib, io, json, lzma, subprocess, sys, time
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).parent / "analysis"))
from stats import summarise, summarise2
ROOT = Path(__file__).resolve().parent
RAW, SUM = ROOT / "data/raw", ROOT / "data/summary"

def run(cfg, force=False):
    name = cfg.stem; out = SUM / f"{name}.json"
    if out.exists() and not force: print("have", name); return
    t = time.time()
    exe = ROOT / ("build/carc2" if name.startswith("two_") else "build/carc"); exe_hash = hashlib.sha256(exe.read_bytes()).hexdigest()
    h = hashlib.sha256()          # fingerprint of the complete game-by-game output, for reproducibility checks
    p = subprocess.Popen([ROOT / ("build/carc2" if name.startswith("two_") else "build/carc"), "run", cfg], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    if name.startswith("main_"):
        RAW.mkdir(parents=True, exist_ok=True); tmp = RAW / f"{name}.csv.xz.part"
        with lzma.open(tmp, "wb", preset=2) as f:
            while b := p.stdout.read(1 << 20): f.write(b); h.update(b)
        if p.wait(): sys.exit(f"{name} failed")
        tmp.rename(RAW / f"{name}.csv.xz"); d = pd.read_csv(RAW / f"{name}.csv.xz", dtype={"seating": str})
    else:
        b = p.stdout.read(); h.update(b); d = pd.read_csv(io.BytesIO(b), dtype={"seating": str})
        if p.wait(): sys.exit(f"{name} failed")
    settings = [l.strip() for l in cfg.read_text().splitlines() if l.strip()]
    want = int(next(l for l in settings if l.startswith("games")).split("=")[1]); assert len(d) == want, (len(d), want)
    SUM.mkdir(parents=True, exist_ok=True)
    s = {"name": name, "settings": settings, "seconds": round(time.time() - t), "program_sha256": exe_hash, "output_sha256": h.hexdigest(), **(summarise2 if name.startswith("two_") else summarise)(d)}
    out.write_text(json.dumps(s, indent=1)); print(f"{name}: draw {100*s['draw']['p']:.3f}% in {s['seconds']}s", flush=True)

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--force"]; force = "--force" in sys.argv
    allc = sorted((ROOT / "configs").glob("*.cfg"))
    for a in args:
        sel = [c for c in allc if (a == "main" and c.stem.startswith("main_")) or (a == "sensitivity" and c.stem.startswith("sens_")) or (a == "twoplayer" and c.stem.startswith("two_")) or (a == "strength" and c.stem.startswith("strength_")) or c.stem == a]
        if not sel: sys.exit(f"no experiment {a}")
        for c in sel: run(c, force)
