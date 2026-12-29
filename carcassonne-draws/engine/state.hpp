// Rules engine: board, connected features, meeples, scoring. Contains NO
// strategy. All mutations can be undone (LIFO), which the players use for search.
#pragma once
#include <cassert>
#include <cstdio>
#include <vector>
#include "tiles.hpp"

#ifndef NPLAYERS
#define NPLAYERS 3               // the study; a 2-player build is used only for comparison with tournament data
#endif
constexpr int NP = NPLAYERS;
constexpr int MEEPLES = 7;          // 8 per player, one sits on the scoreboard
constexpr int GW = 148;             // grid width; 72 tiles can never leave it
constexpr int GC = GW / 2;
constexpr int DX[4] = {0, 1, 0, -1};
constexpr int DOFF[4] = {-GW, 1, GW, -1};  // N E S W
constexpr int NB8[8] = {-GW - 1, -GW, -GW + 1, -1, 1, GW - 1, GW, GW + 1};
constexpr int MAXSEG = 72 * 8;

// Rule switches. Defaults are the standard game; anything else is only for
// clearly labelled controlled comparisons.
struct Rules {
    int farmPoints = 3;        // points per completed city supplied by a field
    bool farmers = true;       // may meeples be placed on fields at all
    int twoTileCityPerTile = 2;// 1 reproduces the pre-2004 rule (2-tile city = 2 pts)
    int meeples = MEEPLES;
};

enum Cat { C_ROAD, C_CITY, C_MON, C_ROAD_INC, C_CITY_INC, C_MON_INC, C_FARM, NCAT };

struct Feat {
    uint64_t tm[2];   // set of tiles in the feature (so no tile is counted twice)
    uint64_t cm;      // city: own city-segment ids. field: adjacent city-segment ids
    int16_t next;     // circular list of member segments
    int16_t size;     // number of segments (union by size)
    uint8_t type, open, pen;
    uint8_t m[NP];    // meeples per player
    int tiles() const { return __builtin_popcountll(tm[0]) + __builtin_popcountll(tm[1]); }
    int meeples() const { int n = 0; for (int x : m) n += x; return n; }
    int maxM() const { int a = 0; for (int x : m) if (x > a) a = x; return a; }
};

struct PlayerBlock {
    int16_t score[NP];
    int16_t cat[NP][NCAT];
    int8_t avail[NP];
    int16_t slot[NP][MEEPLES + 3];   // segment occupied by each meeple, -1 = in supply
};

struct Placement { int cell; int rot; };

struct State {
    Rules rules;
    // board
    uint8_t grid[GW * GW];        // tile index + 1, 0 = empty
    uint8_t pat[GW * GW];         // neighbouring edges of an empty cell
    int16_t fpos[GW * GW];        // index in frontier, -1
    int frontier[300]; int nf = 0;
    int ntiles = 0, nseg = 0, ncity = 0;
    int cellOf[73]; uint8_t typeOf[73], rotOf[73]; int16_t base[74];
    // features
    int16_t parent[MAXSEG]; Feat feat[MAXSEG]; uint8_t segTile[MAXSEG];
    int16_t citySeg[64];
    PlayerBlock pb;

    struct UnionRec { int16_t child, par; Feat savedPar; int16_t childNext; };
    struct PlaceRec {
        int cell; int nu; UnionRec u[12]; int removedIdx; int added[4]; int nadd;
        int prevNseg, prevNcity;
        struct { int16_t root; uint8_t open; } selfOpen[12]; int nself;
        uint8_t opKind[24]; int nop;   // order of unions (0) and self-closures (1)
    };
    struct ClaimRec {
        PlayerBlock pb;
        struct { int16_t root; uint8_t m[NP]; } fm[24]; int nfm;
    };

    void reset(const Rules& r) {
        rules = r;
        memset(grid, 0, sizeof grid); memset(pat, 0, sizeof pat); memset(fpos, 255, sizeof fpos);
        nf = ntiles = nseg = ncity = 0; base[0] = 0;
        memset(&pb, 0, sizeof pb);
        for (int p = 0; p < NP; p++) { pb.avail[p] = int8_t(r.meeples); for (auto& s : pb.slot[p]) s = -1; }
    }
    int find(int s) const { while (parent[s] != s) s = parent[s]; return s; }
    int segAt(int cell, int port) const {  // global segment id at a port of a placed tile
        int ti = grid[cell] - 1;
        int l = TT.rot[typeOf[ti]][rotOf[ti]].portSeg[port];
        return l == 255 ? -1 : base[ti] + l;
    }
    bool fits(int cell, int type, int rot) const {   // full legality check (any rotation)
        if (grid[cell]) return false;
        if (ntiles && fpos[cell] < 0) return false;
        const TileRot& q = TT.rot[type][rot];
        for (int s = 0; s < 4; s++) { int e = pat[cell] >> (2 * s) & 3; if (e && e != q.edge[s]) return false; }
        return true;
    }
    int legal(int type, Placement* out) const {
        int n = 0;
        for (int i = 0; i < nf; i++) {
            int m = TT.fitRot[type][pat[frontier[i]]];
            while (m) { int r = __builtin_ctz(m); m &= m - 1; out[n++] = {frontier[i], r}; }
        }
        return n;
    }
    bool anyLegal(int type) const {
        for (int i = 0; i < nf; i++) if (TT.fitRot[type][pat[frontier[i]]]) return true;
        return false;
    }
    void place(int cell, int type, int rot, PlaceRec& rec) {
        const TileRot& q = TT.rot[type][rot];
        int ti = ntiles++, b = nseg;
        rec.cell = cell; rec.nu = rec.nadd = rec.nself = rec.nop = 0; rec.prevNseg = nseg; rec.prevNcity = ncity;
        grid[cell] = uint8_t(ti + 1); cellOf[ti] = cell; typeOf[ti] = uint8_t(type); rotOf[ti] = uint8_t(rot);
        base[ti] = int16_t(b);
        int cityId[8];
        for (int i = 0; i < q.nseg; i++) {
            Feat& f = feat[b + i]; const SegDef& sd = q.seg[i];
            f.tm[0] = f.tm[1] = 0; f.tm[ti >> 6] = 1ull << (ti & 63);
            f.cm = 0; f.next = int16_t(b + i); f.size = 1; f.type = sd.type; f.pen = sd.pennant;
            memset(f.m, 0, NP);
            f.open = sd.type <= S_ROAD ? uint8_t(__builtin_popcount(sd.ports)) : 0;
            parent[b + i] = int16_t(b + i); segTile[b + i] = uint8_t(ti);
            if (sd.type == S_CITY) { cityId[i] = ncity; citySeg[ncity] = int16_t(b + i); f.cm = 1ull << ncity++; }
        }
        for (int i = 0; i < q.nseg; i++) if (q.seg[i].type == S_FIELD) {
            int a = q.seg[i].adj;
            while (a) { int j = __builtin_ctz(a); a &= a - 1; feat[b + i].cm |= 1ull << cityId[j]; }
        }
        nseg += q.nseg;
        // frontier: remove this cell
        int fi = fpos[cell]; rec.removedIdx = fi;
        if (fi >= 0) { int last = frontier[--nf]; frontier[fi] = last; fpos[last] = int16_t(fi); fpos[cell] = -1; }
        for (int s = 0; s < 4; s++) {
            int nb = cell + DOFF[s], os = (s + 2) & 3;
            if (!grid[nb]) {
                if (fpos[nb] < 0) { fpos[nb] = int16_t(nf); frontier[nf++] = nb; rec.added[rec.nadd++] = nb; }
                pat[nb] |= uint8_t(q.edge[s] << (2 * os));
                continue;
            }
            if (q.edge[s] == E_FIELD) join(segAt(cell, 3 * s + 1), segAt(nb, 3 * os + 1), 0, rec);
            else if (q.edge[s] == E_CITY) join(segAt(cell, 3 * s + 1), segAt(nb, 3 * os + 1), 1, rec);
            else {
                join(segAt(cell, 3 * s + 1), segAt(nb, 3 * os + 1), 1, rec);
                join(segAt(cell, 3 * s), segAt(nb, 3 * os + 2), 0, rec);
                join(segAt(cell, 3 * s + 2), segAt(nb, 3 * os), 0, rec);
            }
        }
        base[ntiles] = int16_t(nseg);
    }
    void join(int a, int b, int closes, PlaceRec& rec) {
        a = find(a); b = find(b);
        if (a == b) {
            if (closes) { rec.selfOpen[rec.nself++] = {int16_t(a), feat[a].open}; feat[a].open -= 2; rec.opKind[rec.nop++] = 1; }
            return;
        }
        if (feat[a].size < feat[b].size) { int t = a; a = b; b = t; }
        UnionRec& u = rec.u[rec.nu++]; rec.opKind[rec.nop++] = 0;
        Feat &A = feat[a], &B = feat[b];
        u.child = int16_t(b); u.par = int16_t(a); u.savedPar = A; u.childNext = B.next;
        parent[b] = int16_t(a);
        A.tm[0] |= B.tm[0]; A.tm[1] |= B.tm[1]; A.cm |= B.cm; A.pen += B.pen;
        A.open = uint8_t(A.open + B.open - (closes ? 2 : 0)); A.size += B.size;
        for (int p = 0; p < NP; p++) A.m[p] += B.m[p];
        int16_t t = A.next; A.next = B.next; B.next = t;
    }
    void undoPlace(const PlaceRec& rec) {
        int nu = rec.nu, ns = rec.nself;
        for (int i = rec.nop - 1; i >= 0; i--) {
            if (rec.opKind[i]) { --ns; feat[rec.selfOpen[ns].root].open = rec.selfOpen[ns].open; }
            else { const UnionRec& u = rec.u[--nu]; parent[u.child] = u.child; feat[u.par] = u.savedPar; feat[u.child].next = u.childNext; }
        }
        int cell = rec.cell;
        for (int s = 0; s < 4; s++) { int nb = cell + DOFF[s]; if (!grid[nb]) pat[nb] &= uint8_t(~(3 << (2 * ((s + 2) & 3)))); }
        for (int i = rec.nadd - 1; i >= 0; i--) { fpos[rec.added[i]] = -1; nf--; }
        grid[cell] = 0;
        int fi = rec.removedIdx;
        if (fi >= 0) { int moved = frontier[fi]; if (fi != nf) { frontier[nf] = moved; fpos[moved] = int16_t(nf); } nf++; frontier[fi] = cell; fpos[cell] = int16_t(fi); }
        ntiles--; nseg = rec.prevNseg; ncity = rec.prevNcity;
    }
    // --- meeples on the tile just placed ------------------------------------
    bool canClaim(int seg, int p) const {
        if (pb.avail[p] <= 0) return false;
        const Feat& f = feat[find(seg)];
        if (f.type == S_FIELD && !rules.farmers) return false;
        return f.meeples() == 0;
    }
    // Claimable segments of the last tile; equivalent ones (same feature) once if dedupe.
    int claims(int p, int* out, bool dedupe) const {
        int n = 0, b = base[ntiles - 1];
        if (pb.avail[p] <= 0) return 0;
        for (int s = b; s < nseg; s++) {
            if (!canClaim(s, p)) continue;
            bool dup = false;
            if (dedupe) for (int i = 0; i < n; i++) if (find(out[i]) == find(s)) dup = true;
            if (!dup) out[n++] = s;
        }
        return n;
    }
    int monNeighbours(int cell) const { int n = 0; for (int d : NB8) n += grid[cell + d] != 0; return n; }
    int cityValueDone(const Feat& f) const {
        int n = f.tiles();
        if (n == 2 && rules.twoTileCityPerTile != 2) return rules.twoTileCityPerTile * 2 + (f.pen ? 2 * f.pen : 0);
        return 2 * (n + f.pen);
    }
    void award(int root, int pts, int cat) {
        const Feat& f = feat[root]; int mx = f.maxM();
        for (int p = 0; p < NP; p++) if (mx > 0 && f.m[p] == mx) { pb.score[p] += int16_t(pts); pb.cat[p][cat] += int16_t(pts); }
    }
    void returnMeeples(int root, ClaimRec& rec) {
        Feat& f = feat[root];
        rec.fm[rec.nfm].root = int16_t(root); memcpy(rec.fm[rec.nfm].m, f.m, NP); rec.nfm++;
        for (int p = 0; p < NP; p++) if (f.m[p])
            for (int i = 0; i < rules.meeples; i++) if (pb.slot[p][i] >= 0 && find(pb.slot[p][i]) == root) { pb.slot[p][i] = -1; pb.avail[p]++; }
        memset(f.m, 0, NP);
    }
    // Place optional meeple (seg = -1 for none) and score everything completed.
    void claimAndScore(int p, int seg, ClaimRec& rec) {
        rec.pb = pb; rec.nfm = 0;
        if (seg >= 0) {
            int r = find(seg);
            rec.fm[rec.nfm].root = int16_t(r); memcpy(rec.fm[rec.nfm].m, feat[r].m, NP); rec.nfm++;
            feat[r].m[p]++; pb.avail[p]--;
            for (int i = 0;; i++) if (pb.slot[p][i] < 0) { pb.slot[p][i] = int16_t(seg); break; }
        }
        int ti = ntiles - 1;
        for (int s = base[ti]; s < nseg; s++) {
            int r = find(s); Feat& f = feat[r];
            if (f.type > S_ROAD || f.open || !f.meeples()) continue;
            if (f.type == S_CITY) award(r, cityValueDone(f), C_CITY); else award(r, f.tiles(), C_ROAD);
            returnMeeples(r, rec);
        }
        int c = cellOf[ti];
        scoreMon(c, rec); for (int d : NB8) if (grid[c + d]) scoreMon(c + d, rec);
    }
    void scoreMon(int cell, ClaimRec& rec) {
        int ti = grid[cell] - 1;
        if (typeOf[ti] > 1) return;           // only A and B carry a monastery (segment 0)
        int s = base[ti];
        if (feat[s].meeples() && monNeighbours(cell) == 8) { award(s, 9, C_MON); returnMeeples(s, rec); }
    }
    void undoClaim(const ClaimRec& rec) {
        pb = rec.pb;
        for (int i = rec.nfm - 1; i >= 0; i--) memcpy(feat[rec.fm[i].root].m, rec.fm[i].m, NP);
    }
    int completedCities(const Feat& field) const {  // distinct completed cities touching a field
        int n = 0; uint64_t m = field.cm;
        while (m) { const Feat& c = feat[find(citySeg[__builtin_ctzll(m)])]; m &= ~c.cm; n += c.open == 0; }
        return n;
    }
    // End-of-game scoring of everything still occupied. Not undoable; call once.
    void finalScoring() {
        for (int s = 0; s < nseg; s++) {
            if (parent[s] != s) continue;
            const Feat& f = feat[s];
            if (!f.meeples()) continue;
            switch (f.type) {
                case S_CITY: award(s, f.tiles() + f.pen, C_CITY_INC); break;
                case S_ROAD: award(s, f.tiles(), C_ROAD_INC); break;
                case S_MON: award(s, 1 + monNeighbours(cellOf[segTile[s]]), C_MON_INC); break;
                case S_FIELD: award(s, rules.farmPoints * completedCities(f), C_FARM); break;
            }
        }
    }
};
