# Rules used, and where they come from

**Ruleset:** standard Carcassonne base game with farmers, current (third-generation) edition, three players.
The River, the Abbot and all other expansions are excluded, even though the current box contains some of them.

| Topic | Rule implemented | Source |
|---|---|---|
| Tiles | 72 land tiles, 24 designs lettered A–X; one copy of D (city on one side, straight road across) is the start tile, so 71 are drawn | [4], [5] |
| Counts | A2 B4 C1 D4 E5 F2 G1 H3 I2 J3 K3 L3 M2 N3 O2 P3 Q1 R3 S2 T1 U8 V9 W4 X1; 10 pennants, 6 monasteries | [4], [5] |
| Meeples | 7 usable per player (the 8th marks the score) | [1] |
| Turn | place the tile, then optionally one meeple on that tile, then score everything completed | [1] |
| Placement | must share a full edge; all touching edges must match | [1], [5] |
| Tile that fits nowhere | returned to the box; the same player draws again | [1] |
| Claiming | not on a road, city or field that already holds any meeple anywhere, including your own | [1], [2] |
| Completed on the same turn | may be claimed, scored and the meeple returned at once; returned meeples are usable from the next turn | [5], [6] |
| Road | 1 point per tile, finished or not | [1] |
| City | finished: 2 per tile + 2 per pennant, two-tile cities included; unfinished: 1 + 1 | [1] |
| Monastery | 9 when surrounded; otherwise 1 + 1 per neighbouring tile | [1] |
| Field | end of game only: 3 points per *completed* city touching the field; farmers never return | [1], [2] |
| Majority | most meeples takes all points; everyone tied for most gets full points | [1] |
| Final tie | **shared victory, no tiebreaker**: "In case of a tie, there are multiple winners" | [1] |
| Last turn | game ends when the tiles run out; with three players the seats get 24, 24 and 23 turns | arithmetic |

## Interpretation decisions

1. **Farmers are included.** The current edition prints them on a supplementary sheet and suggests adding them after a few games. Older editions had them in the main rules, and the main rulebook lists fields in the final scoring. "No farmers" is run only as a labelled comparison.
2. **Start player.** The rulebook says the youngest player starts. That is irrelevant to simulated players, so seating is randomised in balanced blocks.
3. **A tile counts once per feature**, even if two of its segments belong to the same city or road ([5]).
4. **A city scores once for each field touching it** and only once per field, however many tiles touch ([2], [3] worked example).
5. **Field layout** on each tile follows the printed artwork: roads and cities separate fields, a road ending at a monastery does not. Transcribed from the lettered chart and matched against an open-source implementation [7].
6. **Older rules not used:** the 2000 edition scored two-tile cities 2 points and farms 4 points per city by a different method. The two-tile variant is run as a comparison.

## Sources

1. Carcassonne rulebook, Z-Man Games / Hans im Glück, current edition: <https://fgbradleys.com/wp-content/uploads/carcassonne.pdf> (retailer-hosted copy)
2. Supplementary sheet (fields), 20th Anniversary: <https://cdn.svc.asmodee.net/production-zman/uploads/2024/10/Carcassonne-20th-Supplemental-Sheet.pdf>
3. Z-Man 2016 supplementary rules, worked field example: <https://lot.ahml.info/Carcassone%20Supplementary%20Rules.pdf>
4. Hans im Glück Big Box rulebook, lettered tile chart: <https://www.hans-im-glueck.de/wp-content/uploads/2023/06/Carc-Big-Box_Rulebook_EN-komprimiert.pdf-komprimiert_1.pdf>
5. Rio Grande Games rulebook with lettered chart: <https://upsilon.cc/~zack/teaching/1011/gla/carcassonne/carcassonne.pdf>
6. Dized rules FAQ: <https://rules.dized.com/carcassonne/faq>
7. JCloisterZone tile definitions: <https://github.com/farin/JCloisterZone-Client/blob/master/src/extraResources/expansions/basic.xml>

WikiCarpedia could not be read (it blocks automated access).
