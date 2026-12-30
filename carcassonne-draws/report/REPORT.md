# How often does a three-player game of Carcassonne end in a draw?

## The answer

**In simulated games between three equally good players, first place is shared in 3.3% to 5.5% of games, depending on how they play. That is roughly one game in 30 to one game in 18.** When one player is much better or worse than the others, draws become rarer.

| | Random | Competent | Competitive |
|---|---|---|---|
| **Games ending in a draw** | **5.51%** | **3.27%** | **4.45%** |
| 95% confidence interval | 5.44–5.57% | 3.23–3.32% | 4.36–4.54% |
| About one game in | 18 | 31 | 22 |
| Two players share first place | 5.33% | 3.22% | 4.34% |
| All three share first place | 0.176% | 0.056% | 0.110% |
| One clear winner | 94.49% | 96.73% | 95.55% |
| Games simulated | 500,000 | 500,000 | 200,000 |

![Draw probability by player model](figures/fig1_draw_probability.png)

- **These are three answers, not one.** They describe three kinds of simulated player. Averaging them would mean nothing, so this report does not.
- **The intervals cover chance only.** A 95% confidence interval (CI) allows for the luck of which games happened to be simulated: about 95 in 100 intervals worked out this way contain the model's true long-run rate. They say nothing about how closely the simulated players resemble people.
- **The real human rate is not known.** I found no published draw rate for three-player games between people. My judgement is **about 3–5% for three people of similar ability who know the game**, perhaps 2–4% when one of them is somewhat better, and 1–2% only when abilities are very far apart. [The section on real players](#which-model-is-closest-to-real-players) explains why, and how firm that is.
- **What matters most:** whether the players are roughly equal, how hard they work against each other, how they value a shared win near the end, and whether fields are scored.
- **What hardly matters:** how freely players spend their meeples, whether they plan to take over cities, and small misjudgements shared by all three.

This study was programmed and written by an AI assistant (Claude). "I" and "my judgement" refer to it.

A draw here means that two or three players share the *highest* final score. A tie for second place is not a draw.

## What was simulated

The standard base game with three players: 72 tiles, 7 usable meeples each, farmers included, no expansions and no house rules. The current rulebook has no tiebreaker: "In case of a tie, there are multiple winners". The exact rules, the interpretation decisions and the sources are in [docs/RULES.md](../docs/RULES.md).

Farmers need a note. The current edition prints them on a supplementary sheet and suggests adding them after a few games. They are treated here as part of the standard game. A version without them was run separately and is labelled as a changed rule.

Tiles were shuffled afresh for every game and all six seating orders were used equally often. The three players in a main experiment always use the same model.

### The three kinds of player

| | What it does | What it does *not* represent |
|---|---|---|
| **Random** | Picks any legal placement, then any allowed meeple option or none, each with equal chance. | Any real person, even a beginner. It is a baseline. |
| **Competent** | Estimates how each possible move changes its own expected final score: the chance of finishing roads, cities and monasteries, the value of fields, and the cost of tying up a meeple. Misjudges every option slightly. Ignores what opponents stand to gain and does not count tiles. | Someone who plays defensively or reads opponents. |
| **Competitive** | Makes a similar estimate, but also weighs opponents' points, plans to join or take over cities and fields, and remembers which tiles are left. Unlike Competent, it makes no random misjudgements. Tests its 8 best moves by imagining both opponents' replies on 4 sampled tile draws. | An expert. It looks only one round ahead, does not bluff or negotiate, and does not try to avoid or seek a tie. |

None of the players can see the order of the coming tiles. The settings of the last two models were found by letting many versions play each other, not by copying human play ([data/tuning](../data/tuning/README.md)).

They do differ in strength. In a three-player game, an equal player wins one third of the time.

| One | against two | wins |
|---|---|---|
| Competent | Random | 100% of 6,000 games |
| Competitive | Competent | 88% of 12,000 games |
| Competitive | Competent without misjudgements | 75% of 12,000 games |
| Competitive | Competitive without lookahead | 41% of 12,000 games |

(Shared wins are split between the winners.)

### How the games turned out

| | Random | Competent | Competitive |
|---|---|---|---|
| Average score | 18.1 | 75.6 | 78.9 |
| Middle 90% of scores | 7–31 | 52–100 | 57–103 |
| Average for first / second / third place | 24 / 18 / 12 | 87 / 76 / 64 | 88 / 79 / 70 |
| Winner's lead, average / median | 6.6 / 5 | 10.8 / 9 | 9.0 / 7 |
| Typical spread between the three scores (standard deviation) | 7.3 | 13.2 | 11.0 |
| Turns begun with no meeple in hand | 52% | 22% | 14% |
| Tie for second place only (not a draw) | 5.95% | 3.12% | 4.25% |

![Final score distributions](figures/fig3_score_distributions.png)

![Where the points come from](figures/fig5_points_by_source.png)

## Two-way and three-way draws

Nearly every draw is between two players. All three tie in about 1 game in 570 (Random), 1 in 1,800 (Competent) and 1 in 900 (Competitive).

![Two-way and three-way draws](figures/fig2_two_vs_three_way.png)

## Why the draw rate is what it is

**It mostly comes down to how far apart the scores end up.** A draw is the case where the winner's lead happens to be zero. If scores typically end within a few points of each other, zero comes up often. If they are spread widely, it is rare.

![Winning margins](figures/fig4_winning_margins.png)

A simple formula makes this concrete. For three equally good players with bell-shaped scores, the draw probability is about 0.42 divided by the typical spread in points. It predicts:

| | Spread | Formula | Simulated |
|---|---|---|---|
| Random | 7.3 | 5.8% | 5.51% |
| Competent | 13.2 | 3.2% | 3.27% |
| Competitive | 11.0 | 3.9% | 4.45% |

The 0.42 comes from theory and was not fitted, but the spread is taken from the simulated games. The agreement therefore supports the explanation. It does not prove the simulation right. The formula falls short for Competitive players, whose draws are about 15% more frequent than their spread suggests.

![Draw rate against score spread](figures/fig7_draws_vs_spread.png)

### What I expected, and what happened

Before running the experiments I expected 1–4%, with more draws among stronger, closely matched players. **That was wrong in two ways.** Random players draw *most* often, and both Random and Competitive fall outside the range. I had overlooked how low random scores are: with about 18 points each, players cannot end up far apart.

The part about stronger players was half right. Competitive players do draw more than Competent ones (by 1.18 percentage points, 95% CI 1.07–1.28).

### Why Competitive players draw more than Competent players

Mostly because of how they treat each other. Switching off their interest in opponents' points removes most of the difference:

| Competitive players who… | Without lookahead | With lookahead |
|---|---|---|
| ignore opponents' points | 3.58% | 3.54% |
| weigh opponents' points (as in the main model) | 3.85% | **4.45%** |

Lookahead alone changes nothing detectable (3.58% and 3.54%). Lookahead used *against opponents* does: with it, caring about opponents adds 0.9 percentage points (95% CI 0.7–1.1). That is most of the 1.18-point gap to Competent.

Two further runs without lookahead point the same way. Weighing opponents' points about twice as heavily raises draws from 3.85% to 4.57%. Aiming only at the strongest opponent raises them to 4.77%. When players hold each other back, and especially when they hold back the leader, the scores finish closer together.

In two-player games, where nobody can gang up on a leader, Competitive and Competent players tie about equally often (1.82% and 1.86%).

## What changes the answer, and what does not

Every experiment uses 200,000 games, except four of the Competitive runs, which use 50,000. With this many comparisons some small differences will appear by chance, so I treat a difference as real only if it survives a correction for that (Holm's method). All numbers are in [data/tables.md](../data/tables.md).

![All sensitivity experiments](figures/fig6_sensitivity.png)

### Equal or unequal ability

| Table | Share of games won by each player | Draws |
|---|---|---|
| Three equal Competent players | 33 / 33 / 33% | 3.27% |
| One slightly better player | 55 / 22 / 22% | 2.94% |
| One better player | 63 / 18 / 18% | 2.67% |
| Three moderately different levels | 66 / 27 / 7% | 2.46% |
| Two Competent players and one complete beginner | 50 / 50 / 0.1% | 2.18% |
| One much stronger player (Competitive without lookahead) against two Competent players | 84 / 8 / 8% | 1.59% |
| Three very different levels | 89 / 11 / 0.2% | 1.01% |

The more lopsided the table, the rarer the draw. Differences of the size one might meet at an ordinary table take the rate from 3.3% to about 2.5–2.9%. Rates near 1% need a table where the winner is almost decided in advance.

The main results all assume three equally good players, so they lean towards the high side for real groups.

### How precisely people play

Competent play was tested with different sizes of judgement error. Each option on the table gets its own error, so even one point matters more than it sounds: average scores fall from 84 with no error to 76 with the main setting and 63 with an error of 2 points.

Up to that point the draw rate barely moves (3.22% to 3.39%). Only much weaker play raises it: 3.61%, 4.33% and 5.01% for errors of 4, 8 and 16 points, approaching the Random result.

### Fields and farmers

| | With field scoring | Without field scoring (**changed rule, not the standard game**) |
|---|---|---|
| Random | 5.51% | 5.71% |
| Competent | 3.27% | 4.12% |
| Competitive without lookahead | 3.85% | 4.79% |

**Field scoring makes draws rarer** for the two models that use it sensibly. Fields are worth 18 to 23 points per player there. Without the rule, players compete for other things and finish closer together: the typical spread falls from 13.2 to 10.3 points for Competent, and from 11.8 to 9.2 for Competitive without lookahead.

This is about how the rule changes play, not just about the points. If field points are simply left out of the same finished games, draws rise only slightly for Competent (3.27% to 3.42%) and *fall* for the main Competitive model (4.45% to 3.72%).

Farmer habits matter less. Placing farmers too eagerly or too rarely lowers the rate slightly, to about 3.0%. If nobody ever farms under the normal rules, it is 4.15%, about the same as removing the rule.

### Cities

Trying much harder to take over cities (3.91%) or never planning takeovers (3.93%) gives no detectable change from 3.85%. A difference larger than about 0.2 percentage points can be ruled out.

### Meeples

Meeple shortage has little influence. From the fifth of games with the least shortage to the fifth with the most, the draw rate goes from 3.3% to 3.4% for Competent, 4.3% to 4.6% for Competitive and 5.1% to 5.9% for Random. For Competent players, spending meeples freely or hoarding them makes no detectable difference. Cutting the supply to 4 meeples, which is not the standard game, lowers the rate only to 3.04%.

### Unfinished features and the final count

About 95% of draws in Competent and Competitive games did not exist before the final scoring: unfinished features and fields created them. Conversely, only about 1 in 20 of the ties that existed just before the final count survived it.

| Leader's margin before the final count | Draws, Competent | Draws, Competitive |
|---|---|---|
| 0 (tied) | 4.45% | 5.42% |
| 1–5 points | 4.36% | 5.08% |
| 6–10 | 3.63% | 4.66% |
| 11–15 | 2.92% | 4.22% |
| 16–20 | 2.04% | 3.57% |
| 21–30 | 1.27% | 2.79% |
| More than 30 | 0.45% | 1.49% |

So being level before the final count does not make a draw likely, though a large lead makes it rarer.

If the points for unfinished features are simply left out of the same finished games, draws would *double* for Random players (5.51% to 10.9%) but fall for Competent (3.27% to 2.60%) and Competitive (4.45% to 2.87%). For the stronger players those points tend to even the scores out.

### What a shared win is worth

This matters if players calculate the ending. In these runs, Competitive players without lookahead play the last six or so tiles purely to win.

| They value a shared win as | Draws |
|---|---|
| A full win | 4.96% |
| Half a win | 4.11% |
| No better than losing | 3.37% |
| (Reference: ordinary scoring play throughout) | 3.85% |

The "half a win" result is not clearly different from the reference.

### Turn order

The third player normally gets 23 turns, the other two 24. That is a real disadvantage: with Competent players the seats win 37.0%, 35.0% and 28.0% of games (shared wins split), and with Competitive players 36.5%, 35.7% and 27.8%. The model playing in each seat is identical, and which copy sits where makes no difference to the draw rate.

![Turn order](figures/fig8_turn_order.png)

## Which model is closest to real players?

There is no direct test, because I found no three-player results for human games. There *are* published results for two-player tournaments, so the same models were also run with two players.

| Two-player games | Human tournaments | Random | Competent | Competitive |
|---|---|---|---|---|
| Games | 2,278 | 200,000 | 200,000 | 20,000 |
| Ties | 2.33% (1.78–3.03) | 3.64% | 1.86% | 1.82% |
| Average score | about 92 | 19 | 100 | 109 |
| Spread of scores | 16–17 | 8 | 17 | 17 |
| Typical gap between the players* | 20–21 | 11 | 21 | 22 |

*Root mean square: an average that gives large gaps extra weight, used because it can be worked out for the human games too. The plain average gaps in the simulated games are smaller: 9, 17 and 18 points.

![Comparison with human tournaments](figures/fig9_human_comparison.png)

- **Random is ruled out** as a picture of human play.
- **Competent and Competitive are both compatible with the human results** on ties, spread and gaps. This is a weak test: the human range for ties is wide, and both models tie about a fifth less often than the human average. Both also score somewhat higher. The comparison cannot choose between them.
- **Competent is my best stand-in for ordinary play**, but tentatively. It mostly minds its own game and makes small mistakes, which seems closer to a casual table than systematic opposition. That is a judgement, not a measurement.
- **Neither is shown to match people in three-player games.** The two models' draw rates differ clearly only with three players, exactly where no human data exist.

**Other people's programs.** The nearest published result with more than two players is a 2018 thesis whose win counts imply that at most 4.2% of 500 four-player games and 5.0% of 500 five-player games between computer players ended with first place tied (my calculation; [Nekvinda, Charles University](https://dspace.cuni.cz/handle/20.500.11956/101176)). That is in the same region as the results here.

**A rough cross-check.** Multiplying the human two-player tie rate by each model's ratio of three-player to two-player draws gives 4.1% (3.1–5.3) with the Competent ratio and 5.7% (4.4–7.4) with the Competitive ratio. This assumes that people change from two to three players just as the models do, which is untested. It suggests that among strong, evenly matched, competitive people the rate could be above 5%.

Taking everything together, I estimate 3–5% for three people of similar ability, perhaps 2–4% when one is somewhat better, and 1–2% for very uneven tables. These are judgements informed by the simulation. They carry no confidence interval.

## How the simulation was checked

- **Rules tests.** 4.3 million automated checks on the tile set, placement, roads, cities, monasteries, fields, majorities and meeples, including worked examples: no failures.
- **A second rules engine.** Written separately in another language, from the rulebooks alone. It replayed 2,304 complete games move by move and agreed on every one of 1,064,302 checks. It was also tested on rulebook examples, and it exposed all 16 deliberate errors planted in its rules and tile descriptions.
- **Reproducibility.** The complete Random and Competent experiments and a 12,000-game part of the Competitive experiment were run again from their seeds. The output was identical, byte for byte.
- **Statistics.** The main totals were recounted from the raw game lists by a separate script. Two-way draws, three-way draws and clear winners add up to all games. The interval method was compared with a standard library, and for the rates and sample sizes used here it does cover the true value about 95% of the time.
- **Adversarial review.** Separate AI reviewers, not human experts, looked for errors in the engine, the statistics and this report. They found none that change the main results. They did find that my first set of unequal tables was far too lopsided to describe ordinary groups, so milder ones were added.

The output of the automated checks is in [validation/](../validation/validation_summary.txt). The reviews are not stored.

**Not checked, or not checkable.** The case where the very last tile fits nowhere never came up in the independently replayed games. No comparison with human three-player games was possible. The rulebooks were read from copies hosted by publishers, retailers and universities, and one common reference, WikiCarpedia, blocks automated access.

## Limits

1. **The players are the main uncertainty, not the number of games.** Plausible changes in behaviour move the result by a percentage point or more, several times the sampling error. More games would not help.
2. **All main experiments use three identical players.** Moderate differences in ability lower the rate only slightly, large ones a lot.
3. **Each model is one design among many.** Competent settings that were never tuned give 3.50% instead of 3.27%.
4. **Competitive is not an expert.** Stronger lookahead might raise or lower the rate further.
5. **The human data come from tournaments and from two-player games.** Casual players may differ.
6. **Expansions, house rules, tiebreakers and most older rules are not covered.** A larger board or bigger scores would probably make draws rarer. One first-edition rule was tested with Competent players: scoring two-tile cities 2 points instead of 4 left the rate at 3.27%. That edition's different field scoring was not tested.

## Sources for the human results

- European Team Online Carcassonne Championship 2020: 18 ties in 599 games, [carcassonne.cat](https://www.carcassonne.cat/2020/12/11/does-the-starting-player-have-an-advantage-in-carcassonne/)
- European championship 2021: 17 ties in 742 games, [carcassonne.cat](https://www.carcassonne.cat/2021-euro-matchs-statistics/)
- World Team Online Carcassonne Championship 2022: 18 ties in 937 games, [carcassonne.cat](https://www.carcassonne.cat/2022-wtcoc-match-statistics/)

The 2020 article states its number of ties. For 2021 and 2022 I counted them from the published score sheets, leaving out 21 games in which someone scored under 20 points (apparently forfeits). Tied games appear there with scores such as 94 and 94.1. I read the extra 0.1 as marking who won a tiebreak and counted those games as ties.

How to repeat everything: [README.md](../README.md).

## In plain English

If three people of similar ability play standard Carcassonne, expect a shared first place roughly once in every 20 to 30 games. All three sharing it is a real rarity, around once in 1,000 to 2,000 games. If one of you is somewhat better than the others, draws become a little rarer. Only when one player wins nearly every time do they fall to perhaps once in 50 to 100 games. Playing hard against each other, and especially against the leader, makes draws more likely. Scoring fields makes them less likely. These figures come from simulated players who passed the one comparison with real people that was possible. But I found no counts of real three-player games, so treat them as a reasoned estimate, not a measured fact.
