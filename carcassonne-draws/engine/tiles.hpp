// Tile inventory of the standard Carcassonne base game (72 tiles, letters A-X
// as printed in the official rulebook). No river, no abbot, no expansions.
//
// Every tile has 12 "ports", numbered clockwise from the west end of the north
// edge:         0  1  2
//           11            3
//           10            4
//            9            5
//               8  7  6
// Port 3s+1 is the middle of side s (0=N 1=E 2=S 3=W): it carries the city or
// road, or plain field. Ports 3s and 3s+2 are the two half-edges beside it and
// carry field when the side is a road or field side. City sides have no field.
#pragma once
#include <array>
#include <cstdint>
#include <cstring>

enum EdgeT : uint8_t { E_NONE = 0, E_FIELD = 1, E_ROAD = 2, E_CITY = 3 };
enum SegT : uint8_t { S_CITY = 0, S_ROAD = 1, S_FIELD = 2, S_MON = 3 };

struct SegDef {
    uint8_t type;      // SegT
    uint8_t pennant;   // 1 if city segment carries a pennant (coat of arms)
    uint16_t ports;    // bit mask over the 12 ports
    uint8_t adj;       // fields only: bit mask of LOCAL city segment indices touched
};

struct TileDef {
    char letter;
    int count;
    const char* edges;  // N,E,S,W as F/R/C
    int nseg;
    SegDef seg[8];
};

constexpr uint16_t P(std::initializer_list<int> l) {
    uint16_t m = 0;
    for (int x : l) m |= uint16_t(1u << x);
    return m;
}

constexpr int NT = 24;
static const TileDef TILES[NT] = {
    {'A', 2, "FFRF", 3, {{S_MON, 0, 0, 0}, {S_ROAD, 0, P({7}), 0}, {S_FIELD, 0, P({0,1,2,3,4,5,6,8,9,10,11}), 0}}},
    {'B', 4, "FFFF", 2, {{S_MON, 0, 0, 0}, {S_FIELD, 0, P({0,1,2,3,4,5,6,7,8,9,10,11}), 0}}},
    {'C', 1, "CCCC", 1, {{S_CITY, 1, P({1,4,7,10}), 0}}},
    {'D', 4, "CRFR", 4, {{S_CITY, 0, P({1}), 0}, {S_ROAD, 0, P({4,10}), 0}, {S_FIELD, 0, P({3,11}), 1}, {S_FIELD, 0, P({5,6,7,8,9}), 0}}},
    {'E', 5, "CFFF", 2, {{S_CITY, 0, P({1}), 0}, {S_FIELD, 0, P({3,4,5,6,7,8,9,10,11}), 1}}},
    {'F', 2, "FCFC", 3, {{S_CITY, 1, P({4,10}), 0}, {S_FIELD, 0, P({0,1,2}), 1}, {S_FIELD, 0, P({6,7,8}), 1}}},
    {'G', 1, "FCFC", 3, {{S_CITY, 0, P({4,10}), 0}, {S_FIELD, 0, P({0,1,2}), 1}, {S_FIELD, 0, P({6,7,8}), 1}}},
    {'H', 3, "CFCF", 3, {{S_CITY, 0, P({1}), 0}, {S_CITY, 0, P({7}), 0}, {S_FIELD, 0, P({3,4,5,9,10,11}), 3}}},
    {'I', 2, "CCFF", 3, {{S_CITY, 0, P({1}), 0}, {S_CITY, 0, P({4}), 0}, {S_FIELD, 0, P({6,7,8,9,10,11}), 3}}},
    {'J', 3, "CRRF", 4, {{S_CITY, 0, P({1}), 0}, {S_ROAD, 0, P({4,7}), 0}, {S_FIELD, 0, P({3,8,9,10,11}), 1}, {S_FIELD, 0, P({5,6}), 0}}},
    {'K', 3, "CFRR", 4, {{S_CITY, 0, P({1}), 0}, {S_ROAD, 0, P({7,10}), 0}, {S_FIELD, 0, P({3,4,5,6,11}), 1}, {S_FIELD, 0, P({8,9}), 0}}},
    {'L', 3, "CRRR", 7, {{S_CITY, 0, P({1}), 0}, {S_ROAD, 0, P({4}), 0}, {S_ROAD, 0, P({7}), 0}, {S_ROAD, 0, P({10}), 0},
                         {S_FIELD, 0, P({3,11}), 1}, {S_FIELD, 0, P({5,6}), 0}, {S_FIELD, 0, P({8,9}), 0}}},
    {'M', 2, "CFFC", 2, {{S_CITY, 1, P({1,10}), 0}, {S_FIELD, 0, P({3,4,5,6,7,8}), 1}}},
    {'N', 3, "CFFC", 2, {{S_CITY, 0, P({1,10}), 0}, {S_FIELD, 0, P({3,4,5,6,7,8}), 1}}},
    {'O', 2, "CRRC", 4, {{S_CITY, 1, P({1,10}), 0}, {S_ROAD, 0, P({4,7}), 0}, {S_FIELD, 0, P({3,8}), 1}, {S_FIELD, 0, P({5,6}), 0}}},
    {'P', 3, "CRRC", 4, {{S_CITY, 0, P({1,10}), 0}, {S_ROAD, 0, P({4,7}), 0}, {S_FIELD, 0, P({3,8}), 1}, {S_FIELD, 0, P({5,6}), 0}}},
    {'Q', 1, "CCFC", 2, {{S_CITY, 1, P({1,4,10}), 0}, {S_FIELD, 0, P({6,7,8}), 1}}},
    {'R', 3, "CCFC", 2, {{S_CITY, 0, P({1,4,10}), 0}, {S_FIELD, 0, P({6,7,8}), 1}}},
    {'S', 2, "CCRC", 4, {{S_CITY, 1, P({1,4,10}), 0}, {S_ROAD, 0, P({7}), 0}, {S_FIELD, 0, P({6}), 1}, {S_FIELD, 0, P({8}), 1}}},
    {'T', 1, "CCRC", 4, {{S_CITY, 0, P({1,4,10}), 0}, {S_ROAD, 0, P({7}), 0}, {S_FIELD, 0, P({6}), 1}, {S_FIELD, 0, P({8}), 1}}},
    {'U', 8, "RFRF", 3, {{S_ROAD, 0, P({1,7}), 0}, {S_FIELD, 0, P({2,3,4,5,6}), 0}, {S_FIELD, 0, P({0,8,9,10,11}), 0}}},
    {'V', 9, "FFRR", 3, {{S_ROAD, 0, P({7,10}), 0}, {S_FIELD, 0, P({0,1,2,3,4,5,6,11}), 0}, {S_FIELD, 0, P({8,9}), 0}}},
    {'W', 4, "FRRR", 6, {{S_ROAD, 0, P({4}), 0}, {S_ROAD, 0, P({7}), 0}, {S_ROAD, 0, P({10}), 0},
                         {S_FIELD, 0, P({0,1,2,3,11}), 0}, {S_FIELD, 0, P({5,6}), 0}, {S_FIELD, 0, P({8,9}), 0}}},
    {'X', 1, "RRRR", 8, {{S_ROAD, 0, P({1}), 0}, {S_ROAD, 0, P({4}), 0}, {S_ROAD, 0, P({7}), 0}, {S_ROAD, 0, P({10}), 0},
                         {S_FIELD, 0, P({2,3}), 0}, {S_FIELD, 0, P({5,6}), 0}, {S_FIELD, 0, P({8,9}), 0}, {S_FIELD, 0, P({0,11}), 0}}},
};
constexpr int START_TYPE = 3;  // 'D'

inline uint16_t rotPorts(uint16_t m, int r) {  // clockwise quarter turns
    int k = 3 * r;
    return uint16_t(((m << k) | (m >> (12 - k))) & 0xFFF);
}

struct TileRot {
    uint8_t edge[4];     // EdgeT per side
    uint8_t pattern;     // edges packed 2 bits per side
    uint8_t nseg;
    uint8_t distinct;    // 1 if not identical to a lower rotation
    uint8_t portSeg[12]; // local segment at each port (255 on the unused city half-edges)
    SegDef seg[8];
};

struct TileTables {
    TileRot rot[NT][4];
    uint8_t fitRot[NT][256];   // bit r set: DISTINCT rotation r matches neighbour pattern
    TileTables() {
        for (int t = 0; t < NT; t++) {
            for (int r = 0; r < 4; r++) {
                TileRot& q = rot[t][r];
                q.nseg = uint8_t(TILES[t].nseg);
                q.pattern = 0;
                for (int s = 0; s < 4; s++) {
                    char c = TILES[t].edges[(s - r + 4) % 4];
                    q.edge[s] = c == 'F' ? E_FIELD : c == 'R' ? E_ROAD : E_CITY;
                    q.pattern |= uint8_t(q.edge[s] << (2 * s));
                }
                memset(q.portSeg, 255, 12);
                for (int i = 0; i < q.nseg; i++) {
                    q.seg[i] = TILES[t].seg[i];
                    q.seg[i].ports = rotPorts(TILES[t].seg[i].ports, r);
                    for (int p = 0; p < 12; p++)
                        if (q.seg[i].ports >> p & 1) q.portSeg[p] = uint8_t(i);
                }
                q.distinct = 1;
                for (int r2 = 0; r2 < r; r2++)
                    if (same(q, rot[t][r2])) q.distinct = 0;
            }
            for (int pat = 0; pat < 256; pat++) {
                uint8_t m = 0;
                for (int r = 0; r < 4; r++) {
                    bool ok = rot[t][r].distinct;
                    for (int s = 0; s < 4 && ok; s++) {
                        int e = pat >> (2 * s) & 3;
                        if (e && e != rot[t][r].edge[s]) ok = false;
                    }
                    if (ok) m |= uint8_t(1 << r);
                }
                fitRot[t][pat] = m;
            }
        }
    }
    static bool same(const TileRot& a, const TileRot& b) {
        if (a.pattern != b.pattern) return false;
        for (int i = 0; i < a.nseg; i++) {  // same port sets => same topology
            bool f = false;
            for (int j = 0; j < b.nseg; j++)
                if (a.seg[i].type == b.seg[j].type && a.seg[i].ports == b.seg[j].ports) f = true;
            if (!f) return false;
        }
        return true;
    }
};
inline const TileTables TT;
