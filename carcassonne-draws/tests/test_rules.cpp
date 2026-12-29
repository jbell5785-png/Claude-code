// Rules tests. They drive the rules engine directly (no player strategy), using
// small hand-worked positions, plus random-play invariants checked against a
// slow from-scratch recomputation.
#define CARC_NO_MAIN
#pragma GCC diagnostic ignored "-Wunused-function"
#include "../engine/main.cpp"
#include <set>
#include <queue>

static int fails = 0, checks = 0;
#define EQ(a, b) do { checks++; long _a = long(a), _b = long(b); if (_a != _b) { fails++; printf("  FAIL %s:%d  %s = %ld, expected %ld\n", __FILE__, __LINE__, #a, _a, _b); } } while (0)

struct B {   // small scenario builder; x east, y north, r = clockwise quarter turns
    std::unique_ptr<State> s = std::make_unique<State>(); State::ClaimRec cr; State::PlaceRec pr;
    explicit B(bool start = true, Rules r = Rules()) { s->reset(r); if (start) s->place(cell(0, 0), START_TYPE, 0, pr); }
    static int cell(int x, int y) { return (GC - y) * GW + GC + x; }
    // port < 0: no meeple; port 0..11: feature at that port; port 12: monastery
    void put(char t, int x, int y, int r, int player = 0, int port = -1) {
        int c = cell(x, y); checks++;
        if (!s->fits(c, t - 'A', r)) { fails++; printf("  FAIL illegal placement %c %d,%d r%d\n", t, x, y, r); return; }
        s->place(c, t - 'A', r, pr); int seg = port < 0 ? -1 : port == 12 ? s->base[s->ntiles - 1] : s->segAt(c, port);
        if (seg >= 0) { checks++; if (!s->canClaim(seg, player)) { fails++; printf("  FAIL claim refused %c %d,%d port %d\n", t, x, y, port); seg = -1; } }
        s->claimAndScore(player, seg, cr);
    }
    bool can(char t, int x, int y, int r) { return s->fits(cell(x, y), t - 'A', r); }
    bool canClaimAt(int x, int y, int port, int p) { return s->canClaim(s->segAt(cell(x, y), port), p); }
    int sc(int p) { return s->pb.score[p]; } int sup(int p) { return s->pb.avail[p]; }
};

static void inventory() {
    int n = 0, pen = 0, mon = 0, cityE = 0, roadE = 0, fieldE = 0;
    for (auto& t : TILES) {
        n += t.count; uint16_t seen = 0;
        for (int i = 0; i < t.nseg; i++) {
            pen += t.count * t.seg[i].pennant; mon += t.count * (t.seg[i].type == S_MON);
            EQ(seen & t.seg[i].ports, 0); seen |= t.seg[i].ports;
            for (int p = 0; p < 12; p++) if (t.seg[i].ports >> p & 1) {  // ports agree with the edge letters
                char e = t.edges[p / 3]; int ty = t.seg[i].type;
                EQ(ty == S_CITY ? (e == 'C' && p % 3 == 1) : ty == S_ROAD ? (e == 'R' && p % 3 == 1) : (e == 'F' || (e == 'R' && p % 3 != 1)), 1);
            }
        }
        for (int s = 0; s < 4; s++) {
            (t.edges[s] == 'C' ? cityE : t.edges[s] == 'R' ? roadE : fieldE) += t.count;
            EQ((seen >> (3 * s)) & 7, t.edges[s] == 'C' ? 2 : 7);  // every half-edge belongs to something
        }
    }
    EQ(n, 72); EQ(pen, 10); EQ(mon, 6); EQ(cityE + roadE + fieldE, 288);
    printf("  edges: city %d road %d field %d\n", cityE, roadE, fieldE);
}
static void placement() {
    B b; // start: city N, road E-W
    EQ(b.can('U', 1, 0, 0), 0); EQ(b.can('U', 1, 0, 1), 1);    // straight road must continue the road
    EQ(b.can('E', 0, 1, 0), 0); EQ(b.can('E', 0, 1, 2), 1);    // city must meet city
    EQ(b.can('B', 0, -1, 0), 1); EQ(b.can('B', 1, 1, 0), 0);   // diagonal contact is not adjacency
    EQ(b.can('B', 0, 0, 0), 0);                                // occupied
}
static void roads() {
    B b; b.put('A', 1, 0, 1, 0, 10); EQ(b.sc(0), 0); EQ(b.sup(0), 6);   // road into monastery, A r1 has road W
    b.put('A', -1, 0, 3, 1); EQ(b.sc(0), 3); EQ(b.sc(1), 0); EQ(b.sup(0), 7);   // 3 tiles, meeple home
    // closed ring of four curves = 4 points, claimed by the closing tile itself
    B c(false); c.put('V', 0, 0, 0); // road S,W
    c.put('V', -1, 0, 3); c.put('V', -1, -1, 2); EQ(c.sup(2), 7);
    c.put('V', 0, -1, 1, 2, 1); EQ(c.sc(2), 4); EQ(c.sup(2), 7);
    // ends at a junction
    B d; d.put('W', 1, 0, 0, 0, 10); d.put('X', -1, 0, 0, 1); EQ(d.sc(0), 3);
}
static void cities() {
    B b; b.put('E', 0, 1, 2, 0, 7); EQ(b.sc(0), 4); EQ(b.sup(0), 7);     // two-tile city = 4
    Rules old; old.twoTileCityPerTile = 1; B o(true, old); o.put('E', 0, 1, 2, 0, 7); EQ(o.sc(0), 2);
    B c; c.put('F', 0, 1, 1, 0, 7); EQ(c.sc(0), 0); c.put('E', 0, 2, 2, 1); EQ(c.sc(0), 8);  // 3 tiles + pennant
    // same tile contributes both its city segments once they are joined: tile counted once
    B d(false); d.put('I', 0, 0, 0, 0, 1);            // cities N and E, separate
    d.put('N', 0, 1, 2);                             // N r2: city S,E
    d.put('N', 1, 1, 3); EQ(d.sc(0), 0);             // N r3: city W,S
    d.put('N', 1, 0, 0); EQ(d.sc(0), 8);             // closes: four tiles, not five
    // incomplete city with pennant: 1 per tile + 1 per pennant
    B e; e.put('F', 0, 1, 1, 0, 7); e.s->finalScoring(); EQ(e.sc(0), 3);
}
static void majorities() {
    B t(false); t.put('N', 0, 0, 1, 0, 1);       // N r1: city N,E
    t.put('E', 0, 1, 2);                         // closes (0,0) north
    t.put('E', 1, 1, 2);                         // city S at (1,1): will meet (1,0)
    EQ(t.sc(0), 0);
    t.put('B', 2, 1, 0); t.put('M', 1, 0, 0, 1); // M r0: city N,W with pennant: joins, closes -> 4 tiles + pennant
    EQ(t.sc(0), 10); EQ(t.sc(1), 0);
    // shared majority: both get full points
    B u(false); u.put('E', 0, 0, 1, 0, 4);       // city E
    u.put('E', 0, 1, 3); u.put('E', 1, 1, 2, 1, 7);  // city S at (1,1)
    B v(false); v.put('N', 0, 0, 1, 0, 1); v.put('E', 0, 1, 2); v.put('E', 1, 1, 2, 1, 7);  // 2nd claim by player 1
    v.put('B', 2, 1, 0); v.put('E', 2, 0, 3, 1, 10); EQ(v.sc(1), 0);                      // player 1 adds a second knight
    v.put('R', 1, 0, 0, 2); EQ(v.sc(0), 0); EQ(v.sc(1), 10); EQ(v.sc(2), 0); EQ(v.sup(0), 7); EQ(v.sup(1), 7);  // 2 beats 1; loser's meeple also returns
    EQ(u.canClaimAt(0, 0, 4, 2), 0);
    u.put('N', 1, 0, 0, 2); EQ(u.sc(0), 6); EQ(u.sc(1), 6); EQ(u.sc(2), 0); EQ(u.sup(0), 7); EQ(u.sup(1), 7);
}
static void occupancy() {
    B b; b.put('U', 1, 0, 1, 0, 4);  EQ(b.canClaimAt(0, 0, 4, 1), 0);   // connected road is taken
    b.put('U', 2, 0, 1); int out[9]; int n = b.s->claims(1, out, false); // only the two fields
    EQ(n, 2);
    // closing tile of an unclaimed feature may claim, score at once and get its meeple back
    B c; EQ(c.sup(1), 7); c.put('E', 0, 1, 2, 1, 7); EQ(c.sup(1), 7); EQ(c.sc(1), 4);
    // no meeple in supply -> no claim
    B d; d.s->pb.avail[0] = 0; d.put('B', 0, -1, 0); EQ(d.s->claims(0, out, false), 0);
}
static void monasteries() {
    B b(false); b.put('B', 0, 0, 0, 0, 12);
    int xy[8][2] = {{1,0},{1,1},{0,1},{-1,1},{-1,0},{-1,-1},{0,-1},{1,-1}};
    for (int i = 0; i < 7; i++) b.put('B', xy[i][0], xy[i][1], 0);
    EQ(b.sc(0), 0); auto save = *b.s; b.s->finalScoring(); EQ(b.sc(0), 8); *b.s = save;
    b.put('B', 1, -1, 0); EQ(b.sc(0), 9); EQ(b.sup(0), 7);
}
static void fields() {
    // start tile: the strip beside the city is separated from the field below the road
    B b; EQ(b.s->find(b.s->segAt(B::cell(0,0), 3)) == b.s->find(b.s->segAt(B::cell(0,0), 11)), 1);
    EQ(b.s->find(b.s->segAt(B::cell(0,0), 3)) == b.s->find(b.s->segAt(B::cell(0,0), 7)), 0);
    b.put('E', 0, 1, 2, 0, 1);      // farmer on field north of the now complete city
    EQ(b.sup(0), 6);
    b.put('U', 1, 0, 1, 1, 1);      // farmer of player 1 north of the road: same strip as start tile's upper field
    auto save = *b.s; b.s->finalScoring(); EQ(b.sc(0), 3); EQ(b.sc(1), 3); *b.s = save;   // one city feeds both fields
    b.put('B', 1, 1, 0, 2);         // connects the two fields: now shared, both still score fully
    EQ(b.canClaimAt(1, 1, 1, 2), 0);
    b.s->finalScoring(); EQ(b.sc(0), 3); EQ(b.sc(1), 3); EQ(b.sc(2), 0);
    // incomplete city gives a farmer nothing; field below the road touches no city
    B c; c.put('U', 1, 0, 1, 0, 1); c.put('U', 2, 0, 1, 1, 7); c.s->finalScoring(); EQ(c.sc(0), 0); EQ(c.sc(1), 0);
    // a field touching one city through several tiles counts it once; a second city adds 3
    B d; d.put('E', 0, 1, 2, 0, 1); d.put('E', 1, 1, 0); d.put('E', 1, 2, 2); d.s->finalScoring(); EQ(d.sc(0), 6);
    // through-city tile keeps the fields on its two sides apart
    B e(false); e.put('G', 0, 0, 0); EQ(e.s->find(e.s->segAt(B::cell(0,0), 1)) == e.s->find(e.s->segAt(B::cell(0,0), 7)), 0);
    // no-farm variant switches farmers off
    Rules nf; nf.farmers = false; B f(true, nf); EQ(f.canClaimAt(0, 0, 7, 0), 0); EQ(f.canClaimAt(0, 0, 4, 0), 1);
}

// Slow independent recomputation: flood fill over tile ports, no union-find.
static void recompute(const State& st) {
    std::vector<int> comp(size_t(st.nseg), -1); int nc = 0;
    auto type = [&](int s) { int ti = st.segTile[s]; return TT.rot[st.typeOf[ti]][st.rotOf[ti]].seg[s - st.base[ti]].type; };
    for (int s0 = 0; s0 < st.nseg; s0++) if (comp[size_t(s0)] < 0) {
        std::queue<int> q; q.push(s0); comp[size_t(s0)] = nc; std::set<int> tiles; int open = 0, pen = 0, m[3] = {0}, root = st.find(s0);
        while (!q.empty()) {
            int s = q.front(); q.pop(); int ti = st.segTile[s]; tiles.insert(ti); EQ(st.find(s), root);
            const SegDef& sd = TT.rot[st.typeOf[ti]][st.rotOf[ti]].seg[s - st.base[ti]]; pen += sd.pennant;
            for (int p = 0; p < 3; p++) for (int i = 0; i < MEEPLES; i++) m[p] += st.pb.slot[p][i] == s;
            for (int pt = 0; pt < 12; pt++) if (sd.ports >> pt & 1) {
                int nb = st.cellOf[ti] + DOFF[pt / 3];
                if (!st.grid[nb]) { open += sd.type <= S_ROAD; continue; }
                int o = st.segAt(nb, 3 * ((pt / 3 + 2) % 4) + 2 - pt % 3); EQ(type(o), sd.type);
                if (comp[size_t(o)] < 0) { comp[size_t(o)] = nc; q.push(o); }
            }
        }
        const Feat& f = st.feat[root]; EQ(f.tiles(), tiles.size()); EQ(f.pen, pen); if (f.type <= S_ROAD) EQ(f.open, open);
        for (int p = 0; p < 3; p++) EQ(f.m[p], m[p]);
        if (f.type <= S_ROAD && open == 0) EQ(f.meeples(), 0);   // completed features never keep meeples
        nc++;
    }
    int roots = 0; for (int s = 0; s < st.nseg; s++) roots += st.parent[s] == s; EQ(roots, nc);
    std::set<int> fr; for (int i = 0; i < st.ntiles; i++) for (int d : DOFF) if (!st.grid[st.cellOf[i] + d]) fr.insert(st.cellOf[i] + d);
    EQ(fr.size(), st.nf); for (int i = 0; i < st.nf; i++) EQ(fr.count(st.frontier[i]), 1);
}
static void invariants(int games) {
    auto st = std::make_unique<State>(); Mover mv(*st); Rng rng(4242);
    for (int g = 0; g < games; g++) {
        Params rnd; rnd.random = 1; Params comp = preset("competitive"); comp.topK = 0;
        st->reset(Rules()); State::PlaceRec pr; State::ClaimRec cr; st->place(GC * GW + GC, START_TYPE, 0, pr);
        int deck[71], n = 0; mv.left = 71; for (int t = 0; t < NT; t++) { mv.cnt[t] = TILES[t].count - (t == START_TYPE); for (int i = 0; i < mv.cnt[t]; i++) deck[n++] = t; }
        EQ(n, 71); for (int i = 70; i > 0; i--) std::swap(deck[i], deck[rng.below(uint32_t(i + 1))]);
        int seat = 0;
        for (int i = 0; i < 71; i++) {
            int t = deck[i]; mv.cnt[t]--; mv.left--; if (!st->anyLegal(t)) continue;
            // legal move list agrees with a brute-force scan of the whole neighbourhood
            if (i % 10 == 0) {
                Placement pl[1200]; int a = st->legal(t, pl), b = 0;
                for (int c = GW + 1; c < GW * (GW - 1); c++) if (!st->grid[c]) {
                    bool adj = false; for (int d : DOFF) adj |= st->grid[c + d] != 0; if (!adj) continue;
                    for (int r = 0; r < 4; r++) if (TT.rot[t][r].distinct) { bool ok = true; for (int s = 0; s < 4; s++) { int q = st->grid[c + DOFF[s]]; if (q && TT.rot[st->typeOf[q-1]][st->rotOf[q-1]].edge[(s+2)%4] != TT.rot[t][r].edge[s]) ok = false; } b += ok; }
                }
                EQ(a, b);
            }
            // searching and undoing must leave the state bit-identical in meaning
            State::PlaceRec p2; State::ClaimRec c2; Placement pl[1200]; int np = st->legal(t, pl); PlayerBlock before = st->pb; int f0 = st->nf, s0 = st->nseg;
            for (int k = 0; k < np; k += 3) { st->place(pl[k].cell, t, pl[k].rot, p2); int sg[9]; int ns = st->claims(seat, sg, true); st->claimAndScore(seat, ns ? sg[ns - 1] : -1, c2); st->undoClaim(c2); st->undoPlace(p2); }
            EQ(memcmp(&before, &st->pb, sizeof before), 0); EQ(f0, st->nf); EQ(s0, st->nseg);
            if (i % 4 == 0) {   // fast option scoring equals doing and undoing every option
                static std::vector<Move> A(4000), C(4000); mv.newBag(); int na = mv.candidates(comp, seat, t, mv.left, A.data(), nullptr), nc = mv.candidatesSlow(comp, seat, t, mv.left, C.data());
                EQ(na, nc); double worst = 0; for (int k = 0; k < na && k < nc; k++) { worst = std::max(worst, std::fabs(A[size_t(k)].u - C[size_t(k)].u)); if (A[size_t(k)].seg != C[size_t(k)].seg) worst = 1e9; }
                EQ(worst < 1e-3, 1);
            }
            Move m = mv.choose(g % 2 ? comp : rnd, seat, t, rng);
            st->place(m.cell, t, m.rot, pr); st->claimAndScore(seat, m.seg, cr);
            for (int p = 0; p < NP; p++) { int on = 0; for (int k = 0; k < MEEPLES; k++) on += st->pb.slot[p][k] >= 0; EQ(on + st->pb.avail[p], MEEPLES); }
            if (i % 5 == 0 || i == 70) recompute(*st);
            seat = (seat + 1) % 3;
        }
        // the players' evaluation with no tiles left equals the official final scoring
        double E[3]; mv.newBag(); mv.eval(comp, 0, E); st->finalScoring();
        for (int p = 0; p < 3; p++) { EQ(std::lround(E[p]), st->pb.score[p]); int sum = 0; for (int c = 0; c < NCAT; c++) sum += st->pb.cat[p][c]; EQ(sum, st->pb.score[p]); }
    }
}
int main() {
    struct { const char* n; void (*f)(); } T[] = {{"tile inventory", inventory}, {"tile placement", placement}, {"roads", roads}, {"cities", cities}, {"majorities", majorities},
        {"occupancy and supply", occupancy}, {"monasteries", monasteries}, {"fields", fields}, {"invariants over 400 games", [] { invariants(400); }}};
    for (auto& t : T) { int f = fails, c = checks; t.f(); printf("%s %-28s (%d checks)\n", fails == f ? "ok  " : "FAIL", t.n, checks - c); }
    printf("%d checks, %d failures\n", checks, fails); return fails != 0;
}
