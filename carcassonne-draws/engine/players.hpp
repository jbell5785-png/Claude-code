// Player models. They only see public information: the board, all meeples, and
// (for card-counting players) which tiles have already been drawn. They never
// see the order of the remaining tiles.
#pragma once
#include <algorithm>
#include <map>
#include <string>
#include "rng.hpp"
#include "state.hpp"

struct Params {
    // --- kind
    int random = 0;          // 1: random mover, everything below ignored except rnd*
    int rndJoint = 0;        // random variant: uniform over (placement,meeple) pairs
    double rndMeeple = -1;   // random variant: probability of placing a meeple if possible; <0 = uniform incl. "none"
    // --- evaluation (expected final score)
    double focus = 0.5;      // share of a player's future turns that can serve one open cell
    double focusMon = 0.35;  // same, for the cells around a monastery
    double mval = 5.0;       // value of keeping meeples in supply (points, at game start)
    double mret = 0.5;       // value of a meeple expected back from a feature that will complete
    double farmW = 1.0;      // confidence multiplier on expected field value
    double farmGrow = 3.0;   // extra future field value expected at game start
    double farmRisk = 0.4;   // discount for early farmers (may be contested / cut off)
    double farmBias = 0;     // points added per farmer placed (sensitivity: aggressive/shy farmers)
    int noFarm = 0;          // strategy (not rule): never place farmers
    // --- opponents
    double lambda = 0.0;     // weight on opponents' expected scores
    double leadMix = 0.5;    // 1: only strongest opponent counts, 0: average of opponents
    double joinC = 0.0;      // value contested/merged cities before they are connected
    double joinF = 0.0;      // same for fields
    // --- information and noise
    int count = 0;           // 1: tracks the exact multiset of undrawn tiles
    double noise = 0.0;      // sd (points) of random error on each option's evaluation
    // --- lookahead
    int topK = 0, samples = 0, depth = 0;  // sampled lookahead over upcoming draws
    int winEnd = 0;          // with <= winEnd tiles left play out to the end, maximising chance of winning
    int winSamples = 12;
    double tieValue = -1;    // worth of a shared win relative to a sole win in that end-game (<0: 1/number sharing)
};

struct Move { int cell = -1, rot = 0, seg = -1; int option = 0; double u = 0; };

struct Mover {
    State& st;
    int cnt[NT]; int left;            // undrawn tiles by type (public information)
    double fitReal[256], fitStat[256];// chance that a random undrawn tile fits a pattern
    static constexpr int QB = 64;
    struct QT { double key = -1; float q[QB + 1][73]; };
    QT qtab[8]; int nq = 0;
    // Scratch and caches for eval. pc[]/val[] (completion odds, expected value) do
    // not depend on meeples, so they are kept per tile placement (`stamp`), and
    // features untouched by the candidate tile are reused across placements (`base`).
    int stamp = 0, vstamp = 0, base = 0; bool tracked = false, cache = false, pairsReady = false; uint64_t dirtyCm = 0;
    int seen[MAXSEG], seenV[MAXSEG], dirty[MAXSEG], bseen[MAXSEG]; float pc[MAXSEG], val[MAXSEG], bpc[MAXSEG], bval[MAXSEG];
    struct Pair { int16_t x, y; bool field; float q; }; Pair pairs[2000]; int npairs = 0;

    explicit Mover(State& s) : st(s) { newGame(); }
    // Clears all caches, so that a game never depends on games played before it
    // (and the counters, which advance ~100,000 times per game, cannot overflow).
    void newGame() { for (auto* a : {seen, seenV, dirty, bseen}) memset(a, 0, sizeof seen); stamp = vstamp = base = 0; tracked = cache = pairsReady = false; npairs = 0; }

    // Call after a candidate tile has been placed: marks every feature whose
    // completion odds may differ from the position before the placement.
    void markDirty() {
        ++stamp; tracked = true; pairsReady = false; dirtyCm = 0;
        auto mark = [&](int seg) { int r = st.find(seg); if (dirty[r] != stamp) { dirty[r] = stamp; if (st.feat[r].type == S_CITY) dirtyCm |= st.feat[r].cm; } };
        for (int s = st.base[st.ntiles - 1]; s < st.nseg; s++) mark(s);
        int c = st.cellOf[st.ntiles - 1];
        for (int d : DOFF) { int nb = c + d; if (st.grid[nb]) continue;
            for (int s = 0; s < 4; s++) if (st.grid[nb + DOFF[s]] && (st.pat[nb] >> (2 * s) & 3) >= E_ROAD) mark(st.segAt(nb + DOFF[s], 3 * ((s + 2) & 3) + 1)); }
    }

    const QT& qt(double focus) {
        for (int i = 0; i < nq; i++) if (qtab[i].key == focus) return qtab[i];
        if (nq == 8) nq = 0;
        QT& t = qtab[nq++]; t.key = focus;
        for (int b = 0; b <= QB; b++) for (int R = 0; R <= 72; R++) {
            double f = double(b) / QB;
            t.q[b][R] = float(R == 0 ? 0 : 1 - std::pow(1 - f * 0.999, focus * R / 3.0));
        }
        return t;
    }
    void newBag() {  // recompute fit tables once per real turn
        static const auto stat = [] { std::array<double, 256> a{}; for (int p = 0; p < 256; p++) { int n = 0; for (int t = 0; t < NT; t++) if (TT.fitRot[t][p]) n += TILES[t].count; a[size_t(p)] = n / 72.0; } return a; }();
        for (int p = 0; p < 256; p++) {
            int n = 0; for (int t = 0; t < NT; t++) if (cnt[t] && TT.fitRot[t][p]) n += cnt[t];
            fitReal[p] = left ? double(n) / left : 0; fitStat[p] = stat[size_t(p)];
        }
    }

    // Chance that every open cell of a city or road gets filled.
    float oddsOpen(const Params& a, int R, int root, int& ncells) {
        const double* fit = a.count ? fitReal : fitStat; const QT& Q = qt(a.focus);
        float pr = 1; int cells[24]; ncells = 0; int s = root;
        do {
            int ti = st.segTile[s], c = st.cellOf[ti];
            int pm = TT.rot[st.typeOf[ti]][st.rotOf[ti]].seg[s - st.base[ti]].ports;
            for (int sd = 0; sd < 4; sd++) if (pm >> (3 * sd + 1) & 1) {
                int nb = c + DOFF[sd]; if (st.grid[nb]) continue;
                bool dup = false; for (int i = 0; i < ncells; i++) dup |= cells[i] == nb;
                if (dup || ncells >= 24) continue;
                cells[ncells++] = nb; pr *= Q.q[int(fit[st.pat[nb]] * QB + 0.5)][R];
            }
            s = st.feat[s].next;
        } while (s != root);
        return pr;
    }
    void lineEval(const Params& a, int R, int r) {   // city or road: completion odds pc[], expected value val[]
        if (seen[r] == stamp) return;
        seen[r] = stamp; const Feat& f = st.feat[r];
        if (!f.open) { pc[r] = 1; val[r] = 0; return; }
        const bool clean = cache && dirty[r] != stamp;
        if (clean && bseen[r] == base) { pc[r] = bpc[r]; val[r] = bval[r]; return; }
        int oc; float p = oddsOpen(a, R, r, oc); int n = f.tiles();
        pc[r] = p;
        if (f.type == S_CITY) val[r] = float(p * 2 * (n + f.pen + oc) + (1 - p) * (n + f.pen + (R ? 0.3 * oc * p : 0)));
        else val[r] = float(p * (n + oc) + (1 - p) * n);
        if (clean) { bseen[r] = base; bpc[r] = pc[r]; bval[r] = val[r]; }
    }
    void fieldEval(const Params& a, int R, int r) {
        if (seen[r] == stamp) return;
        seen[r] = stamp; const Feat& f = st.feat[r]; const double T = R / 71.0;
        const bool clean = cache && dirty[r] != stamp && !(f.cm & dirtyCm);
        if (clean && bseen[r] == base) { val[r] = bval[r]; return; }
        double v = 0; uint64_t m = f.cm;
        while (m) { int c = st.find(st.citySeg[__builtin_ctzll(m)]); m &= ~st.feat[c].cm; lineEval(a, R, c); v += pc[c]; }
        val[r] = float(st.rules.farmPoints * v);
        if (R) val[r] = float((val[r] + a.farmGrow * T) * (1 - a.farmRisk * T) * (a.farmW * T + (1 - T)));
        if (clean) { bseen[r] = base; bval[r] = val[r]; }
    }
    // v: expected points of a feature to whoever controls it; back: odds that its meeples return.
    void featureValue(const Params& a, int R, int r, double& v, double& back) {
        const Feat& f = st.feat[r]; back = 0;
        if (f.type <= S_ROAD) { lineEval(a, R, r); v = val[r]; back = pc[r]; }
        else if (f.type == S_FIELD) { fieldEval(a, R, r); v = val[r]; }
        else {
            const double* fit = a.count ? fitReal : fitStat; const QT& QM = qt(a.focusMon);
            int c = st.cellOf[st.segTile[r]]; double e = 1, all = 1;
            for (int d : NB8) if (st.grid[c + d]) e += 1; else { double q = QM.q[int(fit[st.pat[c + d]] * QB + 0.5)][R]; e += q; all *= q; }
            v = e; back = all;
        }
    }
    // Expected final scores E[] as judged under params a, with R undrawn tiles.
    // At R == 0 this is exactly the real final score (tested).
    void eval(const Params& a, int R, double* E) {
        cache = tracked;
        if (!cache) { ++stamp; ++base; pairsReady = false; dirtyCm = ~0ull; }  // stand-alone call: nothing cached
        ++vstamp; const double T = R / 71.0;
        for (int p = 0; p < NP; p++) {
            double h = 0; for (int i = 1; i <= st.pb.avail[p]; i++) h += 1.0 / i;
            E[p] = st.pb.score[p] + a.mval * T * h;
        }
        for (int p = 0; p < NP; p++) for (int i = 0; i < st.rules.meeples; i++) {
            int s = st.pb.slot[p][i]; if (s < 0) continue;
            int r = st.find(s); if (seenV[r] == vstamp) continue;
            seenV[r] = vstamp; const Feat& f = st.feat[r]; double v, back; featureValue(a, R, r, v, back);
            int mx = f.maxM();
            for (int x = 0; x < NP; x++) { if (f.m[x] == mx) E[x] += v; if (f.m[x]) E[x] += a.mret * back * a.mval * T * f.m[x] * 0.5; }
        }
        if (!pairsReady) { pairsReady = true; npairs = 0; if (R && (a.joinC > 0 || a.joinF > 0)) findPairs(a, R, a.count ? fitReal : fitStat, qt(a.focus)); }
        for (int i = 0; i < npairs; i++) pairDelta(a, R, pairs[i], 1, E);
        tracked = false;
    }
    // Pending mergers: an empty cell touching two different cities (or fields)
    // may connect them; credit each player with the expected change of majority.
    void pairDelta(const Params& a, int R, const Pair& k, double sign, double* E) {
        const Feat &A = st.feat[k.x], &B = st.feat[k.y]; int ma = A.maxM(), mb = B.maxM();
        if (k.field) { if (!ma || !mb) return; fieldEval(a, R, k.x); fieldEval(a, R, k.y); }
        else { if (!ma && !mb) return; lineEval(a, R, k.x); lineEval(a, R, k.y); }
        const double w = sign * (k.field ? a.joinF : a.joinC) * k.q; int m[NP], mx = 0;
        for (int p = 0; p < NP; p++) { m[p] = A.m[p] + B.m[p]; if (m[p] > mx) mx = m[p]; }
        double va = val[k.x], vb = val[k.y];
        for (int p = 0; p < NP; p++) E[p] += w * ((m[p] == mx ? va + vb : 0) - (ma && A.m[p] == ma ? va : 0) - (mb && B.m[p] == mb ? vb : 0));
    }
    // Segments facing each empty cell that has two or more neighbours. Collected
    // once per position (cells[]) and refreshed only for cells beside the new tile.
    struct Junction { int cell; uint8_t pat, nc, nf; int16_t cs[4], fs[8]; };
    bool junctionAt(const Params& a, int c, Junction& j) const {
        int pt = st.pat[c]; if (((pt & 3) != 0) + ((pt & 12) != 0) + ((pt & 48) != 0) + ((pt & 192) != 0) < 2) return false;
        j.cell = c; j.pat = uint8_t(pt); j.nc = j.nf = 0;
        for (int s = 0; s < 4; s++) {
            int e = pt >> (2 * s) & 3; if (!e) continue;
            int nb = c + DOFF[s], os = (s + 2) & 3;
            if (e == E_CITY) { if (a.joinC > 0) j.cs[j.nc++] = int16_t(st.segAt(nb, 3 * os + 1)); }
            else if (a.joinF > 0) { j.fs[j.nf++] = int16_t(st.segAt(nb, 3 * os)); if (e == E_ROAD) j.fs[j.nf++] = int16_t(st.segAt(nb, 3 * os + 2)); }
        }
        return j.nc > 1 || j.nf > 1;
    }
    std::vector<Junction> junctions;
    void collectJunctions(const Params& a) {
        junctions.clear(); Junction j;
        if (a.joinC > 0 || a.joinF > 0) for (int i = 0; i < st.nf; i++) if (junctionAt(a, st.frontier[i], j)) junctions.push_back(j);
    }
    void findPairs(const Params& a, int R, const double* fit, const QT& Q) {
        if (cache) {
            int c = st.cellOf[st.ntiles - 1]; Junction j;
            for (const Junction& k : junctions) if (k.cell != c && k.cell != c - GW && k.cell != c + GW && k.cell != c - 1 && k.cell != c + 1) addPairs(k, R, fit, Q);
            for (int d : DOFF) if (!st.grid[c + d] && junctionAt(a, c + d, j)) addPairs(j, R, fit, Q);
        } else { collectJunctions(a); for (const Junction& k : junctions) addPairs(k, R, fit, Q); }
    }
    void addPairs(const Junction& j, int R, const double* fit, const QT& Q) {
        // Only pairs that involve a meeple matter, or could after a claim on the new tile.
        int rs[8], n = 0; float q = Q.q[int(fit[j.pat] * QB + 0.5)][R];
        auto live = [&](int r) { return !cache || dirty[r] == stamp || st.feat[r].meeples(); };
        auto add = [&](int r) { for (int i = 0; i < n; i++) if (rs[i] == r) return; rs[n++] = r; };
        for (int i = 0; i < j.nc; i++) add(st.find(j.cs[i]));
        for (int x = 0; x < n; x++) for (int y = x + 1; y < n; y++) if (npairs < 2000 && (live(rs[x]) || live(rs[y]))) pairs[npairs++] = {int16_t(rs[x]), int16_t(rs[y]), false, q};
        n = 0;
        for (int i = 0; i < j.nf; i++) { int r = st.find(j.fs[i]); if (live(r)) add(r); }
        for (int x = 0; x < n; x++) for (int y = x + 1; y < n; y++) if (npairs < 2000) pairs[npairs++] = {int16_t(rs[x]), int16_t(rs[y]), true, q};
    }
    static double utility(const Params& a, const double* E, int me) {
        double mx = -1e9, sum = 0;
        for (int k = 1; k < NP; k++) { double o = E[(me + k) % NP]; mx = std::max(mx, o); sum += o; }
        return E[me] - a.lambda * (a.leadMix * mx + (1 - a.leadMix) * sum / (NP - 1));
    }
    // All (placement, meeple) options scored by the static evaluation after the move.
    // Straightforward version: carry out each option, evaluate, undo. Kept as the
    // reference that tests compare the fast version against.
    int candidatesSlow(const Params& a, int me, int type, int R, Move* out) {
        Placement pl[1200]; int np = st.legal(type, pl), n = 0;
        State::PlaceRec pr; State::ClaimRec cr; double E[NP];
        for (int i = 0; i < np; i++) {
            st.place(pl[i].cell, type, pl[i].rot, pr);
            int segs[9]; int ns = st.claims(me, segs, true);
            for (int k = -1; k < ns; k++) {
                int seg = k < 0 ? -1 : segs[k]; bool farm = seg >= 0 && st.feat[seg].type == S_FIELD;
                if (farm && a.noFarm) continue;
                st.claimAndScore(me, seg, cr); eval(a, R, E); st.undoClaim(cr);
                Move& m = out[n++]; m.cell = pl[i].cell; m.rot = pl[i].rot; m.seg = seg; m.option = i; m.u = utility(a, E, me) + (farm ? a.farmBias : 0);
            }
            st.undoPlace(pr);
        }
        return n;
    }
    // Fast version: evaluates each placement once without a new meeple, then adds
    // the effect of claiming each available feature.
    int candidates(const Params& a, int me, int type, int R, Move* out, Rng* noise) {
        Placement pl[1200]; int np = st.legal(type, pl), n = 0;
        State::PlaceRec pr; State::ClaimRec cr; double E0[NP], E[NP]; const double T = R / 71.0;
        ++base; collectJunctions(a);
        for (int i = 0; i < np; i++) {
            st.place(pl[i].cell, type, pl[i].rot, pr); markDirty();
            int segs[9]; int ns = st.claims(me, segs, true);
            st.claimAndScore(me, -1, cr);
            tracked = true; eval(a, R, E0);
            auto emit = [&](int seg, const double* e, bool farm) {
                Move& m = out[n++]; m.cell = pl[i].cell; m.rot = pl[i].rot; m.seg = seg; m.option = i;
                m.u = utility(a, e, me) + (farm ? a.farmBias : 0);
                if (noise) m.u += a.noise > 0 ? a.noise * noise->gauss() : 1e-7 * noise->uni();
            };
            emit(-1, E0, false);
            for (int k = 0; k < ns; k++) {
                int r = st.find(segs[k]); Feat& f = st.feat[r]; const bool farm = f.type == S_FIELD;
                if (farm && a.noFarm) continue;
                memcpy(E, E0, sizeof E); double v, back;
                if (f.type <= S_ROAD && !f.open) { E[me] += f.type == S_CITY ? st.cityValueDone(f) : f.tiles(); emit(segs[k], E, false); continue; }
                if (f.type == S_MON && st.monNeighbours(pl[i].cell) == 8) { E[me] += 9; emit(segs[k], E, false); continue; }
                featureValue(a, R, r, v, back);
                E[me] += v + a.mret * back * a.mval * T * 0.5 - a.mval * T / st.pb.avail[me];
                if (R) for (int j = 0; j < npairs; j++) if (pairs[j].x == r || pairs[j].y == r) {
                    pairDelta(a, R, pairs[j], -1, E); f.m[me]++; pairDelta(a, R, pairs[j], 1, E); f.m[me]--;
                }
                emit(segs[k], E, farm);
            }
            st.undoClaim(cr); st.undoPlace(pr);
        }
        return n;
    }
    bool greedy(const Params& a, int me, int type, int R, Move& best) {
        static thread_local std::vector<Move> buf(4000); Move* c = buf.data();
        int n = candidates(a, me, type, R, c, nullptr);
        if (!n) return false;
        best = c[0]; for (int i = 1; i < n; i++) if (c[i].u > best.u) best = c[i];
        return true;
    }
    static double winShare(const Params& a, const double* E, int me) {
        double mx = *std::max_element(E, E + NP); if (E[me] < mx - 1e-6) return 0;
        int n = 0; for (int p = 0; p < NP; p++) n += E[p] > mx - 1e-6;
        return n == 1 || a.tieValue < 0 ? 1.0 / n : a.tieValue;
    }
    // After my candidate move: replies are played by the static model on sampled draws.
    double playout(const Params& a, int me, const int* seq, int nd, int R, bool win) {
        std::vector<PlayRec>& rs = recs; if (rs.size() < 72) rs.resize(72);
        int d = 0;
        for (; d < nd; d++) {
            Move m; int who = (me + 1 + d) % NP; rs[size_t(d)].done = greedy(a, who, seq[d], R - d - 1, m);
            if (!rs[size_t(d)].done) continue;
            st.place(m.cell, seq[d], m.rot, rs[size_t(d)].p); st.claimAndScore(who, m.seg, rs[size_t(d)].c);
        }
        double E[NP]; eval(a, R - nd, E);
        double u = win ? 100 * winShare(a, E, me) + 0.05 * utility(a, E, me) : utility(a, E, me);
        while (d-- > 0) if (rs[size_t(d)].done) { st.undoClaim(rs[size_t(d)].c); st.undoPlace(rs[size_t(d)].p); }
        return u;
    }

    // Chooses a move. `left`/cnt already exclude the tile in hand.
    Move choose(const Params& a, int me, int type, Rng& rng) {
        if (a.random) return chooseRandom(a, me, type, rng);
        newBag();
        static thread_local std::vector<Move> c(4000);
        int R = left, n = candidates(a, me, type, R, c.data(), &rng);
        bool win = a.winEnd > 0 && R <= a.winEnd;
        int K = std::min(a.topK, n), S = win ? a.winSamples : a.samples, D = win ? R : std::min(a.depth, R);
        auto gt = [](const Move& x, const Move& y) { return x.u > y.u; };
        if (K < 2 || S == 0) return *std::min_element(c.begin(), c.begin() + n, gt);
        if (D == 0 && !win) return *std::min_element(c.begin(), c.begin() + n, gt);
        std::partial_sort(c.begin(), c.begin() + K, c.begin() + n, gt);
        double tot[32] = {0}; int bag[72], nb = 0;
        for (int t = 0; t < NT; t++) for (int i = 0; i < cnt[t]; i++) bag[nb++] = t;
        if (D == 0) S = 1;
        for (int s = 0; s < S; s++) {
            for (int i = 0; i < D; i++) std::swap(bag[i], bag[i + int(rng.below(uint32_t(nb - i)))]);
            for (int k = 0; k < K; k++) {
                State::PlaceRec pr; State::ClaimRec cr;
                st.place(c[size_t(k)].cell, type, c[size_t(k)].rot, pr); st.claimAndScore(me, c[size_t(k)].seg, cr);
                tot[k] += playout(a, me, bag, D, R, win);
                st.undoClaim(cr); st.undoPlace(pr);
            }
        }
        int b = 0; for (int k = 1; k < K; k++) if (tot[k] > tot[b]) b = k;
        return c[size_t(b)];
    }
    Move chooseRandom(const Params& a, int me, int type, Rng& rng) {
        Placement pl[1200]; int np = st.legal(type, pl); State::PlaceRec pr; int segs[9];
        Move m;
        if (a.rndJoint) {   // every distinct (placement, meeple) pair equally likely
            static thread_local std::vector<Move> all; all.clear();
            for (int i = 0; i < np; i++) {
                st.place(pl[i].cell, type, pl[i].rot, pr); int ns = st.claims(me, segs, true); st.undoPlace(pr);
                for (int k = -1; k < ns; k++) { m.cell = pl[i].cell; m.rot = pl[i].rot; m.seg = k < 0 ? -1 : segs[k]; all.push_back(m); }
            }
            return all[rng.below(uint32_t(all.size()))];
        }
        Placement q = pl[rng.below(uint32_t(np))]; m.cell = q.cell; m.rot = q.rot;
        st.place(q.cell, type, q.rot, pr); int ns = st.claims(me, segs, true); st.undoPlace(pr);
        if (a.rndMeeple < 0) { uint32_t k = rng.below(uint32_t(ns + 1)); m.seg = k == 0 ? -1 : segs[k - 1]; }
        else m.seg = ns && rng.uni() < a.rndMeeple ? segs[rng.below(uint32_t(ns))] : -1;
        return m;
    }
    struct PlayRec { State::PlaceRec p; State::ClaimRec c; bool done; };
    std::vector<PlayRec> recs;
};

inline bool setParam(Params& a, const std::string& k, double v) {
#define X(f) if (k == #f) { a.f = decltype(a.f)(v); return true; }
    X(random) X(rndJoint) X(rndMeeple) X(focus) X(focusMon) X(mval) X(mret) X(farmW) X(farmGrow) X(farmRisk) X(farmBias) X(noFarm)
    X(lambda) X(leadMix) X(joinC) X(joinF) X(count) X(noise) X(topK) X(samples) X(depth) X(winEnd) X(winSamples) X(tieValue)
#undef X
    return false;
}
