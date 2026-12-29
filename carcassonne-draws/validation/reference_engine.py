#!/usr/bin/env python3
"""Independent reference implementation of the Carcassonne base-game rules.

Its only job is to catch errors in another engine, so it is written straight
from the rulebooks and favours being obviously correct over being fast: there
is no incremental state at all apart from the tiles on the table, the meeples
on the table, the scores and the supplies.  Every connectivity question is
answered from scratch by a flood fill over the placed tiles.

Sources
  [R21] Z-Man/HiG rulebook 2021          (turn order, scoring, final scoring)
  [S21] 20th anniversary supplement 2021 (farmers)
  [R08] Rio Grande rulebook 2008         (tile chart A-X with counts, examples)

Usage
  python3 reference_engine.py trace.jsonl [...] [--limit N] [--jobs 1|2]
  python3 reference_engine.py --selftest
"""
import argparse
import json
import sys
from collections import Counter
from multiprocessing import Pool

PLAYERS = 3
MEEPLES = 7

# ---------------------------------------------------------------------------
# Tiles
# ---------------------------------------------------------------------------
# Border ports, clockwise, three per side: N=0,1,2  E=3,4,5  S=6,7,8  W=9,10,11.
# A half-side such as "NL" is the left half of the north side seen from the
# tile centre: NL=0 (west end), NR=2 (east end), EL=3 (north end), ...
SIDES = "NESW"
HALF = {s + h: 3 * i + (0 if h == "L" else 2)
        for i, s in enumerate(SIDES) for h in "LR"}

# Transcribed from the pictures of the tile chart in [R08], page 5, in the
# orientation printed there.
#   letter: (count, edges N E S W, pennants, monastery?,
#            cities [sides], roads [sides], fields [(half-sides, city sides touched)])
# A road written with a single side ends on the tile (village/city/monastery).
CHART = {
    "A": (2, "FFRF", 0, True, [], ["S"], [("NL NR EL ER SL SR WL WR", "")]),
    "B": (4, "FFFF", 0, True, [], [], [("NL NR EL ER SL SR WL WR", "")]),
    "C": (1, "CCCC", 1, False, ["NESW"], [], []),
    "D": (4, "RCRF", 0, False, ["E"], ["NS"], [("NR SL", "E"), ("NL WL WR SR", "")]),
    "E": (5, "CFFF", 0, False, ["N"], [], [("EL ER SL SR WL WR", "N")]),
    "F": (2, "FCFC", 1, False, ["EW"], [], [("NL NR", "E"), ("SL SR", "E")]),
    "G": (1, "CFCF", 0, False, ["NS"], [], [("EL ER", "N"), ("WL WR", "N")]),
    "H": (3, "FCFC", 0, False, ["E", "W"], [], [("NL NR SL SR", "EW")]),
    "I": (2, "FCCF", 0, False, ["E", "S"], [], [("NL NR WL WR", "ES")]),
    "J": (3, "CRRF", 0, False, ["N"], ["ES"], [("EL SR WL WR", "N"), ("ER SL", "")]),
    "K": (3, "RCFR", 0, False, ["E"], ["NW"], [("NR SL SR WL", "E"), ("NL WR", "")]),
    "L": (3, "RCRR", 0, False, ["E"], ["N", "S", "W"],
          [("NR SL", "E"), ("NL WR", ""), ("SR WL", "")]),
    "M": (2, "CFFC", 1, False, ["NW"], [], [("EL ER SL SR", "N")]),
    "N": (3, "CFFC", 0, False, ["NW"], [], [("EL ER SL SR", "N")]),
    "O": (2, "CRRC", 1, False, ["NW"], ["ES"], [("EL SR", "N"), ("ER SL", "")]),
    "P": (3, "CRRC", 0, False, ["NW"], ["ES"], [("EL SR", "N"), ("ER SL", "")]),
    "Q": (1, "CCFC", 1, False, ["NEW"], [], [("SL SR", "N")]),
    "R": (3, "CCFC", 0, False, ["NEW"], [], [("SL SR", "N")]),
    "S": (2, "CCRC", 1, False, ["NEW"], ["S"], [("SL", "N"), ("SR", "N")]),
    "T": (1, "CCRC", 0, False, ["NEW"], ["S"], [("SL", "N"), ("SR", "N")]),
    "U": (8, "RFRF", 0, False, [], ["NS"], [("NR EL ER SL", ""), ("NL WL WR SR", "")]),
    "V": (9, "FFRR", 0, False, [], ["SW"], [("NL NR EL ER SL WR", ""), ("SR WL", "")]),
    "W": (4, "FRRR", 0, False, [], ["E", "S", "W"],
          [("NL NR EL WR", ""), ("ER SL", ""), ("SR WL", "")]),
    "X": (1, "RRRR", 0, False, [], ["N", "E", "S", "W"],
          [("NR EL", ""), ("ER SL", ""), ("SR WL", ""), ("NL WR", "")]),
}
START_LETTER, START_EDGES = "D", "CRFR"


class Seg:
    """One feature segment of an oriented tile."""

    def __init__(self, kind, ports, touches=()):
        self.kind = kind                    # city / road / field / monastery
        self.ports = frozenset(ports)       # border ports it occupies
        self.touches = frozenset(touches)   # fields only: ports of touched cities
        self.name = (kind, min(ports) if ports else -1)

    def key(self):
        return (self.kind, self.ports, self.touches)


class Tile:
    """A tile in one particular orientation."""

    def __init__(self, letter, edges, segs, pennants):
        self.letter, self.edges, self.segs, self.pennants = letter, edges, segs, pennants
        self.by_name = {s.name: i for i, s in enumerate(segs)}
        self.by_port = {p: i for i, s in enumerate(segs) for p in s.ports}
        self.monastery = self.by_name.get(("monastery", -1))


def make_orientations(letter):
    """All orientations that look different, as {edges: Tile}."""
    _, edges, pennants, monastery, cities, roads, fields = CHART[letter]
    mid = lambda side: 3 * SIDES.index(side) + 1
    base = []
    for c in cities:
        base.append(("city", [mid(s) for s in c], []))
    for r in roads:
        base.append(("road", [mid(s) for s in r], []))
    for halves, touched in fields:
        ports = [HALF[h] for h in halves.split()]
        # a side that is all field also has its middle port in the field
        ports += [mid(s) for s in {h[0] for h in halves.split()}
                  if edges[SIDES.index(s)] == "F"]
        base.append(("field", ports, [mid(s) for s in touched]))
    if monastery:
        base.append(("monastery", [], []))
    out = {}
    for turns in range(4):                  # clockwise quarter turns
        e = "".join(edges[(i - turns) % 4] for i in range(4))
        turn = lambda ports: [(p + 3 * turns) % 12 for p in ports]
        t = Tile(letter, e, [Seg(k, turn(p), turn(c)) for k, p, c in base], pennants)
        if e in out:
            # same border => must be a true symmetry of the tile
            assert ({(s.kind, s.ports) for s in t.segs}
                    == {(s.kind, s.ports) for s in out[e].segs}), letter
        else:
            out[e] = t
    return out


ORIENT = {letter: make_orientations(letter) for letter in CHART}
INVENTORY = Counter({letter: row[0] for letter, row in CHART.items()})


def check_table():
    assert sum(INVENTORY.values()) == 72
    for letter, orients in ORIENT.items():
        for edges, t in orients.items():
            seen = [p for s in t.segs for p in s.ports]
            expect = []
            for i, e in enumerate(edges):
                expect += {"F": [3 * i, 3 * i + 1, 3 * i + 2], "C": [3 * i + 1],
                           "R": [3 * i, 3 * i + 1, 3 * i + 2]}[e]
            assert sorted(seen) == sorted(expect), (letter, edges)
            for s in t.segs:
                for p in s.ports:
                    e = edges[p // 3]
                    want = {"C": "city", "F": "field",
                            "R": "road" if p % 3 == 1 else "field"}[e]
                    assert s.kind == want
                for p in s.touches:
                    assert t.segs[t.by_port[p]].kind == "city"


check_table()

# ---------------------------------------------------------------------------
# Board
# ---------------------------------------------------------------------------
STEP = [(0, 1), (1, 0), (0, -1), (-1, 0)]    # N E S W; y grows north


def across(x, y, port):
    """The border port that touches (x, y, port) from the neighbouring tile."""
    side = port // 3
    dx, dy = STEP[side]
    # N(w->e) meets S(e->w): 0-8 1-7 2-6;   E(n->s) meets W(s->n): 3-11 4-10 5-9
    return x + dx, y + dy, (8 - port) if side in (0, 2) else (14 - port)


class Board:
    def __init__(self):
        self.tiles = {}      # (x, y) -> Tile
        self.meeples = []    # (seat, x, y, segment index)

    def put(self, letter, x, y, edges):
        self.tiles[x, y] = ORIENT[letter][edges]

    def fits(self, tile, x, y):
        """Free cell, beside a placed tile, and every touching edge matches."""
        if (x, y) in self.tiles:
            return False
        touching = 0
        for side, (dx, dy) in enumerate(STEP):
            other = self.tiles.get((x + dx, y + dy))
            if other is not None:
                touching += 1
                if other.edges[(side + 2) % 4] != tile.edges[side]:
                    return False
        return touching > 0

    def legal_placements(self, letter):
        cells = {(x + dx, y + dy) for x, y in self.tiles for dx, dy in STEP}
        return [(x, y, e) for x, y in cells for e, t in ORIENT[letter].items()
                if self.fits(t, x, y)]

    def feature(self, x, y, seg):
        """Flood fill.  Returns (frozenset of (x, y, segment index), closed?).

        closed = every border port of the feature has a tile on its other side.
        """
        seen = {(x, y, seg)}
        todo = [(x, y, seg)]
        closed = True
        while todo:
            cx, cy, i = todo.pop()
            for port in self.tiles[cx, cy].segs[i].ports:
                nx, ny, nport = across(cx, cy, port)
                other = self.tiles.get((nx, ny))
                if other is None:
                    closed = False
                    continue
                node = (nx, ny, other.by_port[nport])
                if node not in seen:
                    seen.add(node)
                    todo.append(node)
        return frozenset(seen), closed

    def around(self, x, y):
        """Tiles in the 3x3 block centred on x, y (the monastery included)."""
        return sum((x + dx, y + dy) in self.tiles
                   for dx in (-1, 0, 1) for dy in (-1, 0, 1))

    def pennants(self, nodes):
        # each pennant tile has exactly one city segment
        return sum(self.tiles[x, y].pennants for x, y in {(x, y) for x, y, _ in nodes})

    def meeples_in(self, nodes):
        return [m for m in self.meeples if m[1:] in nodes]

    def claimable(self, x, y):
        """Segments of the tile at x, y whose whole feature carries no meeple."""
        return {s.name for i, s in enumerate(self.tiles[x, y].segs)
                if not self.meeples_in(self.feature(x, y, i)[0])}

    def occupied_features(self, want_field):
        """Each distinct feature with a meeple: (kind, nodes, closed, meeples)."""
        out, done = [], set()
        for m in self.meeples:
            _, x, y, i = m
            kind = self.tiles[x, y].segs[i].kind
            if (kind == "field") != want_field:
                continue
            nodes, closed = self.feature(x, y, i)
            if nodes in done:
                continue
            done.add(nodes)
            if kind == "monastery":
                closed = self.around(x, y) == 9
            out.append((kind, nodes, closed, self.meeples_in(nodes)))
        return out

    def value(self, kind, nodes, closed):
        tiles = {(x, y) for x, y, _ in nodes}
        if kind == "road":
            return len(tiles)
        if kind == "city":
            return (2 if closed else 1) * (len(tiles) + self.pennants(nodes))
        if kind == "monastery":
            (x, y), = tiles
            return self.around(x, y)
        raise ValueError(kind)

    def cities_touching(self, nodes):
        """Set of completed cities (as node sets) touching a field."""
        cities = set()
        for x, y, i in nodes:
            t = self.tiles[x, y]
            for port in t.segs[i].touches:
                city, closed = self.feature(x, y, t.by_port[port])
                if closed:
                    cities.add(city)
        return cities


def majority(meeples):
    """Seats that have the most meeples (several when tied)."""
    count = Counter(m[0] for m in meeples)
    top = max(count.values())
    return sorted(s for s, n in count.items() if n == top)


def is_loop(board, kind, nodes, closed):
    """A road with no ends at all: every segment runs through its tile."""
    return kind == "road" and closed and all(
        len(board.tiles[x, y].segs[i].ports) == 2 for x, y, i in nodes)


def multi_segment(nodes):
    return len(nodes) > len({(x, y) for x, y, _ in nodes})


def note_feature(ev, when, board, kind, nodes, closed, ms, winners):
    """Count how often the rarer rule situations are exercised."""
    if when != "field":
        ev["%s: scored %s" % (when, kind)] += 1
        if is_loop(board, kind, nodes, closed):
            ev[when + ": ring road without any end"] += 1
        if kind == "road" and closed and multi_segment(nodes):
            ev[when + ": closed road using one tile twice"] += 1
        # (an open road cannot meet one tile twice: that needs both of its ends)
        assert not (kind == "road" and not closed and multi_segment(nodes))
        if kind == "city" and multi_segment(nodes):
            ev[when + ": city with a tile counted once for 2 segments"] += 1
        if kind == "city" and board.pennants(nodes):
            ev[when + ": city with pennant(s)"] += 1
        if kind == "city" and closed and len({n[:2] for n in nodes}) == 2:
            ev[when + ": two-tile city (4 points)"] += 1
        label = "%s: %s" % (when, kind)
    else:
        label = "field"
    if len(winners) == 2:
        ev[label + " majority shared by 2"] += 1
    if len(winners) == 3:
        ev[label + " majority shared by 3"] += 1
    if len({m[0] for m in ms}) > len(winners):
        ev[label + " with an outvoted player"] += 1
    if len(ms) > len({m[0] for m in ms}):
        ev[label + " holding 2+ meeples of one player"] += 1


def score_completed(board, scores, supply, ev):
    """Step 3 of a turn: score all completed roads, cities and monasteries."""
    done = []
    for kind, nodes, closed, ms in board.occupied_features(False):
        if not closed:
            continue
        winners = majority(ms)
        for s in winners:
            scores[s] += board.value(kind, nodes, True)
        for m in ms:
            supply[m[0]] += 1
            board.meeples.remove(m)
        note_feature(ev, "turn", board, kind, nodes, True, ms, winners)
        done.append((kind, nodes, ms))
    return done


def score_final(board, scores, ev):
    """Incomplete features, then fields.  Returns the points per seat from fields."""
    for kind, nodes, closed, ms in board.occupied_features(False):
        assert not closed
        winners = majority(ms)
        for s in winners:
            scores[s] += board.value(kind, nodes, False)
        note_feature(ev, "end", board, kind, nodes, False, ms, winners)
    farm = [0] * len(scores)
    supplied = Counter()
    for kind, nodes, _, ms in board.occupied_features(True):
        cities = board.cities_touching(nodes)
        winners = majority(ms)
        for s in winners:
            farm[s] += 3 * len(cities)
        ev["field: farmed fields"] += 1
        if cities:
            note_feature(ev, "field", board, kind, nodes, False, ms, winners)
        else:
            ev["field worth 0 (no completed city)"] += 1
        contacts = Counter()
        for x, y, i in nodes:
            t = board.tiles[x, y]
            for city in {board.feature(x, y, t.by_port[p])[0]
                         for p in t.segs[i].touches}:
                contacts[city] += 1
        if any(contacts[c] > 1 for c in cities):
            ev["field touching one completed city on 2+ tiles"] += 1
        for c in cities:
            supplied.update((s, c) for s in winners)
            supplied[None, c] += 1
    ev["completed city scored by 2+ farmed fields"] += sum(
        1 for (s, _), n in supplied.items() if s is None and n > 1)
    ev["same player paid twice for one city via 2 fields"] += sum(
        1 for (s, _), n in supplied.items() if s is not None and n > 1)
    for s, pts in enumerate(farm):
        scores[s] += pts
    return farm


# Situations worth knowing about even (above all) when they never occurred.
WATCHED = [
    "unplaceable tile", "two unplaceable tiles in a row",
    "last tile of the game unplaceable", "tile with exactly one legal placement",
    "claimable city offered through 2+ segments",
    "claimable road offered through 2+ segments",
    "claimable field offered through 2+ segments",
    "tile merges 2+ occupied city features", "tile merges 2+ occupied road features",
    "tile merges 2+ occupied field features", "turn completing 2+ monasteries",
    "game drawn between 2 players", "game drawn between 3 players",
    "turn: ring road without any end",
] + [w + x for w in ("turn: ", "end: ") for x in (
    "city with a tile counted once for 2 segments",
    "city majority shared by 2", "city majority shared by 3",
    "city with an outvoted player", "city holding 2+ meeples of one player",
    "road majority shared by 2", "road majority shared by 3",
    "road with an outvoted player", "road holding 2+ meeples of one player")] + [
    "turn: closed road using one tile twice",
    "field majority shared by 2", "field majority shared by 3",
    "field with an outvoted player", "field holding 2+ meeples of one player",
]


# ---------------------------------------------------------------------------
# Trace checker
# ---------------------------------------------------------------------------
class GameChecker:
    def __init__(self, game):
        self.game = game
        self.id = game.get("game")
        self.bad = []            # (type, game, turn index, text)
        self.checks = Counter()
        self.ev = Counter()
        self.turns = 0

    def check(self, name, ok, turn, text):
        self.checks[name] += 1
        if not ok:
            self.bad.append((name, self.id, turn, text() if callable(text) else text))
        return ok

    def run(self):
        try:
            self.replay()
        except Exception as exc:             # malformed trace: report, never hide
            self.bad.append(("crash", self.id, self.turns, repr(exc)))
        return self.id, self.turns, self.checks, self.bad, self.ev

    def replay(self):
        g, ev = self.game, self.ev
        board = Board()
        board.put(START_LETTER, 0, 0, START_EDGES)
        scores, supply = [0] * PLAYERS, [MEEPLES] * PLAYERS

        drawn = Counter(t["tile"] for t in g["turns"])
        self.check("draw_count", len(g["turns"]) == 71, None,
                   "%d draws" % len(g["turns"]))
        left = INVENTORY - Counter([START_LETTER])
        self.check("inventory", drawn == left, None,
                   "too many %s, missing %s" % (dict(drawn - left), dict(left - drawn)))

        seat = 0
        for n, t in enumerate(g["turns"]):
            self.turns += 1
            letter = t["tile"]
            legal = board.legal_placements(letter)
            if t.get("unplaceable"):
                ev["unplaceable tile"] += 1
                if n and g["turns"][n - 1].get("unplaceable"):
                    ev["two unplaceable tiles in a row"] += 1
                if n == len(g["turns"]) - 1:
                    ev["last tile of the game unplaceable"] += 1
                self.check("unplaceable", not legal, n,
                           "%s fits at %s" % (letter, legal[:3]))
                continue                     # same player draws again
            x, y, edges = t["x"], t["y"], t["edges"]
            where = "%s at (%s,%s) %s seat %s" % (letter, x, y, edges, t["seat"])
            self.check("seat", t["seat"] == seat, n,
                       "%s: expected seat %d" % (where, seat))
            self.check("n_legal", t["n_legal"] == len(legal), n,
                       "%s: trace %s, reference %d" % (where, t["n_legal"], len(legal)))
            if not self.check("placement", (x, y, edges) in legal, n,
                              where + ": illegal placement, rest of game skipped"):
                return
            occupied_before = [nodes for _, nodes, _, _ in board.occupied_features(True)
                               + board.occupied_features(False)]
            board.put(letter, x, y, edges)
            tile = board.tiles[x, y]

            free = board.claimable(x, y)
            mine = free if supply[seat] > 0 else set()
            theirs = [tuple(c) for c in t["claimable"]]
            self.check("claimable", set(theirs) == mine and len(set(theirs)) == len(theirs),
                       n, lambda: "%s: only trace %s, only reference %s" % (
                           where, sorted(set(theirs) - mine), sorted(mine - set(theirs))))
            if supply[seat] == 0:
                ev["turn with no meeple in supply"] += 1
            elif len(free) < len(tile.segs):
                ev["turn where some segment is barred by a meeple"] += 1
            if len(legal) == 1:
                ev["tile with exactly one legal placement"] += 1
            self.note_placement(board, x, y, free, occupied_before)

            placed = None
            if t["meeple"] is not None:
                claim = tuple(t["meeple"])
                self.check("claim", claim in mine, n, "%s: illegal claim %s" % (where, claim))
                if claim in tile.by_name:
                    placed = (seat, x, y, tile.by_name[claim])
                    board.meeples.append(placed)
                    supply[seat] -= 1
                    ev["claims: " + claim[0]] += 1

            empty_handed = supply[seat] == 0 and placed is None
            done = score_completed(board, scores, supply, ev)
            if any(placed in ms for _, _, ms in done):
                ev["meeple placed and returned on the same turn"] += 1
            if any(all(m[0] != seat for m in ms) for _, _, ms in done):
                ev["turn completing a feature held only by opponents"] += 1
            if len(done) > 1:
                ev["turn scoring 2+ features at once"] += 1
            if len([d for d in done if d[0] == "monastery"]) > 1:
                ev["turn completing 2+ monasteries"] += 1
            if empty_handed and supply[seat] > 0:
                ev["empty-handed player gets a meeple back only after placing"] += 1
            self.check("scores", t["scores"] == scores, n,
                       "%s: trace %s, reference %s" % (where, t["scores"], scores))
            self.check("supply", t["supply"] == supply, n,
                       "%s: trace %s, reference %s" % (where, t["supply"], supply))
            on_board = Counter(m[0] for m in board.meeples)
            assert all(on_board[s] + supply[s] == MEEPLES for s in range(PLAYERS))
            seat = (seat + 1) % PLAYERS

        farm = score_final(board, scores, ev)
        self.check("farm", g["farm"] == farm, None,
                   "trace %s, reference %s" % (g["farm"], farm))
        self.check("final", g["final"] == scores, None,
                   "trace %s, reference %s" % (g["final"], scores))
        top = scores.count(max(scores))
        if top > 1:
            ev["game drawn between %d players" % top] += 1

    def note_placement(self, board, x, y, free, occupied_before):
        ev, tile = self.ev, board.tiles[x, y]
        feats = {}
        for i, s in enumerate(tile.segs):
            nodes, closed = board.feature(x, y, i)
            feats.setdefault(nodes, []).append(s)
            if closed and s.kind == "city" and not board.meeples_in(nodes):
                ev["completed city with nobody in it (before claiming)"] += 1
        for nodes, segs in feats.items():
            kind = segs[0].kind
            if len(segs) > 1 and segs[0].name in free:
                ev["claimable %s offered through 2+ segments" % kind] += 1
            if kind != "monastery" and sum(1 for old in occupied_before if old <= nodes) > 1:
                ev["tile merges 2+ occupied %s features" % kind] += 1
        if all((x + dx, y + dy) in board.tiles for dx, dy in STEP):
            ev["tile placed into a hole (4 neighbours)"] += 1


def check_line(line):
    return GameChecker(json.loads(line)).run()


def read_lines(paths, limit):
    for path in paths:
        with open(path) as fh:
            count = 0
            for line in fh:
                if line.strip():
                    if limit and count >= limit:
                        break
                    count += 1
                    yield line


# ---------------------------------------------------------------------------
# Self-test: worked examples printed in the rulebooks
# ---------------------------------------------------------------------------
def build(rows):
    """rows of 'X:EDGES' or '.', north row first; row 0 is y=0, next is y=-1 ..."""
    b = Board()
    for r, row in enumerate(rows):
        for x, word in enumerate(row.split()):
            if word != ".":
                letter, edges = word.split(":")
                b.put(letter, x, -r, edges)
    for (x, y), t in b.tiles.items():        # the picture itself must be legal
        for side, (dx, dy) in enumerate(STEP):
            o = b.tiles.get((x + dx, y + dy))
            assert o is None or o.edges[(side + 2) % 4] == t.edges[side], (x, y)
    return b


def man(board, seat, x, row, kind, port):
    t = board.tiles[x, -row]
    board.meeples.append((seat, x, -row, t.by_name[kind, port]))


def play_out(board, seats):
    """Points per seat from (completed features, unfinished features, fields)."""
    during, supply = [0] * seats, [0] * seats
    score_completed(board, during, supply, Counter())
    total = list(during)
    farm = score_final(board, total, Counter())
    return during, [t - d - f for t, d, f in zip(total, during, farm)], farm


def selftest():
    results = []

    def expect(name, got, want):
        results.append(got == want)
        print("%-4s %s%s" % ("ok" if got == want else "FAIL", name,
                             "" if got == want else ": got %r want %r" % (got, want)))

    # 1. [R08] p2 "A completed road": loop that starts and ends at one crossing
    b = build(["V:FRRF V:FFRR", "K:RRCF W:RFRR"])
    man(b, 0, 1, 0, "road", 7)
    expect("[R08 p2] loop road closed at one crossing = 4", play_out(b, 1)[0], [4])

    # 2. [R08] p2: road from a city gate to a crossing, 3 tiles
    b = build(["T:CCRC", "U:RFRF", "W:RRFR"])
    man(b, 0, 0, 1, "road", 1)
    expect("[R08 p2] three-tile road = 3", play_out(b, 1)[0], [3])

    # 3. [R08] p3 "A completed city": 3 tiles + 1 pennant
    b = build(["K:RRCF", "F:CFCF", "E:CFFF"])
    man(b, 0, 0, 1, "city", 1)
    expect("[R08 p3] city of 3 tiles and a pennant = 8", play_out(b, 1)[0], [8])

    # 4. [R08] p3: the lower right tile has 2 segments in the city, counts once
    b = build(["N:FCCF N:FFCC", "P:CCRR I:CFFC"])
    man(b, 0, 0, 1, "city", 1)
    expect("[R08 p3] tile with 2 city segments counts once = 8", play_out(b, 1)[0], [8])

    # 5. [R08] p3: five-tile city joined by the last tile, Red and Blue tie
    b = build(["I:FCCF T:RCCC K:FRRC", "N:CCFF N:CFFC V:RRFF"])
    man(b, 0, 2, 0, "city", 10)
    man(b, 1, 0, 1, "city", 1)
    expect("[R08 p3] tied knights both get 10", play_out(b, 2)[0], [10, 10])

    # 6. [R21] p6: You have 2 knights against Yellow's 1; only you score the 10
    b = build(["E:FCFF R:FCCC I:FFCC", ". N:CCFF N:CFFC"])
    man(b, 0, 0, 0, "city", 4)
    man(b, 0, 2, 0, "city", 10)
    man(b, 1, 1, 1, "city", 1)
    expect("[R21 p6] 2 knights beat 1, winner takes 10", play_out(b, 2)[0], [10, 0])

    # 7. [R08] p4 final scoring (the same situation is on [R21] p6):
    #    Red 3 (road), Yellow 5 (cloister), Green 8, Black 0, Blue 3 (cities)
    b = build(["N:FCCF O:CRRC .", "F:CFCF V:RRFF A:FFFR", "C:CCCC H:FCFC F:FCFC"])
    man(b, 0, 1, 1, "road", 1)
    man(b, 1, 2, 1, "monastery", -1)
    man(b, 2, 1, 0, "city", 1)
    man(b, 2, 1, 2, "city", 10)
    man(b, 3, 0, 1, "city", 1)
    man(b, 4, 2, 2, "city", 4)
    expect("[R08 p4] unfinished features at game end", play_out(b, 5)[:2],
           ([0] * 5, [3, 5, 8, 0, 3]))

    # 8. [R08] p4 farms: Red 6 (2 farmers against Yellow's 1), Blue 3; then a
    #    second yellow farmer makes it a tie: Red 6, Yellow 6, Blue 3.
    #    Red's farmer beside the road is joined to the farm round the cloister.
    for extra, want in ((False, [6, 0, 3]), (True, [6, 6, 3])):
        b = build(["I:FCCF " + ("N:CFFC" if extra else "."),
                   "H:CFCF A:FFRF", "E:CFFF U:RFRF"])
        man(b, 2, 0, 0, "field", 0)
        man(b, 0, 0, 1, "field", 3)
        man(b, 1, 0, 2, "field", 3)
        man(b, 0, 1, 2, "field", 2)
        if extra:
            man(b, 1, 1, 0, "field", 3)
        expect("[R08 p4] farm majority" + (", tied" if extra else ""),
               play_out(b, 3)[2], want)

    # 9. [R08] p6 = [S21] p1, the big farm picture.  Red 9, Blue 6 + 9,
    #    Yellow 12, Black 0.  (The picture uses 3 pennant F tiles; only 2 exist.)
    b = build([
        "J:RFCR N:FCCF F:FCFC J:RRFC L:RCRR I:FFCC",
        "F:CFCF N:CCFF K:FRRC D:FRCR V:RFFR F:CFCF",
        "H:CFCF A:FRFF W:RFRR H:CFCF V:FRRF D:CRFR",
        "M:CCFF R:FCCC J:RRFC D:CRFR K:RCFR E:FFFC"])
    man(b, 1, 0, 0, "field", 2)
    man(b, 0, 1, 1, "field", 6)
    man(b, 1, 5, 3, "field", 0)
    man(b, 2, 4, 1, "field", 2)
    man(b, 2, 5, 2, "field", 3)
    man(b, 3, 3, 2, "field", 3)
    expect("[R08 p6 / S21 p1] big farm example", play_out(b, 4)[2], [9, 15, 12, 0])

    # 10. [R08] p2 deployment: knight, thief or the small field, not the big one
    b = build(["M:FFCC A:RFFF H:CFCF J:CRRF"])
    man(b, 0, 0, 0, "field", 0)
    expect("[R08 p2] where a follower may be deployed", b.claimable(3, 0),
           {("city", 1), ("road", 4), ("field", 5)})

    # 11. [R08] p3: the cloister joins three farms, so its field is taken
    b = build(["J:FCRR N:FFCC N:CCFF", "W:RRRF D:CRFR A:FFFR"])
    man(b, 0, 0, 0, "field", 0)
    man(b, 1, 1, 0, "field", 0)
    man(b, 2, 1, 1, "field", 5)
    expect("[R08 p3] cloister tile joins occupied farms", b.claimable(2, -1),
           {("road", 10), ("monastery", -1)})
    return all(results)


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("traces", nargs="*")
    ap.add_argument("--limit", type=int, default=0, help="games per file")
    ap.add_argument("--jobs", type=int, default=2, choices=(1, 2))
    ap.add_argument("--show", type=int, default=20, help="mismatches to print")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    if not a.traces:
        ap.error("give at least one trace file, or --selftest")

    games = turns = 0
    checks, events, bad = Counter(), Counter(), []
    games_with_event = Counter()
    with Pool(a.jobs) as pool:
        for _, n, c, b, ev in pool.imap(check_line, read_lines(a.traces, a.limit), 8):
            games += 1
            turns += n
            checks.update(c)
            events.update(ev)
            games_with_event.update(k for k, v in ev.items() if v)
            bad += b
    print("games %d, draws %d, checks %d, mismatches %d (in %d games)" % (
        games, turns, sum(checks.values()), len(bad), len({b[1] for b in bad})))
    by_type = Counter(b[0] for b in bad)
    print("\n%-14s %9s %10s" % ("check", "done", "mismatches"))
    for name in sorted(set(checks) | set(by_type)):
        print("%-14s %9d %10d" % (name, checks[name], by_type[name]))
    print("\nhow often each rule situation occurred      total   in games")
    for name in sorted(set(events) | set(WATCHED)):
        print("  %-62s %8d %7d" % (name, events[name], games_with_event[name]))
    for kind, game, turn, text in bad[:a.show]:
        print("MISMATCH %s game %s turn %s: %s" % (kind, game, turn, text))
    if len(bad) > a.show:
        print("... %d more" % (len(bad) - a.show))
    if not games:
        print("no games read")
    sys.exit(1 if bad or not games else 0)


if __name__ == "__main__":
    main()
