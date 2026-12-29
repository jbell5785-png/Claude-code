"""Statistics shared by the runner and the report. Input: one row per game."""
import numpy as np, pandas as pd
from scipy.stats import norm
CATS = ["road", "city", "mon", "road_inc", "city_inc", "mon_inc", "farm"]

def wilson(k, n, conf=0.95):
    z = norm.ppf(.5 + conf / 2); p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)
def prop(k, n):
    k = int(k); lo, hi = wilson(k, n); return {"k": k, "n": int(n), "p": k / n, "lo": lo, "hi": hi}
def scores(d, col="score"): return d[[f"{col}{s}" for s in range(3)]].to_numpy()
def top_ties(S):
    """How many players share the highest score, per game (1, 2 or 3)."""
    return (S == S.max(1, keepdims=True)).sum(1)
def margin(S):
    """Winner's lead over the runner-up; 0 means a draw."""
    T = np.sort(S, 1); return T[:, 2] - T[:, 1]
def two_prop(a, b):
    """Difference b-a of two proportions with 95% CI (Newcombe) and z-test p-value."""
    p1, p2 = a["p"], b["p"]; d = p2 - p1
    lo = d - np.hypot(p2 - b["lo"], a["hi"] - p1); hi = d + np.hypot(b["hi"] - p2, p1 - a["lo"])
    pp = (a["k"] + b["k"]) / (a["n"] + b["n"]); se = np.sqrt(pp * (1 - pp) * (1 / a["n"] + 1 / b["n"]))
    z = d / se if se else 0.0
    return {"diff": d, "lo": lo, "hi": hi, "z": z, "p": 2 * norm.sf(abs(z)), "ratio": p2 / p1 if p1 else np.nan}

def summarise(d):
    S = scores(d); n = len(d); t = top_ties(S); m = margin(S); srt = np.sort(S, 1)
    farm = scores(d, "farm"); inc = sum(scores(d, c) for c in ("road_inc", "city_inc", "mon_inc"))
    perm = np.array([[int(c) for c in x] for x in d.seating]); by = np.zeros_like(S); np.put_along_axis(by, perm, S, 1)
    win = S == S.max(1, keepdims=True); share = win / win.sum(1, keepdims=True)
    bwin = by == by.max(1, keepdims=True); bshare = bwin / bwin.sum(1, keepdims=True)
    cc = np.corrcoef(S.T)
    out = {"games": n, "draw": prop((t > 1).sum(), n), "draw2": prop((t == 2).sum(), n), "draw3": prop((t == 3).sum(), n), "unique": prop((t == 1).sum(), n),
           "tie_for_second_only": prop(((t == 1) & (srt[:, 0] == srt[:, 1])).sum(), n),
           "score_mean": float(S.mean()), "score_sd": float(S.std()), "score_sd_within_game": float(np.sqrt(S.var(1, ddof=1).mean())),
           "score_pct": {str(q): float(np.percentile(S, q)) for q in (5, 25, 50, 75, 95)}, "score_corr_between_players": float((cc[0, 1] + cc[0, 2] + cc[1, 2]) / 3),
           "winner_mean": float(srt[:, 2].mean()), "middle_mean": float(srt[:, 1].mean()), "last_mean": float(srt[:, 0].mean()),
           "margin_mean": float(m.mean()), "margin_median": float(np.median(m)), "margin_hist": np.bincount(m).tolist(),
           "seat_mean": S.mean(0).tolist(), "seat_sd": S.std(0).tolist(), "seat_win_share": share.mean(0).tolist(), "seat_win_share_se": (share.std(0) / np.sqrt(n)).tolist(),
           "seat_in_draw": [prop(((t > 1) & win[:, s]).sum(), n) for s in range(3)], "seat_unique_win": [prop(((t == 1) & win[:, s]).sum(), n) for s in range(3)],
           "player_mean": by.mean(0).tolist(), "player_win_share": bshare.mean(0).tolist(),
           "category_mean": {c: float(scores(d, c).mean()) for c in CATS},
           "score_hist": np.bincount(S.ravel()).tolist(), "discards_mean": float(d.discards.mean()), "games_with_discard": int((d.discards > 0).sum()),
           "supply_mean": float(scores(d, "idle").sum() / scores(d, "turns").sum()), "turns_without_meeple": float(scores(d, "zero").sum() / scores(d, "turns").sum()),
           "meeples_placed_mean": float(scores(d, "placed").mean()), "farmers_mean": float(scores(d, "farmers").mean()),
           # same games re-scored with parts of the final scoring ignored (moves unchanged)
           "rescored": {"no_farm": prop((top_ties(S - farm) > 1).sum(), n), "no_incomplete": prop((top_ties(S - inc) > 1).sum(), n), "before_final_scoring": prop((top_ties(S - farm - inc) > 1).sum(), n)}}
    return out

def summarise2(d):
    """Two-player games: the quantities published for human tournaments."""
    S = d[["score0", "score1"]].to_numpy(); n = len(S); df = S[:, 0] - S[:, 1]
    return {"games": n, "draw": prop((df == 0).sum(), n), "score_mean": float(S.mean()), "score_sd": float(S.std()), "rms_diff": float(np.sqrt((df ** 2).mean())),
            "corr": float(np.corrcoef(S.T)[0, 1]), "winner_mean": float(S.max(1).mean()), "loser_mean": float(S.min(1).mean()), "first_seat_mean": S.mean(0).tolist(), "margin_hist": np.bincount(abs(df)).tolist()}
