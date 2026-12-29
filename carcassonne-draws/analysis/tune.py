"""Tune evaluation weights by self-play (cross-entropy method).

Each candidate weight set plays one seat (rotating) against two copies of the
incumbent. Objective, competent: mean score lead over the average opponent.
Competitive: share of wins (a win shared by k players counts 1/k) plus that lead.
Draw frequency is not a target, but stronger weights do spread scores a little
more, so tuning affects the draw rate indirectly (see the sens_weights_* runs).
usage: tune.py competent|competitive generations games_per_candidate seed [fixed key=value ...]
"""
import io, subprocess, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
SPACE = {  # name: (start mean, start sd, low, high)
    "focus": (0.5, .25, .05, 2), "focusMon": (.35, .2, .05, 2), "mval": (8, 4, 0, 40), "mret": (.8, .5, 0, 4),
    "farmW": (1, .3, .2, 2), "farmGrow": (4, 3, 0, 20), "farmRisk": (.4, .25, 0, 1)}
EXTRA = {"lambda": (.6, .3, 0, 1.5), "leadMix": (.5, .3, 0, 1), "joinC": (.4, .3, 0, 2), "joinF": (.3, .3, 0, 2)}

def play(cfg, games, seed):
    r = subprocess.run([ROOT/"build/carc", "run", "/dev/null", f"games={games}", f"seed={seed}", *cfg], capture_output=True, text=True, check=True)
    d = pd.read_csv(io.StringIO(r.stdout), dtype={"seating": str})
    S = d[[f"score{s}" for s in range(3)]].to_numpy(); perm = np.array([[int(c) for c in x] for x in d.seating])
    by = np.zeros_like(S); np.put_along_axis(by, perm, S, 1)   # columns = players
    top = by == by.max(1, keepdims=True); share = top / top.sum(1, keepdims=True)
    return by, share

if __name__ == "__main__":
    kind, gens, games, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); fixed = sys.argv[5:]
    space = dict(SPACE); space.update(EXTRA if kind == "competitive" else {})
    names = list(space); mu = np.array([space[n][0] for n in names], float); sd = np.array([space[n][1] for n in names], float)
    for a in fixed:
        k, v = a.split("=");
        if k in names: mu[names.index(k)] = float(v)
    lo = np.array([space[n][2] for n in names]); hi = np.array([space[n][3] for n in names])
    base = ["all.model=random", "all.random=0", "all.noise=0"] + (["all.count=1"] if kind == "competitive" else [])
    base += [f"all.{a}" for a in fixed if a.split("=")[0] not in names]
    rng = np.random.default_rng(seed); inc = mu.copy()
    fmt = lambda v, who: [f"{who}.{n}={x:.5g}" for n, x in zip(names, v)]
    for g in range(gens):
        X = np.clip(rng.normal(mu, sd, (20, len(mu))), lo, hi); X[0] = mu; f = []
        for x in X:
            by, sh = play(base + fmt(inc, "all") + fmt(x, "p0"), games, 1000 * seed + g)
            f.append((by[:, 0] - by[:, 1:].mean(1)).mean() if kind == "competent" else 100 * sh[:, 0].mean() + (by[:, 0] - by[:, 1:].mean(1)).mean())
        e = X[np.argsort(f)[::-1][:6]]; mu = .3 * mu + .7 * e.mean(0); sd = .3 * sd + .7 * e.std(0) + .01 * np.abs(mu); inc = mu.copy()
        print(g, f"best={max(f):.2f} centre={f[0]:.2f}", " ".join(f"{n}={x:.3f}" for n, x in zip(names, mu)), flush=True)
