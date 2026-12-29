// Command line driver.
//   carc run   config.cfg [key=value ...] > games.csv     simulate, one CSV row per game
//   carc trace config.cfg [key=value ...] > games.jsonl   full move log for external rule checking
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <fstream>
#include <iostream>
#include <memory>
#include <mutex>
#include <sstream>
#include <thread>
#include "players.hpp"

struct Config {
    std::string name = "unnamed"; uint64_t seed = 1; int64_t games = 1000, first = 0; int threads = 0;
    Rules rules; Params pl[NP];
};

static Params preset(const std::string& n) {
    Params a;
    if (n == "random") { a.random = 1; return a; }
    if (n == "competent") {
#include "competent.inc"
        return a;
    }
    if (n == "competitive") {
#include "competitive.inc"
        return a;
    }
    fprintf(stderr, "unknown model %s\n", n.c_str()); exit(2);
}
static std::string trim(std::string s) {
    size_t a = s.find_first_not_of(" \t\r\n"), b = s.find_last_not_of(" \t\r\n");
    return a == std::string::npos ? "" : s.substr(a, b - a + 1);
}
static void applySetting(Config& c, const std::string& line0) {
    std::string line = trim(line0.substr(0, line0.find('#'))); if (line.empty()) return;
    size_t e = line.find('='); if (e == std::string::npos) { fprintf(stderr, "bad setting: %s\n", line.c_str()); exit(2); }
    std::string k = trim(line.substr(0, e)), v = trim(line.substr(e + 1)); size_t d = k.find('.');
    if (k == "name") c.name = v; else if (k == "seed") c.seed = std::stoull(v); else if (k == "games") c.games = std::stoll(v);
    else if (k == "first") c.first = std::stoll(v); else if (k == "threads") c.threads = std::stoi(v);
    else if (k == "rules.farmPoints") c.rules.farmPoints = std::stoi(v); else if (k == "rules.farmers") c.rules.farmers = std::stoi(v) != 0;
    else if (k == "rules.twoTileCityPerTile") c.rules.twoTileCityPerTile = std::stoi(v);
    else if (k == "rules.meeples") { c.rules.meeples = std::stoi(v); if (c.rules.meeples < 0 || c.rules.meeples > MEEPLES) exit(2); }
    else if (d != std::string::npos && (k.substr(0, d) == "all" || (k[0] == 'p' && d == 2 && k[1] >= '0' && k[1] < '0' + NP))) {
        std::string f = k.substr(d + 1); int lo = 0, hi = NP; if (k[0] == 'p') { lo = k[1] - '0'; hi = lo + 1; }
        for (int i = lo; i < hi; i++) {
            if (f == "model") c.pl[i] = preset(v);
            else if (!setParam(c.pl[i], f, std::stod(v))) { fprintf(stderr, "unknown parameter %s\n", f.c_str()); exit(2); }
        }
    } else { fprintf(stderr, "unknown setting %s\n", k.c_str()); exit(2); }
}
static uint64_t gameSeed(uint64_t master, uint64_t game, uint64_t stream) {
    uint64_t x = master; uint64_t h = splitmix(x); x = h ^ (game * 0xd1342543de82ef95ull + 0x632be59bd9b4e019ull); h = splitmix(x);
    x = h ^ stream; return splitmix(x);
}
// Which player sits in which seat. Seat 0 moves first. Every block of six
// consecutive games contains each of the six seatings once, in random order.
static void seating(uint64_t master, int64_t game, int* perm) {
    if (NP == 2) { perm[0] = int((game ^ int64_t(gameSeed(master, uint64_t(game / 2), 99) & 1)) & 1); perm[1] = 1 - perm[0]; return; }
    static const int P6[6][3] = {{0,1,2},{0,2,1},{1,0,2},{1,2,0},{2,0,1},{2,1,0}};
    Rng r(gameSeed(master, uint64_t(game / 6), 99)); int o[6] = {0,1,2,3,4,5};
    for (int i = 5; i > 0; i--) std::swap(o[i], o[r.below(uint32_t(i + 1))]);
    for (int s = 0; s < NP; s++) perm[s] = P6[o[game % 6]][s % 3];
}

struct Worker {
    State st; Mover mv{st}; const Config& cfg;
    explicit Worker(const Config& c) : cfg(c) {}
    static std::string claimStr(const State& st, int seg) {  // implementation-neutral: kind + smallest port
        if (seg < 0) return "null";
        int ti = st.segTile[seg]; const SegDef& d = TT.rot[st.typeOf[ti]][st.rotOf[ti]].seg[seg - st.base[ti]];
        static const char* K[] = {"city", "road", "field", "monastery"};
        return std::string("[\"") + K[d.type] + "\"," + std::to_string(d.ports ? __builtin_ctz(d.ports) : -1) + "]";
    }
    template <class F> static void list(std::ostream& o, F f) { o << '['; for (int p = 0; p < NP; p++) o << (p ? "," : "") << f(p); o << ']'; }
    void run(int64_t game, std::string& out, bool trace) {
        int perm[NP]; seating(cfg.seed, game, perm);
        Rng deckR(gameSeed(cfg.seed, uint64_t(game), 1));
        std::vector<Rng> dec; for (int p = 0; p < NP; p++) dec.emplace_back(gameSeed(cfg.seed, uint64_t(game), uint64_t(10 + p)));
        int deck[71], n = 0; mv.left = 71;
        for (int t = 0; t < NT; t++) { mv.cnt[t] = TILES[t].count - (t == START_TYPE); for (int i = 0; i < mv.cnt[t]; i++) deck[n++] = t; }
        for (int i = 70; i > 0; i--) std::swap(deck[i], deck[deckR.below(uint32_t(i + 1))]);
        st.reset(cfg.rules); mv.newGame();
        State::PlaceRec pr; State::ClaimRec cr; st.place(GC * GW + GC, START_TYPE, 0, pr);
        int disc = 0, seat = 0, idle[NP] = {0}, zero[NP] = {0}, turns[NP] = {0}, put[NP] = {0}, farmers[NP] = {0};
        std::ostringstream o; bool firstMove = true;
        if (trace) o << "{\"game\":" << game << ",\"turns\":[";
        for (int i = 0; i < 71; i++) {
            int t = deck[i]; mv.cnt[t]--; mv.left--;
            if (!st.anyLegal(t)) {   // cannot be placed anywhere: removed, same player draws again
                disc++; if (trace) { o << (firstMove ? "" : ",") << "{\"tile\":\"" << TILES[t].letter << "\",\"unplaceable\":true}"; firstMove = false; }
                continue;
            }
            const Params& a = cfg.pl[perm[seat]];
            turns[seat]++; idle[seat] += st.pb.avail[seat]; zero[seat] += st.pb.avail[seat] == 0;
            Move m = mv.choose(a, seat, t, dec[size_t(seat)]);
            int nlegal = 0;
            if (trace) { Placement pl[1200]; nlegal = st.legal(t, pl); }
            if (!st.fits(m.cell, t, m.rot)) { fprintf(stderr, "illegal move\n"); abort(); }
            st.place(m.cell, t, m.rot, pr);
            if (m.seg >= 0 && !st.canClaim(m.seg, seat)) { fprintf(stderr, "illegal claim\n"); abort(); }
            if (m.seg >= 0) { put[seat]++; farmers[seat] += st.feat[m.seg].type == S_FIELD; }
            if (trace) {
                int c[9], nc = st.claims(seat, c, false);
                o << (firstMove ? "" : ",") << "{\"tile\":\"" << TILES[t].letter << "\",\"seat\":" << seat << ",\"x\":" << m.cell % GW - GC << ",\"y\":" << GC - m.cell / GW
                  << ",\"edges\":\""; firstMove = false;
                for (int s = 0; s < 4; s++) o << "?FRC"[TT.rot[t][m.rot].edge[s]];
                o << "\",\"n_legal\":" << nlegal << ",\"claimable\":[";
                for (int k = 0; k < nc; k++) o << (k ? "," : "") << claimStr(st, c[k]);
                o << "],\"meeple\":" << claimStr(st, m.seg);
            }
            st.claimAndScore(seat, m.seg, cr);
            if (trace) { o << ",\"scores\":"; list(o, [&](int p) { return int(st.pb.score[p]); }); o << ",\"supply\":"; list(o, [&](int p) { return int(st.pb.avail[p]); }); o << "}"; }
            seat = (seat + 1) % NP;
        }
        st.finalScoring();
        if (trace) {
            o << "],\"final\":"; list(o, [&](int p) { return int(st.pb.score[p]); }); o << ",\"farm\":"; list(o, [&](int p) { return int(st.pb.cat[p][C_FARM]); }); o << "}\n";
            out += o.str(); return;
        }
        char b[64]; auto num = [&](long v) { snprintf(b, sizeof b, ",%ld", v); out += b; };
        out += std::to_string(game); out += ','; for (int s = 0; s < NP; s++) out += char('0' + perm[s]);
        num(disc);
        for (int s = 0; s < NP; s++) {
            num(st.pb.score[s]); for (int c = 0; c < NCAT; c++) num(st.pb.cat[s][c]);
            num(turns[s]); num(idle[s]); num(zero[s]); num(put[s]); num(farmers[s]);
        }
        out += '\n';
    }
};

#ifndef CARC_NO_MAIN
int main(int argc, char** argv) {
    if (argc < 3) { fprintf(stderr, "usage: carc run|trace config.cfg [key=value ...]\n"); return 2; }
    bool trace = std::string(argv[1]) == "trace"; Config cfg;
    for (auto& p : cfg.pl) p = preset("random");
    std::ifstream f(argv[2]); if (!f) { fprintf(stderr, "cannot open %s\n", argv[2]); return 2; }
    std::string line; while (std::getline(f, line)) applySetting(cfg, line);
    for (int i = 3; i < argc; i++) applySetting(cfg, argv[i]);
    int nt = cfg.threads ? cfg.threads : int(std::thread::hardware_concurrency()); const int64_t B = 60;
    int64_t nb = (cfg.games + B - 1) / B;
    std::vector<std::string> done(static_cast<size_t>(nb)); std::vector<char> ready(size_t(nb), 0);
    std::atomic<int64_t> nextB{0}; std::mutex mu; std::condition_variable cv; int64_t written = 0;
    if (!trace) {
        printf("game,seating,discards");
        for (int s = 0; s < NP; s++) for (const char* c : {"score", "road", "city", "mon", "road_inc", "city_inc", "mon_inc", "farm", "turns", "idle", "zero", "placed", "farmers"}) printf(",%s%d", c, s);
        printf("\n");
    }
    auto t0 = std::chrono::steady_clock::now();
    std::vector<std::thread> th;
    for (int k = 0; k < nt; k++) th.emplace_back([&] {
        auto w = std::make_unique<Worker>(cfg);
        for (int64_t b; (b = nextB++) < nb;) {
            std::string s; for (int64_t g = b * B; g < std::min(cfg.games, (b + 1) * B); g++) w->run(cfg.first + g, s, trace);
            std::lock_guard<std::mutex> l(mu); done[size_t(b)] = std::move(s); ready[size_t(b)] = 1; cv.notify_one();
        }
    });
    int lastPct = -1;
    while (written < nb) {
        std::string s;
        { std::unique_lock<std::mutex> l(mu); cv.wait(l, [&] { return ready[size_t(written)]; }); s = std::move(done[size_t(written)]); }
        fwrite(s.data(), 1, s.size(), stdout); written++;
        int pct = int(written * 10 / nb);
        if (pct != lastPct) { lastPct = pct; fprintf(stderr, "%s: %d%% %.0fs\n", cfg.name.c_str(), pct * 10, std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count()); }
    }
    for (auto& t : th) t.join();
    return ferror(stdout) || fflush(stdout) ? 1 : 0;
}
#endif
