"""Writes one .cfg file per experiment. The .cfg files are what is actually run."""
from pathlib import Path
H = Path(__file__).parent; seed = 20261229
def cfg(name, games, note, *settings):
    global seed; seed += 1      # every experiment gets its own master seed
    (H / f"{name}.cfg").write_text("\n".join([f"# {note}", f"name={name}", f"seed={seed}", f"games={games}", *settings]) + "\n")
R, C, X = "all.model=random", "all.model=competent", "all.model=competitive"; S = (X, "all.topK=0")
# principal experiments
cfg("main_random", 500000, "RANDOM model", R)
cfg("main_competent", 500000, "COMPETENT model", C)
cfg("main_competitive", 200000, "COMPETITIVE model", X)
n = 200000
# degree of competence: size of the random error on each option's evaluation (main model: 1 point)
for v in ("0", "0.5", "2", "4", "8", "16"): cfg(f"sens_noise_{v}", n, f"competent, judgement error sd {v} points", C, f"all.noise={v}")
# farmer strategy
cfg("sens_farm_never", n, "competent, nobody ever places a farmer (rules unchanged)", C, "all.noFarm=1")
cfg("sens_farm_shy", n, "competent, farmers undervalued by 4 points", C, "all.farmBias=-4")
cfg("sens_farm_eager", n, "competent, farmers overvalued by 4 points", C, "all.farmBias=4")
# rule changed: no field scoring at all (NOT the standard game)
cfg("sens_nofarmrule_random", n, "NON-STANDARD RULE: no farmers; random", R, "rules.farmers=0")
cfg("sens_nofarmrule_competent", n, "NON-STANDARD RULE: no farmers; competent", C, "rules.farmers=0")
cfg("sens_nofarmrule_static", n, "NON-STANDARD RULE: no farmers; competitive without lookahead", *S, "rules.farmers=0")
# competition: competitive model without lookahead as cheap base case
cfg("sens_static_base", n, "competitive without lookahead", *S)
cfg("sens_static_selfish", n, "as base, ignores opponents' scores", *S, "all.lambda=0")
cfg("sens_static_hostile", n, "as base, opponents' points weigh 1.2", *S, "all.lambda=1.2")
cfg("sens_static_nocontest", n, "as base, does not anticipate mergers", *S, "all.joinC=0", "all.joinF=0")
cfg("sens_static_citycontest", n, "as base, values city mergers three times as highly", *S, "all.joinC=1.2")
cfg("sens_static_leader", n, "as base, only the strongest opponent counts", *S, "all.leadMix=1")
# end-game attitude
for name, v in (("split", -1), ("aswin", 1), ("worthless", 0)):
    cfg(f"sens_endgame_tie_{name}", 50000, f"competitive without lookahead until 6 or fewer tiles remain undrawn, then plays for win probability; shared win worth: {name}", X, "all.topK=6", "all.samples=0", "all.winEnd=6", "all.winSamples=16", f"all.tieValue={v}")
# unequal tables
cfg("sens_mixed_strong1", n, "one competitive (no lookahead) against two competent", C, "p0.model=competitive", "p0.topK=0")
cfg("sens_mixed_weak1", n, "two competent players and one beginner (error 8)", C, "p2.noise=8")
cfg("sens_mixed_ladder", n, "three different skill levels: error 0, 2 and 6", C, "p0.noise=0", "p1.noise=2", "p2.noise=6")
# definition of 'random'
cfg("sens_random_joint", n, "random over all (placement, meeple) pairs", R, "all.rndJoint=1")
cfg("sens_random_meeple30", n, "random, places a meeple with probability 0.3", R, "all.rndMeeple=0.3")
cfg("sens_random_meeple100", n, "random, always places a meeple if possible", R, "all.rndMeeple=1")
# other rules (NOT the current standard game)
cfg("sens_rule_smallcity2", n, "NON-STANDARD RULE: two-tile city scores 2 (first edition)", C, "rules.twoTileCityPerTile=1")
cfg("sens_rule_meeples4", n, "NON-STANDARD RULE: 4 meeples each", C, "rules.meeples=4")
# two-player games, for comparison with human tournament statistics
cfg("two_random", n, "TWO players, random", R)
cfg("two_competent", n, "TWO players, competent", C)
cfg("two_static", n, "TWO players, competitive without lookahead", *S)
cfg("two_competitive", 20000, "TWO players, competitive", X)
# evaluation weights: different but plausible habits of a competent player
cfg("sens_weights_untuned", n, "competent with the weights the tuning started from", C, "all.focus=0.5", "all.focusMon=0.35", "all.mval=8", "all.mret=0.8", "all.farmGrow=4", "all.farmRisk=0.4")
cfg("sens_weights_spender", n, "competent, spends meeples freely (supply worth half as much)", C, "all.mval=7")
cfg("sens_weights_hoarder", n, "competent, hoards meeples (supply worth twice as much)", C, "all.mval=28")
cfg("sens_weights_optimist", n, "competent, overrates the chance of finishing features", C, "all.focus=0.45", "all.focusMon=0.8")
# head-to-head: is each model really stronger than the one below it? (win share of player 0; 33.3% = equal strength)
cfg("strength_competent_vs_random", 6000, "one competent against two random", R, "p0.model=competent")
cfg("strength_competitive_vs_competent", 12000, "one competitive against two competent", C, "p0.model=competitive")
cfg("strength_competitive_vs_precise", 12000, "one competitive against two competent without judgement error", C, "all.noise=0", "p0.model=competitive")
cfg("strength_lookahead", 12000, "one competitive against two competitive without lookahead", *S, "p0.topK=8")
# added after review: skill gaps of a size met at ordinary tables, and what lookahead does when opponents are ignored
cfg("sens_mixed_mild", n, "one slightly better player: error 0 against 1 and 1", C, "p0.noise=0")
cfg("sens_mixed_moderate", n, "one better player: error 1 against 2 and 2", C, "p1.noise=2", "p2.noise=2")
cfg("sens_mixed_steps", n, "three moderately different levels: error 0, 1 and 2", C, "p0.noise=0", "p2.noise=2")
cfg("sens_lookahead_selfish", 50000, "competitive with lookahead, but ignores opponents' scores", X, "all.lambda=0")
