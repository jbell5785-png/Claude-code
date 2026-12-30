"""Turns the stored results into data/results.json, data/tables.md and report/figures/*.png."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import chi2, chi2_contingency
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from stats import *
ROOT = Path(__file__).resolve().parents[1]; FIG = ROOT / "report/figures"; FIG.mkdir(parents=True, exist_ok=True)
SUMM = {p.stem: json.loads(p.read_text()) for p in sorted((ROOT / "data/summary").glob("*.json"))}
MODELS = [m for m in ("random", "competent", "competitive") if f"main_{m}" in SUMM]; NAME = {"random": "Random", "competent": "Competent", "competitive": "Competitive"}
COL = dict(zip(("random", "competent", "competitive"), ("#257de0", "#f47230", "#00b894"))); INK, MUTE, GRID = "#191919", "#666666", "#e4e4e4"
# Published human two-player tournament statistics (sources in report/REPORT.md)
HUMAN2 = {"ties": 53, "games": 2278, "sd": (16.4, 17.1), "rms": (20.0, 21.2), "corr": (.21, .23), "mean": (91.3, 92.0)}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#b5b5b5", "axes.labelcolor": MUTE, "xtick.color": MUTE, "ytick.color": MUTE, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left", "axes.titlesize": 11, "axes.titlecolor": INK, "savefig.dpi": 200, "savefig.bbox": "tight", "axes.axisbelow": True})
def save(f, n): f.savefig(FIG / f"{n}.png", facecolor="white"); plt.close(f)
def head(f, t, sub, y=None, x=.01):
    f.tight_layout(); H = f.get_figheight(); f.text(x, 1 + .36 / H, t, ha="left", va="bottom", fontsize=13, fontweight="bold"); f.text(x, 1 + .30 / H, sub, ha="left", va="top", fontsize=9.5, color=MUTE)
pc = lambda x, d=2: f"{100*x:.{d}f}%"

def deep(model):
    """Analyses that need the game-level data."""
    d = pd.read_csv(ROOT / f"data/raw/main_{model}.csv.xz", dtype={"seating": str}); S = scores(d); n = len(d); t = top_ties(S) > 1; m = margin(S); r = {}
    farm = scores(d, "farm"); inc = sum(scores(d, c) for c in ("road_inc", "city_inc", "mon_inc")); pre = S - farm - inc
    # how the final scoring reshuffles ties
    tp = top_ties(pre) > 1; r["tie_before_final"] = prop(tp.sum(), n); r["tie_before_survives"] = prop((tp & t).sum(), tp.sum()); r["draws_created_by_final_scoring"] = prop((t & ~tp).sum(), t.sum())
    gap = margin(pre); r["draw_by_gap_before_final"] = []
    for lo, hi in ((0, 0), (1, 5), (6, 10), (11, 15), (16, 20), (21, 30), (31, 200)):
        k = (gap >= lo) & (gap <= hi); r["draw_by_gap_before_final"].append({"gap": f"{lo}" if lo == hi else f"{lo}-{hi}" if hi < 200 else f"{lo}+", **prop((t & k).sum(), max(1, k.sum()))})
    def quint(x, name):
        q = pd.qcut(pd.Series(x).rank(method="first"), 5, labels=False).to_numpy()
        r[name] = [{"low": float(x[q == i].min()), "high": float(x[q == i].max()), "spread": float(np.sqrt(S[q == i].var(1, ddof=1).mean())), **prop((t & (q == i)).sum(), (q == i).sum())} for i in range(5)]
    quint(scores(d, "zero").sum(1), "draw_by_turns_without_meeple"); quint(farm.max(1) - farm.min(1), "draw_by_farm_gap"); quint(inc.max(1) - inc.min(1), "draw_by_incomplete_gap"); quint(S.sum(1), "draw_by_total_score")
    # does a nearly even share of farm points go with draws?
    # approximations that ignore everything but the score distributions
    rng = np.random.default_rng(1); ind = np.column_stack([rng.permutation(S[:, s]) for s in range(3)]); r["draw_if_scores_independent"] = prop((top_ties(ind) > 1).sum(), n)
    w = np.sqrt(S.var(1, ddof=1).mean()); r["spread"] = float(w); r["normal_theory"] = float(3 / (4 * np.sqrt(np.pi)) / w)
    h = np.bincount(m, minlength=12) / n; r["margin_smoothness"] = {"P0": h[0], "half_mean_P1_P2": (h[1] + h[2]) / 4, "half_mean_P1_to_P4": h[1:5].sum() / 8}
    # seat effects
    win = S == S.max(1, keepdims=True); share = win / win.sum(1, keepdims=True); e = share.sum(0); r["seat_share"] = share.mean(0).tolist(); r["seat_ci"] = (1.96 * share.std(0) / np.sqrt(n)).tolist()
    v = share.var(0).mean() * 1.5; r["seat_chi2_p"] = float(chi2.sf(((e - n / 3) ** 2).sum() / (n * v), 2))
    r["draw_by_seating"] = [prop(t[d.seating == s].sum(), (d.seating == s).sum()) for s in sorted(d.seating.unique())]
    tab = np.array([[x["k"], x["n"] - x["k"]] for x in r["draw_by_seating"]]); r["draw_by_seating_p"] = float(chi2_contingency(tab)[1])
    b = t[: n // 100 * 100].reshape(-1, 100).sum(1); r["overdispersion"] = float(b.var(ddof=1) / (100 * t.mean() * (1 - t.mean())))
    r["draw_pairs"] = [int((t & win[:, a] & win[:, b_] & (win.sum(1) == 2)).sum()) for a, b_ in ((0, 1), (0, 2), (1, 2))]
    par = S % 2; r["even_score_share"] = float(1 - par.mean()); r["skew_kurt"] = [float(pd.Series(S.ravel()).skew()), float(pd.Series(S.ravel()).kurt())]
    return r

def main():
    res = {"models": {}, "comparisons": {}, "human": {}}
    for m in MODELS: res["models"][m] = {**{k: v for k, v in SUMM[f"main_{m}"].items() if not k.endswith("hist")}, "deep": deep(m)}
    for a, b in (("random", "competent"), ("competent", "competitive"), ("random", "competitive")):
        if a in MODELS and b in MODELS: res["comparisons"][f"{a}->{b}"] = {k: two_prop(SUMM[f"main_{a}"][k], SUMM[f"main_{b}"][k]) for k in ("draw", "draw2", "draw3")}
    base = {"sens_noise": "main_competent", "sens_weights": "main_competent", "sens_farm_": "main_competent", "sens_nofarmrule_random": "main_random", "sens_nofarmrule_competent": "main_competent", "sens_static_base": "main_competitive", "sens_static": "sens_static_base", "sens_lookahead": "sens_static_selfish", "sens_nofarmrule_static": "sens_static_base",
            "sens_endgame": "sens_static_base", "sens_mixed": "main_competent", "sens_random": "main_random", "sens_rule": "main_competent"}
    res["sensitivity"] = {}
    for n, s in SUMM.items():
        if not n.startswith("sens_"): continue
        b = next((v for k, v in base.items() if n.startswith(k)), None)
        res["sensitivity"][n] = {"draw": s["draw"], "draw3": s["draw3"], "mean": s["score_mean"], "spread": s["score_sd_within_game"], "baseline": b, "vs": two_prop(SUMM[b]["draw"], s["draw"]) if b in SUMM else None, "note": s["settings"][0][2:],
                                 "turns_without_meeple": s["turns_without_meeple"], "win_share": s["player_win_share"], "farm": s["category_mean"]["farm"]}
    ps = sorted((v["vs"]["p"], k) for k, v in res["sensitivity"].items() if v["vs"]); run = 0   # Holm correction over all sensitivity comparisons
    for i, (p, k) in enumerate(ps): run = max(run, min(1, p * (len(ps) - i))); res["sensitivity"][k]["p_holm"] = run
    res["strength"] = {k: {"note": v["settings"][0][2:], "games": v["games"], "win_share": v["player_win_share"], "mean": v["player_mean"]} for k, v in SUMM.items() if k.startswith("strength_")}
    hum = prop(HUMAN2["ties"], HUMAN2["games"]); res["human"]["two_player_ties"] = hum; res["human"]["models"] = {k: {x: y for x, y in v.items() if x != "margin_hist"} for k, v in SUMM.items() if k.startswith("two_")}
    res["human"]["scaled"] = {}
    for m in ("competent", "competitive"):
        if f"two_{m}" in SUMM and m in MODELS:   # human 2-player rate x (model's 3-player rate / model's 2-player rate)
            r = SUMM[f"main_{m}"]["draw"]["p"] / SUMM[f"two_{m}"]["draw"]["p"]; res["human"]["scaled"][m] = {"ratio": r, "est": r * hum["p"], "lo": r * hum["lo"], "hi": r * hum["hi"]}
    (ROOT / "data/results.json").write_text(json.dumps(res, indent=1)); tables(res); figures(res)

def tables(res):
    o = ["<!-- generated by analysis/analyse.py -->\n", "| | " + " | ".join(NAME[m] for m in MODELS) + " |", "|---|" + "---|" * len(MODELS)]
    M = [SUMM[f"main_{m}"] for m in MODELS]; row = lambda l, f: o.append(f"| {l} | " + " | ".join(f(x) for x in M) + " |"); ci = lambda x, d=2: f"{100*x['p']:.{d}f}% ({100*x['lo']:.{d}f}–{100*x['hi']:.{d}f})"
    row("Games", lambda x: f"{x['games']:,}"); row("Draw", lambda x: ci(x["draw"])); row("Two-way draw", lambda x: ci(x["draw2"])); row("Three-way draw", lambda x: ci(x["draw3"], 3)); row("Unique winner", lambda x: ci(x["unique"]))
    row("Three-way share of draws", lambda x: pc(x["draw3"]["k"] / x["draw"]["k"], 1)); row("Tie for second only (not a draw)", lambda x: ci(x["tie_for_second_only"]))
    row("Mean score (SD)", lambda x: f"{x['score_mean']:.1f} ({x['score_sd']:.1f})"); row("Score 5th–95th percentile", lambda x: f"{x['score_pct']['5']:.0f}–{x['score_pct']['95']:.0f}"); row("Winner / middle / last", lambda x: f"{x['winner_mean']:.1f} / {x['middle_mean']:.1f} / {x['last_mean']:.1f}")
    row("Spread within a game (SD)", lambda x: f"{x['score_sd_within_game']:.1f}"); row("Winning margin mean / median", lambda x: f"{x['margin_mean']:.1f} / {x['margin_median']:.0f}"); row("Correlation between players' scores", lambda x: f"{x['score_corr_between_players']:+.2f}")
    row("Mean score by seat", lambda x: " / ".join(f"{v:.1f}" for v in x["seat_mean"])); row("Win share by seat", lambda x: " / ".join(pc(v, 1) for v in x["seat_win_share"])); row("Farm points per player", lambda x: f"{x['category_mean']['farm']:.1f}")
    row("Unfinished-feature points per player", lambda x: f"{sum(x['category_mean'][c] for c in ('road_inc','city_inc','mon_inc')):.1f}"); row("Turns with no meeple available", lambda x: pc(x["turns_without_meeple"], 1)); row("Meeples placed / of which farmers", lambda x: f"{x['meeples_placed_mean']:.1f} / {x['farmers_mean']:.1f}")
    o += ["", "| Experiment | Games | Draw % (95% CI) | Change vs baseline, points | Holm p | Spread | Mean score |", "|---|---|---|---|---|---|---|"]
    for k, s in res["sensitivity"].items():
        v = s["vs"]; o.append(f"| {s['note']} (`{k}`) | {s['draw']['n']:,} | {ci(s['draw'])} | " + (f"{100*v['diff']:+.2f} ({100*v['lo']:+.2f} to {100*v['hi']:+.2f}) vs {s['baseline']} | {s['p_holm']:.1g}" if v else "– | –") + f" | {s['spread']:.1f} | {s['mean']:.1f} |")
    (ROOT / "data/tables.md").write_text("\n".join(o) + "\n")

SHORT = {"main_random": "Random (main result)", "main_competent": "Competent (main result)", "main_competitive": "Competitive (main result)", "sens_random_joint": "Random: placement+meeple drawn jointly", "sens_random_meeple30": "Random: meeple 30% of the time", "sens_random_meeple100": "Random: meeple whenever possible",
 "sens_noise_0": "Judgement error 0 (precise)", "sens_noise_0.5": "Judgement error 0.5", "sens_noise_2": "Judgement error 2", "sens_noise_4": "Judgement error 4", "sens_noise_8": "Judgement error 8", "sens_noise_16": "Judgement error 16 (erratic)",
 "sens_weights_untuned": "Untuned weights", "sens_weights_spender": "Spends meeples freely", "sens_weights_hoarder": "Hoards meeples", "sens_weights_optimist": "Over-optimistic about finishing",
 "sens_farm_never": "Nobody farms", "sens_farm_shy": "Farmer-shy", "sens_farm_eager": "Farmer-eager", "sens_static_base": "No lookahead (base)", "sens_static_selfish": "Ignores opponents", "sens_static_hostile": "Strongly hostile", "sens_static_nocontest": "Never plans takeovers",
 "sens_static_citycontest": "Chases city takeovers", "sens_static_leader": "Targets the leader only", "sens_endgame_tie_split": "Plays end for the win; tie = half", "sens_endgame_tie_aswin": "Plays end for the win; tie = win", "sens_endgame_tie_worthless": "Plays end for the win; tie = loss",
 "sens_mixed_mild": "One slightly better player", "sens_mixed_moderate": "One better player", "sens_mixed_steps": "Three moderately different levels", "sens_mixed_strong1": "One much stronger player", "sens_mixed_weak1": "One complete beginner", "sens_mixed_ladder": "Three very different levels", "sens_lookahead_selfish": "Lookahead, but ignores opponents", "sens_nofarmrule_random": "No-farm rule: Random", "sens_nofarmrule_competent": "No-farm rule: Competent", "sens_nofarmrule_static": "No-farm rule: Competitive*",
 "sens_rule_smallcity2": "Small city = 2 points: Competent", "sens_rule_meeples4": "Only 4 meeples: Competent"}
GROUPS = [("Random play", ["main_random", "sens_random_joint", "sens_random_meeple30", "sens_random_meeple100"], "random"), ("Competent play: skill", ["main_competent"] + [f"sens_noise_{v}" for v in ("0", "0.5", "2", "4", "8", "16")], "competent"), ("Competent play: habits", ["sens_weights_untuned", "sens_weights_spender", "sens_weights_hoarder", "sens_weights_optimist"], "competent"), ("Competent play: farmers", ["sens_farm_never", "sens_farm_shy", "sens_farm_eager"], "competent"),
 ("Unequal tables", ["sens_mixed_mild", "sens_mixed_moderate", "sens_mixed_steps", "sens_mixed_weak1", "sens_mixed_strong1", "sens_mixed_ladder"], "competent"), ("Competitive play", ["main_competitive", "sens_static_base", "sens_static_selfish", "sens_lookahead_selfish", "sens_static_hostile", "sens_static_leader", "sens_static_nocontest", "sens_static_citycontest", "sens_endgame_tie_split", "sens_endgame_tie_aswin", "sens_endgame_tie_worthless"], "competitive"),
 ("Changed rules (not the standard game)", ["sens_nofarmrule_random", "sens_nofarmrule_competent", "sens_nofarmrule_static", "sens_rule_smallcity2", "sens_rule_meeples4"], None)]

def figures(res):
    M = [(m, SUMM[f"main_{m}"]) for m in MODELS]
    f, ax = plt.subplots(figsize=(7.2, 2.4)); y = np.arange(len(M))[::-1]
    for yi, (m, s) in zip(y, M):
        d = s["draw"]; ax.barh(yi, 100 * d["p"], height=.5, color=COL[m]); ax.errorbar(100 * d["p"], yi, xerr=[[100 * (d["p"] - d["lo"])], [100 * (d["hi"] - d["p"])]], color=INK, lw=1.3, capsize=3)
        ax.text(100 * d["hi"] + .1, yi, f"{100*d['p']:.2f}%   (95% CI {100*d['lo']:.2f}–{100*d['hi']:.2f})", va="center", fontsize=9.5)
    ax.set_yticks(y, [f"{NAME[m]}\n{s['games']:,} games" for m, s in M], color=INK); ax.set_xlim(0, 8.2); ax.set_xlabel("Games ending with first place shared, %"); ax.grid(axis="x", color=GRID, lw=.7); head(f, "How often a three-player game ends in a draw", "Simulated draw probability by player model; bars show sampling error only, not modelling error"); save(f, "fig1_draw_probability")
    f, ax = plt.subplots(1, 2, figsize=(7.2, 2.3), sharey=True)
    for a, k, t in ((ax[0], "draw2", "Two players share first place"), (ax[1], "draw3", "All three share first place")):
        for yi, (m, s) in zip(y, M):
            d = s[k]; a.barh(yi, 100 * d["p"], height=.5, color=COL[m]); a.errorbar(100 * d["p"], yi, xerr=[[100 * (d["p"] - d["lo"])], [100 * (d["hi"] - d["p"])]], color=INK, lw=1.2, capsize=3); a.text(100 * d["hi"] * 1.03, yi, f" {100*d['p']:.{2 if k=='draw2' else 3}f}%", va="center", fontsize=9.5)
        a.set_title(t); a.set_xlim(0, 1.35 * max(100 * s[k]["hi"] for _, s in M)); a.grid(axis="x", color=GRID, lw=.7); a.set_xlabel("% of games")
    ax[0].set_yticks(y, [NAME[m] for m, _ in M], color=INK); head(f, "Two-way and three-way draws", f"Different scales: three-way ties are {min(s['draw2']['p'] / s['draw3']['p'] for _, s in M):.0f} to {max(s['draw2']['p'] / s['draw3']['p'] for _, s in M):.0f} times rarer than two-way ties", 1.02); save(f, "fig2_two_vs_three_way")
    f, ax = plt.subplots(figsize=(7.2, 3.2))
    for m, s in M:
        h = np.array(s["score_hist"], float); h *= 100 / h.sum(); ax.plot(h, color=COL[m], lw=2, label=NAME[m]); ax.fill_between(range(len(h)), h, color=COL[m], alpha=.1, lw=0)
    ax.set_xlim(0, 150); ax.set_ylim(0); ax.legend(frameon=False); ax.grid(axis="y", color=GRID, lw=.7); ax.set_xlabel("Final score of a player"); ax.set_ylabel("% of players"); head(f, "Final scores", "Random players finish far lower and closer together, so exact ties are more likely", .97); save(f, "fig3_score_distributions")
    f, ax = plt.subplots(1, len(M), figsize=(9, 2.7), sharey=True)
    for a, (m, s) in zip(np.atleast_1d(ax), M):
        h = 100 * np.array(s["margin_hist"][:61]) / s["games"]; a.bar(range(1, len(h)), h[1:], width=.8, color=COL[m]); a.bar(0, h[0], width=.8, color=INK); a.annotate(f"draw {100*s['draw']['p']:.2f}%", (0, h[0]), (26, 7.5), fontsize=9, arrowprops=dict(arrowstyle="-", color=MUTE, lw=.8)); a.set_title(f"{NAME[m]} (median {s['margin_median']:.0f})"); a.set_xlabel("Winner's lead, points"); a.grid(axis="y", color=GRID, lw=.7); a.set_xlim(-1.5, 60)
    np.atleast_1d(ax)[0].set_ylabel("% of games"); head(f, "Winning margins", "Black bar: no lead at all, i.e. a draw. It is about half a one-point win because a one-point gap can fall either way", 1.03); save(f, "fig4_winning_margins")
    parts = [("Finished roads", ["road"]), ("Finished cities", ["city"]), ("Finished monasteries", ["mon"]), ("Unfinished features", ["road_inc", "city_inc", "mon_inc"]), ("Fields (farmers)", ["farm"])]; pal = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
    f, ax = plt.subplots(figsize=(8, 2.6)); left = np.zeros(len(M))
    for (l, cs), c in zip(parts, pal):
        v = np.array([sum(s["category_mean"][x] for x in cs) for _, s in M]); ax.barh(y, v, left=left, height=.5, color=c, label=l, edgecolor="white", lw=2)
        for yi, x0, w in zip(y, left, v):
            if w > 4: ax.text(x0 + w / 2, yi, f"{w:.0f}", ha="center", va="center", fontsize=9, color=INK)
        left += v
    for yi, x in zip(y, left): ax.text(x + 1, yi, f"{x:.1f}", va="center", fontsize=9.5, fontweight="bold")
    ax.set_yticks(y, [NAME[m] for m, _ in M], color=INK); ax.set_xlabel("Average points per player"); ax.legend(frameon=False, ncol=5, fontsize=8, loc="upper left", bbox_to_anchor=(-.02, -.25), handlelength=1, columnspacing=1.2); head(f, "Where the points come from", "The three models play recognisably different games"); save(f, "fig5_points_by_source")
    rows = []
    for g, ks, c in GROUPS: rows.append((g, None, None)); rows += [(None, k, c) for k in ks if k in SUMM]
    f, ax = plt.subplots(figsize=(8, .245 * len(rows) + .6)); Y = -np.arange(len(rows))
    for yi, (g, k, c) in zip(Y, rows):
        if g: ax.text(-.02, yi, g, transform=ax.get_yaxis_transform(), ha="right", va="center", fontweight="bold", fontsize=9); continue
        d = SUMM[k]["draw"]; col = COL[c] if c else MUTE; main_ = k.startswith("main_"); ax.errorbar(100 * d["p"], yi, xerr=[[100 * (d["p"] - d["lo"])], [100 * (d["hi"] - d["p"])]], fmt="D" if main_ else "o", ms=8 if main_ else 6.5, color=col, lw=1.6)
        ax.text(-.02, yi, SHORT.get(k, k), transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=8.8, color=INK if main_ else MUTE); ax.text(1.01, yi, f"{100*d['p']:.2f}", transform=ax.get_yaxis_transform(), va="center", fontsize=8.8)
    ax.set_yticks([]); ax.set_ylim(Y[-1] - .7, .7); ax.set_xlim(0); ax.grid(axis="x", color=GRID, lw=.7); ax.spines["left"].set_visible(False); ax.set_xlabel("Draw probability, % (with 95% CI)"); head(f, "What changes the answer, and what does not", "Diamonds: main results. Judgement errors are in points. *Competitive without lookahead", x=-.32); save(f, "fig6_sensitivity")
    f, ax = plt.subplots(figsize=(7.2, 3.8)); xs = np.linspace(5, 27, 200); ax.plot(xs, 100 * 3 / (4 * np.sqrt(np.pi)) / xs, color=MUTE, lw=1.5, ls="--", label="Theory: bell-shaped scores, evenly matched players"); done = set()
    for g, ks, c in GROUPS:
        for k in ks:
            if k not in SUMM or k in done: continue
            done.add(k); s = SUMM[k]; mix = "mixed" in k; lab = "Changed rules" if c is None else "Unequal skill" if mix else NAME[c]; ax.scatter(s["score_sd_within_game"], 100 * s["draw"]["p"], s=110 if k.startswith("main_") else 42, marker="D" if k.startswith("main_") else "s" if mix else "^" if c is None else "o", color=INK if mix else MUTE if c is None else COL[c], edgecolor="white", lw=1.2, label=lab if lab not in ax.get_legend_handles_labels()[1] else None, zorder=3)
    ax.set_ylim(0); ax.legend(frameon=False, fontsize=8.8); ax.grid(color=GRID, lw=.7); ax.set_xlabel("Typical spread between players' scores in one game (standard deviation, points)"); ax.set_ylabel("Draw probability, %"); head(f, "Closer scores mean more draws", "Each marker is one experiment (large diamonds: main results). The wider the scores spread, the rarer the draw", .96); save(f, "fig7_draws_vs_spread")
    f, ax = plt.subplots(1, 2, figsize=(8, 2.8)); w = .26
    for i, (m, s) in enumerate(M):
        q = np.arange(3) + (i - 1) * w; ax[0].bar(q, 100 * np.array(s["seat_win_share"]), width=w * .9, color=COL[m], label=NAME[m]); ax[1].bar(q, s["seat_mean"], width=w * .9, color=COL[m])
    ax[0].axhline(100 / 3, color=INK, lw=1, ls=":"); ax[0].set_title("Share of wins, % (dotted: equal)"); ax[1].set_title("Average score")
    for a in ax: a.set_xticks(range(3), ["Moves 1st", "Moves 2nd", "Moves 3rd"], color=INK); a.grid(axis="y", color=GRID, lw=.7)
    f.legend(*ax[0].get_legend_handles_labels(), frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(.5, -.12)); head(f, "Turn order", "The third player gets one turn fewer (23 instead of 24). Shared wins are split between the winners", 1.02); save(f, "fig8_turn_order")
    two = [("two_random", "Random", COL["random"]), ("two_competent", "Competent", COL["competent"]), ("two_competitive", "Competitive", COL["competitive"])]; two = [t for t in two if t[0] in SUMM]
    f, ax = plt.subplots(1, 3, figsize=(9, 2.3), sharey=True); yy = np.arange(len(two) + 1)[::-1]; hu = res["human"]["two_player_ties"]
    for a, key, t, hr in ((ax[0], None, "Ties, % (95% CI)", None), (ax[1], "score_sd", "Spread of scores (SD)", HUMAN2["sd"]), (ax[2], "rms_diff", "Score gap (root mean square)", HUMAN2["rms"])):
        if key is None: a.errorbar(100 * hu["p"], yy[0], xerr=[[100 * (hu["p"] - hu["lo"])], [100 * (hu["hi"] - hu["p"])]], fmt="D", ms=8, color=INK); a.axvspan(100 * hu["lo"], 100 * hu["hi"], color="#efefef", zorder=0)
        else: a.plot(hr, [yy[0]] * 2, color=INK, lw=6, solid_capstyle="round"); a.axvspan(*hr, color="#efefef", zorder=0)
        for yi, (k, l, c) in zip(yy[1:], two):
            s = SUMM[k]
            if key is None: d = s["draw"]; a.errorbar(100 * d["p"], yi, xerr=[[100 * (d["p"] - d["lo"])], [100 * (d["hi"] - d["p"])]], fmt="o", ms=8, color=c)
            else: a.plot(s[key], yi, "o", ms=8, color=c)
        a.set_title(t); a.set_xlim(0, a.get_xlim()[1] * 1.04); a.grid(axis="x", color=GRID, lw=.7)
    ax[0].set_yticks(yy, ["Human tournaments"] + [l for _, l, _ in two], color=INK); ax[0].set_ylim(-.6, len(two) + .6); head(f, "Reality check: two-player games", f"Same models, two players, against {HUMAN2['games']:,} human tournament games. Shaded: human range", 1.03); save(f, "fig9_human_comparison")

if __name__ == "__main__": main()
