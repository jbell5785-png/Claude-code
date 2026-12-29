# Game trace format (JSON Lines, one complete 3-player game per line)

```
{"game": int,
 "turns": [ TURN, ... ],         # in order; 71 tiles are drawn after the start tile
 "final": [s0,s1,s2],            # final scores by seat, after end-of-game scoring
 "farm":  [f0,f1,f2]}            # part of the final score that came from fields
```
The start tile (letter D) lies at x=0,y=0 with edges "CRFR" and is not listed. x grows east, y grows north.

TURN for a tile that fits nowhere: `{"tile": "C", "unplaceable": true}` — removed from the game, the same player draws again.

Otherwise:
- `tile`: official letter A..X; `seat`: 0..2 (0 moves first, then 1, 2, 0 ...)
- `x`,`y`: position; `edges`: the placed tile's edges in order North,East,South,West using F(ield) R(oad) C(ity)
- `n_legal`: number of legal placements (position + distinct orientation) for this tile before it was placed.
  Orientations that are identical by the tile's symmetry count once.
- `claimable`: list of features ON THE JUST PLACED TILE that this player could legally put a meeple on, before scoring
  (empty if the player has no meeple in supply). Every segment is listed, even when two are parts of the same feature.
- `meeple`: the feature actually claimed, or null
- `scores`, `supply`: per seat, after scoring this turn (supply = meeples not on the board)

A feature is `[kind, port]`, kind in city/road/field/monastery. Ports number the tile's border clockwise,
three per side, starting at the west end of the north side: N = 0,1,2 (west→east), E = 3,4,5 (north→south),
S = 6,7,8 (east→west), W = 9,10,11 (south→north). The middle port of a side carries its road or city.
A field on a road side occupies the two outer ports; on a field side all three; a city side has no field port.
`port` is the smallest port of that segment on the placed tile (after rotation); a monastery is `["monastery", -1]`.
