"""Checks on randomness, reproducibility and the statistics code. Run: pytest tests"""
import json, subprocess, sys
from collections import Counter
from pathlib import Path
import numpy as np, pandas as pd, pytest
from scipy.stats import chi2
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "analysis"))
import stats
COUNT = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWX", [2,4,1,3,5,2,1,3,2,3,3,3,2,3,2,3,1,3,2,1,8,9,4,1]))  # 71 drawn tiles
def carc(*a, mode="run"): return subprocess.run([ROOT / "build/carc", mode, *map(str, a)], capture_output=True, text=True, check=True).stdout

def test_same_seed_same_games_for_any_thread_count():
    cfg = ROOT / "configs/main_competent.cfg"
    a = carc(cfg, "games=240", "threads=1"); assert a == carc(cfg, "games=240", "threads=4") and a != carc(cfg, "games=240", "seed=5")
    tail = carc(cfg, "games=60", "first=180").splitlines()[1:]; assert tail == a.splitlines()[181:]   # any single game can be regenerated
def test_shuffle_is_uniform():
    n = 6000; games = [json.loads(l) for l in carc("/dev/null", "all.model=random", f"games={n}", "seed=77", mode="trace").splitlines()]
    seq = [[t["tile"] for t in g["turns"]] for g in games]; assert all(Counter(s) == Counter(COUNT) for s in seq)
    for pos in (0, 1, 35, 69, 70):      # each tile type appears at each position in proportion to its count
        c = Counter(s[pos] for s in seq); x = sum((c[k] - n * v / 71) ** 2 / (n * v / 71) for k, v in COUNT.items()); assert x < chi2.ppf(.9999, 23), (pos, x)
    rep = np.mean([s[0] == s[1] for s in seq]); exp = sum(v * (v - 1) for v in COUNT.values()) / (71 * 70); assert abs(rep - exp) < 4.5 * np.sqrt(exp / n)
def test_seating_is_balanced():
    import io
    d = pd.read_csv(io.StringIO(carc("/dev/null", "all.model=random", "games=6000")), dtype={"seating": str}); assert set(d.seating.value_counts()) == {1000}
    first = d.seating.str[0].to_numpy(); assert not all(first[i] == first[i + 6] for i in range(0, 5000))
def test_scores_add_up_and_turns():
    import io
    d = pd.read_csv(io.StringIO(carc(ROOT / "configs/main_competent.cfg", "games=600")), dtype={"seating": str})
    for s in range(3): assert (d[[f"{c}{s}" for c in stats.CATS]].sum(axis=1) == d[f"score{s}"]).all()
    assert (d.turns0 + d.turns1 + d.turns2 + d.discards == 71).all() and (d.turns0 - d.turns2 <= 1).all()
def test_draw_definition():
    S = np.array([[10, 10, 5], [10, 5, 5], [7, 7, 7], [1, 2, 3], [4, 9, 9]]); assert stats.top_ties(S).tolist() == [2, 1, 3, 1, 2]; assert stats.margin(S).tolist() == [0, 5, 0, 1, 0]
def test_wilson_reference_values():
    assert np.allclose(stats.wilson(0, 10), (0, .27753), atol=1e-4); assert np.allclose(stats.wilson(15, 50), (.19104, .43751), atol=1e-3)
    from scipy.stats import binomtest
    r = binomtest(37, 1200).proportion_ci(method="wilson"); assert np.allclose(stats.wilson(37, 1200), (r.low, r.high))
def test_wilson_interval_covers_the_truth_95_percent_of_the_time():
    from scipy.stats import binom      # exact calculation, for the rates and sample sizes that occur in the study
    for p, n in ((.0551, 500000), (.0327, 500000), (.0445, 200000), (.00056, 500000), (.0011, 200000), (.0101, 200000), (.0182, 20000), (.0337, 50000)):
        sd = np.sqrt(n * p); k = np.arange(max(0, int(n * p - 8 * sd)), int(n * p + 8 * sd)); z = 1.959964
        c = (k + z * z / 2) / (n + z * z); h = z * np.sqrt(k * (1 - k / n) + z * z / 4) / (n + z * z)
        for i in (0, len(k) // 2, len(k) - 1): assert np.allclose(stats.wilson(k[i], n), (max(0, c[i] - h[i]), c[i] + h[i]), atol=1e-9)
        cover = binom.pmf(k, n, p)[(c - h <= p) & (p <= c + h)].sum(); assert .945 < cover < .956, (p, n, cover)
